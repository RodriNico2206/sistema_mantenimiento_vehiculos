# views/dashboard_view.py
import tkinter as tk
from tkinter import ttk


class DashboardView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Contenedor con scroll para las tarjetas
        canvas = tk.Canvas(self.frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.frame, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar.pack(side="right", fill="y")

        # Título
        ttk.Label(
            self.scrollable_frame,
            text="Panel de Control - Resumen del Sistema",
            font=("Arial", 14, "bold")
        ).pack(pady=(10, 20))

        # Grid de tarjetas (centrado horizontalmente)
        self.tarjetas_frame = ttk.Frame(self.scrollable_frame)
        self.tarjetas_frame.pack(anchor='center', padx=20, pady=10)

        self.tarjetas = {}
        self.crear_tarjetas()

        # Botón de actualizar
        ttk.Button(
            self.scrollable_frame,
            text="Actualizar estadísticas",
            command=self.cargar_estadisticas
        ).pack(pady=20)

        self.cargar_estadisticas()

    def crear_tarjetas(self):
        """Crea las tarjetas vacías con su diseño"""
        definiciones = [
            ("total_vehiculos", "🚗 Vehículos Registrados", "#2980b9"),
            ("servicios_mes", "🔧 Servicios este Mes", "#27ae60"),
            ("costo_mes", "💰 Ingresos Servicios Mes", "#f39c12"),
            ("total_clientes", "👥 Total Clientes", "#8e44ad"),
            ("clientes_deudores", "⚠️ Clientes Deudores", "#c0392b"),
            ("saldo_total_adeudado", "💵 Saldo Total Adeudado", "#d35400"),
            ("facturas_pendientes", "📄 Facturas Pendientes", "#16a085"),
            ("monto_pendiente_facturas", "🧾 Monto Pendiente Facturas", "#7f8c8d"),
            ("vehiculos_alerta_servicio", "🚨 Vehículos con Servicio Próximo", "#e67e22"),
        ]

        for i, (key, titulo, color) in enumerate(definiciones):
            fila = i // 3
            col = i % 3

            card = ttk.LabelFrame(self.tarjetas_frame, text=titulo, padding=15)
            card.grid(row=fila, column=col, padx=10, pady=10, sticky="nsew")

            valor_label = ttk.Label(
                card,
                text="0",
                font=("Arial", 24, "bold"),
                foreground=color
            )
            valor_label.pack(pady=(10, 5))

            self.tarjetas[key] = valor_label

        # Configurar pesos para que se expandan uniformemente
        for c in range(3):
            self.tarjetas_frame.grid_columnconfigure(c, weight=1)

    def cargar_estadisticas(self):
        """Carga las estadísticas desde la base de datos y actualiza las tarjetas"""
        try:
            stats = self.app.get_db().obtener_estadisticas_dashboard()

            formateo = {
                "total_vehiculos": lambda v: str(v),
                "servicios_mes": lambda v: str(v),
                "costo_mes": lambda v: f"${v:,.2f}",
                "total_clientes": lambda v: str(v),
                "clientes_deudores": lambda v: str(v),
                "saldo_total_adeudado": lambda v: f"${v:,.2f}",
                "facturas_pendientes": lambda v: str(v),
                "monto_pendiente_facturas": lambda v: f"${v:,.2f}",
                "vehiculos_alerta_servicio": lambda v: str(v),
            }

            for key, label in self.tarjetas.items():
                valor = stats.get(key, 0)
                texto = formateo.get(key, lambda v: str(v))(valor)
                label.config(text=texto)

        except Exception as e:
            import traceback
            traceback.print_exc()
            for key, label in self.tarjetas.items():
                label.config(text="Error")
