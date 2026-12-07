# dialogs/vehiculo_dialog.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os


class VehiculoDialog:
    def __init__(self, parent, app, callback, vehiculo_data=None):
        self.app = app
        self.callback = callback
        self.vehiculo_data = vehiculo_data
        self.ruta_imagen = vehiculo_data[8] if vehiculo_data and len(vehiculo_data) > 8 else None

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Agregar Vehículo" if not vehiculo_data else "Editar Vehículo")
        self.dialog.geometry("420x560")
        self.dialog.resizable(False, False)

        # Centrar diálogo
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        # Campos del formulario
        fields = [
            ("Placa:", "placa_entry"),
            ("Marca:", "marca_entry"),
            ("Modelo:", "modelo_entry"),
            ("Año:", "anio_entry"),
            ("Color:", "color_entry"),
            ("VIN:", "vin_entry"),
            ("Kilometraje Actual:", "kilometraje_entry"),
        ]

        self.entries = {}
        for i, (label_text, attr_name) in enumerate(fields):
            ttk.Label(self.dialog, text=label_text).grid(row=i, column=0, padx=5, pady=5, sticky='e')
            entry = ttk.Entry(self.dialog, width=30)
            entry.grid(row=i, column=1, padx=5, pady=5)
            self.entries[attr_name] = entry

        # Sección de cliente
        cli_row = len(fields)
        ttk.Label(self.dialog, text="Cliente:").grid(row=cli_row, column=0, padx=5, pady=5, sticky='e')
        self.cliente_combobox = ttk.Combobox(self.dialog, state="readonly", width=28)
        self.cliente_combobox.grid(row=cli_row, column=1, padx=5, pady=5)
        self.clientes_data = []
        self.cargar_clientes()

        # Sección de imagen
        img_row = cli_row + 1
        ttk.Label(self.dialog, text="Imagen:").grid(row=img_row, column=0, padx=5, pady=5, sticky='e')

        img_frame = ttk.Frame(self.dialog)
        img_frame.grid(row=img_row, column=1, padx=5, pady=5, sticky='w')

        self.imagen_label = ttk.Label(img_frame, text="Sin imagen", width=28, anchor='center', relief='sunken')
        self.imagen_label.pack(side='left', padx=(0, 5))

        ttk.Button(img_frame, text="Seleccionar", command=self.seleccionar_imagen).pack(side='left')

        # Llenar campos si es edición
        if self.vehiculo_data:
            # vehiculo_data: (id, placa, marca, modelo, anio, color, vin, kilometraje_actual, cliente_id, ruta_imagen)
            self.entries['placa_entry'].insert(0, self.vehiculo_data[1])
            self.entries['marca_entry'].insert(0, self.vehiculo_data[2])
            self.entries['modelo_entry'].insert(0, self.vehiculo_data[3])
            if self.vehiculo_data[4]:
                self.entries['anio_entry'].insert(0, str(self.vehiculo_data[4]))
            self.entries['color_entry'].insert(0, self.vehiculo_data[5] or "")
            self.entries['vin_entry'].insert(0, self.vehiculo_data[6] or "")
            self.entries['kilometraje_entry'].insert(0, str(self.vehiculo_data[7] or 0))
            if self.vehiculo_data[8]:
                self.cliente_combobox.current(
                    next((i for i, c in enumerate(self.clientes_data) if c[0] == self.vehiculo_data[8]), 0)
                )
            if self.vehiculo_data[9]:
                self.ruta_imagen = self.vehiculo_data[9]
                self.imagen_label.config(text=os.path.basename(self.vehiculo_data[9]))

        # Botones
        btn_row = img_row + 1
        button_frame = ttk.Frame(self.dialog)
        button_frame.grid(row=btn_row, column=0, columnspan=2, pady=20)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Guardar", command=self.guardar_vehiculo).pack(side='right', padx=10)

        self.entries['placa_entry'].focus()

    def cargar_clientes(self):
        """Carga la lista de clientes activos en el combobox"""
        try:
            self.clientes_data = self.app.get_db().fetch_all(
                "SELECT id, nombre FROM clientes WHERE activo = 1 ORDER BY nombre"
            )
            self.cliente_combobox['values'] = [f"{c[1]}" for c in self.clientes_data]
            if self.clientes_data:
                self.cliente_combobox.current(0)
        except Exception:
            self.cliente_combobox['values'] = []

    def seleccionar_imagen(self):
        """Abre un diálogo para seleccionar una imagen y la copia a la carpeta local"""
        filepath = filedialog.askopenfilename(
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All files", "*.*")],
            title="Seleccionar imagen del vehículo"
        )
        if not filepath:
            return

        # Crear carpeta de imágenes si no existe
        img_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'imagenes_vehiculos')
        img_dir = os.path.abspath(img_dir)
        os.makedirs(img_dir, exist_ok=True)

        # Copiar archivo con nombre único
        nombre_archivo = os.path.basename(filepath)
        destino = os.path.join(img_dir, nombre_archivo)
        # Si ya existe, agregar sufijo
        if os.path.exists(destino):
            base, ext = os.path.splitext(nombre_archivo)
            contador = 1
            while os.path.exists(destino):
                destino = os.path.join(img_dir, f"{base}_{contador}{ext}")
                contador += 1

        import shutil
        shutil.copy2(filepath, destino)
        self.ruta_imagen = destino
        self.imagen_label.config(text=os.path.basename(destino))

    def guardar_vehiculo(self):
        placa = self.entries['placa_entry'].get().strip().upper()
        marca = self.entries['marca_entry'].get().strip()
        modelo = self.entries['modelo_entry'].get().strip()
        anio_str = self.entries['anio_entry'].get().strip()
        color = self.entries['color_entry'].get().strip()
        vin = self.entries['vin_entry'].get().strip()
        kilometraje_str = self.entries['kilometraje_entry'].get().strip()

        if not placa or not marca or not modelo:
            messagebox.showerror("Error", "Placa, Marca y Modelo son obligatorios")
            return

        # Validar año
        anio = None
        if anio_str:
            try:
                anio = int(anio_str)
            except ValueError:
                messagebox.showerror("Error", "El año debe ser un número válido")
                return

        # Validar kilometraje
        kilometraje = 0
        if kilometraje_str:
            try:
                kilometraje = int(kilometraje_str)
            except ValueError:
                messagebox.showerror("Error", "El kilometraje debe ser un número válido")
                return

        cliente_id = None
        if self.clientes_data and self.cliente_combobox.current() >= 0:
            cliente_id = self.clientes_data[self.cliente_combobox.current()][0]

        try:
            if self.vehiculo_data:  # Edición
                self.app.get_db().execute_query(
                    """UPDATE vehiculos SET placa=?, marca=?, modelo=?, anio=?, color=?, vin=?,
                       kilometraje_actual=?, cliente_id=?, ruta_imagen=? WHERE id=?""",
                    (placa, marca, modelo, anio, color, vin, kilometraje, cliente_id, self.ruta_imagen, self.vehiculo_data[0])
                )
            else:  # Inserción
                self.app.get_db().execute_query(
                    """INSERT INTO vehiculos (placa, marca, modelo, anio, color, vin, kilometraje_actual, cliente_id, ruta_imagen)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (placa, marca, modelo, anio, color, vin, kilometraje, cliente_id, self.ruta_imagen)
                )

            self.callback()
            self.dialog.destroy()
            messagebox.showinfo("Éxito", "Vehículo guardado correctamente")

        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar vehículo: {str(e)}")
