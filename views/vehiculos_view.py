# views/vehiculos_view.py
import tkinter as tk
import os
from tkinter import ttk, messagebox
from dialogs.vehiculo_dialog import VehiculoDialog
from utils.excel_utils import ExcelUtils

try:
    from PIL import Image, ImageTk
    PIL_DISPONIBLE = True
except ImportError:
    PIL_DISPONIBLE = False


class VehiculosView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Contenedor principal dividido: lista a la izquierda, imagen a la derecha
        self.contenedor_principal = ttk.PanedWindow(self.frame, orient=tk.HORIZONTAL)
        self.contenedor_principal.pack(fill='both', expand=True, padx=5, pady=5)

        # Frame izquierdo: treeview + botones
        self.frame_izquierdo = ttk.Frame(self.contenedor_principal)
        self.contenedor_principal.add(self.frame_izquierdo, weight=3)

        # Treeview para vehículos
        columns = ('id', 'placa', 'marca', 'modelo', 'anio', 'color', 'kilometraje_actual')
        self.vehiculos_tree = ttk.Treeview(self.frame_izquierdo, columns=columns, show='headings')

        for col in columns:
            self.vehiculos_tree.heading(col, text=col.capitalize().replace('_', ' '))
            self.vehiculos_tree.column(col, width=100)

        self.vehiculos_tree.pack(fill='both', expand=True, padx=5, pady=5)
        self.vehiculos_tree.bind('<<TreeviewSelect>>', self.on_vehiculo_seleccionado)

        # Botones para vehículos
        button_frame = ttk.Frame(self.frame_izquierdo)
        button_frame.pack(fill='x', pady=5)

        # Botones a la izquierda
        left_button_frame = ttk.Frame(button_frame)
        left_button_frame.pack(side='left')

        ttk.Button(left_button_frame, text="Agregar Vehículo", command=self.agregar_vehiculo).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Editar Vehículo", command=self.editar_vehiculo).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Eliminar Vehículo", command=self.eliminar_vehiculo).pack(side='left', padx=5)

        # Botones a la derecha (Importación/Exportación)
        right_button_frame = ttk.Frame(button_frame)
        right_button_frame.pack(side='right')

        ttk.Button(right_button_frame, text="Exportar a Excel",
                   command=self.exportar_vehiculos_excel).pack(side='right', padx=5)
        ttk.Button(right_button_frame, text="Importar desde Excel",
                   command=self.importar_vehiculos_excel).pack(side='right', padx=5)

        # Frame derecho: visor de imagen
        self.frame_derecho = ttk.LabelFrame(self.contenedor_principal, text="Imagen del Vehículo")
        self.contenedor_principal.add(self.frame_derecho, weight=1)

        self.imagen_label = ttk.Label(self.frame_derecho, text="Seleccione un vehículo", anchor='center')
        self.imagen_label.pack(expand=True, fill='both', padx=10, pady=10)

        if not PIL_DISPONIBLE:
            self.imagen_label.config(text="Pillow no instalado\n(pip install Pillow)")

    def on_vehiculo_seleccionado(self, event):
        """Muestra la imagen del vehículo seleccionado"""
        selection = self.vehiculos_tree.selection()
        if not selection:
            self.imagen_label.config(image='', text="Seleccione un vehículo")
            self.imagen_label.image = None
            return

        item = self.vehiculos_tree.item(selection[0])
        valores = item['values']
        vehiculo_id = valores[0]

        # Obtener ruta_imagen de la base de datos
        fila = self.app.get_db().fetch_one(
            "SELECT ruta_imagen FROM vehiculos WHERE id = ?", (vehiculo_id,)
        )

        self.imagen_label.config(image='', text="Cargando...")
        self.imagen_label.image = None

        if fila and fila[0] and os.path.exists(fila[0]):
            self.mostrar_imagen(fila[0])
        else:
            self.imagen_label.config(text="Sin imagen disponible")

    def mostrar_imagen(self, ruta_imagen):
        """Carga y muestra una imagen redimensionada en el visor"""
        if not PIL_DISPONIBLE:
            self.imagen_label.config(text="Pillow no instalado")
            return
        try:
            import os
            imagen = Image.open(ruta_imagen)
            # Redimensionar manteniendo proporción (máximo 250x250)
            imagen.thumbnail((250, 250), Image.Resampling.LANCZOS)
            foto = ImageTk.PhotoImage(imagen)
            self.imagen_label.config(image=foto, text="")
            self.imagen_label.image = foto  # Mantener referencia
        except Exception as e:
            self.imagen_label.config(text=f"Error al cargar imagen:\n{str(e)}")
            self.imagen_label.image = None

    def load_vehiculos(self):
        # Cargar vehículos en el treeview (incluye cliente_id y ruta_imagen para referencia)
        vehiculos = self.app.get_db().fetch_all(
            "SELECT id, placa, marca, modelo, anio, color, kilometraje_actual FROM vehiculos ORDER BY placa"
        )

        # Limpiar treeview
        for item in self.vehiculos_tree.get_children():
            self.vehiculos_tree.delete(item)

        # Insertar vehículos
        for vehiculo in vehiculos:
            self.vehiculos_tree.insert('', 'end', values=vehiculo)

        # Actualizar combobox en servicios si existe
        if hasattr(self.app, 'servicios_view'):
            self.app.servicios_view.actualizar_vehiculos_combobox()

    def agregar_vehiculo(self):
        VehiculoDialog(self.frame, self.app, self.load_vehiculos)

    def editar_vehiculo(self):
        selection = self.vehiculos_tree.selection()
        if selection:
            item = self.vehiculos_tree.item(selection[0])
            VehiculoDialog(self.frame, self.app, self.load_vehiculos, item['values'])
        else:
            messagebox.showerror("Error", "Seleccione un vehículo para editar")

    def eliminar_vehiculo(self):
        selection = self.vehiculos_tree.selection()
        if selection:
            if messagebox.askyesno("Confirmar", "¿Está seguro de eliminar este vehículo?\nEsto eliminará también todos sus servicios registrados."):
                item = self.vehiculos_tree.item(selection[0])
                try:
                    # Primero eliminar servicios asociados
                    self.app.get_db().execute_query("DELETE FROM servicios WHERE vehiculo_id = ?", (item['values'][0],))
                    # Luego eliminar el vehículo
                    self.app.get_db().execute_query("DELETE FROM vehiculos WHERE id = ?", (item['values'][0],))
                    self.load_vehiculos()
                    messagebox.showinfo("Éxito", "Vehículo eliminado correctamente")
                except Exception as e:
                    messagebox.showerror("Error", f"Error al eliminar vehículo: {str(e)}")
        else:
            messagebox.showerror("Error", "Seleccione un vehículo para eliminar")

    def exportar_vehiculos_excel(self):
        ExcelUtils.exportar_vehiculos_excel(self.app.get_db())

    def importar_vehiculos_excel(self):
        ExcelUtils.importar_vehiculos_excel(self.app.get_db(), self.load_vehiculos)
