# views/reportes_view.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from utils.pdf_utils import generar_reporte_vehiculo_pdf


class ReportesView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Frame superior: selección de vehículo
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill='x', padx=5, pady=15)

        ttk.Label(top_frame, text="Seleccionar Vehículo:").pack(side='left', padx=(0, 5))
        self.vehiculo_combobox = ttk.Combobox(top_frame, state="readonly", width=45)
        self.vehiculo_combobox.pack(side='left', padx=(0, 10))
        self.vehiculo_combobox.bind('<<ComboboxSelected>>', self.on_vehiculo_seleccionado)

        ttk.Button(top_frame, text="Actualizar", command=self.actualizar_vehiculos_combobox).pack(side='left')

        # Información del vehículo
        self.info_var = tk.StringVar(value="Seleccione un vehículo")
        ttk.Label(self.frame, textvariable=self.info_var, font=('Arial', 10, 'bold')).pack(pady=5)

        # Botón generar PDF
        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(pady=20)

        self.btn_pdf = ttk.Button(btn_frame, text="Generar Reporte PDF", command=self.generar_pdf, state='disabled')
        self.btn_pdf.pack()

        # Nota
        ttk.Label(
            self.frame,
            text="El reporte incluirá los datos del vehículo y todos sus servicios registrados.",
            font=('Arial', 9),
            foreground='#7f8c8d'
        ).pack(pady=(20, 5))

        self.vehiculo_seleccionado_id = None
        self.actualizar_vehiculos_combobox()

    def actualizar_vehiculos_combobox(self):
        vehiculos = self.app.get_db().fetch_all(
            "SELECT id, placa, marca, modelo FROM vehiculos ORDER BY placa"
        )
        self.vehiculos_data = vehiculos
        self.vehiculo_combobox['values'] = [f"{v[1]} - {v[2]} {v[3]}" for v in vehiculos]
        self.vehiculo_combobox.set('')
        self.vehiculo_seleccionado_id = None
        self.btn_pdf.config(state='disabled')
        self.info_var.set("Seleccione un vehículo")

    def on_vehiculo_seleccionado(self, event):
        selection = self.vehiculo_combobox.current()
        if selection >= 0 and hasattr(self, 'vehiculos_data'):
            vehiculo = self.vehiculos_data[selection]
            self.vehiculo_seleccionado_id = vehiculo[0]
            self.info_var.set(
                f"Placa: {vehiculo[1]} | {vehiculo[2]} {vehiculo[3]}"
            )
            self.btn_pdf.config(state='normal')

    def generar_pdf(self):
        if self.vehiculo_seleccionado_id is None:
            messagebox.showerror("Error", "Seleccione un vehículo")
            return

        vehiculo = self.vehiculos_data[self.vehiculo_combobox.current()]
        nombre_archivo = f"reporte_mantenimiento_{vehiculo[1].replace(' ', '_')}.pdf"

        filepath = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Guardar Reporte PDF",
            initialfile=nombre_archivo
        )
        if not filepath:
            return

        try:
            generar_reporte_vehiculo_pdf(
                self.app.get_db(),
                self.vehiculo_seleccionado_id,
                filepath
            )
            messagebox.showinfo("Éxito", f"Reporte PDF generado correctamente:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Error", f"Error al generar reporte: {str(e)}")
