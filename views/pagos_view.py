# views/pagos_view.py
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime


class PagosView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Frame superior: botones
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill='x', padx=5, pady=5)

        ttk.Button(top_frame, text="Registrar Pago", command=self.registrar_pago).pack(side='left', padx=5)
        ttk.Button(top_frame, text="Actualizar", command=self.load_pagos).pack(side='left', padx=5)

        # Treeview para pagos
        columns = ('id', 'fecha', 'cliente', 'factura', 'monto', 'metodo_pago', 'referencia', 'notas')
        self.pagos_tree = ttk.Treeview(self.frame, columns=columns, show='headings')

        for col in columns:
            self.pagos_tree.heading(col, text=col.capitalize().replace('_', ' '))
            self.pagos_tree.column(col, width=120)

        self.pagos_tree.pack(fill='both', expand=True, padx=5, pady=5)

    def load_pagos(self):
        pagos = self.app.get_db().fetch_all(
            """SELECT p.id, p.fecha, c.nombre, f.numero_factura, p.monto, p.metodo_pago, p.referencia, p.notas
               FROM pagos p
               JOIN clientes c ON p.cliente_id = c.id
               LEFT JOIN facturas f ON p.factura_id = f.id
               ORDER BY p.fecha DESC"""
        )

        for item in self.pagos_tree.get_children():
            self.pagos_tree.delete(item)

        for p in pagos:
            factura_str = p[3] if p[3] else "-"
            self.pagos_tree.insert('', 'end', values=(p[0], p[1], p[2], factura_str, f"${p[4]:.2f}", p[5], p[6] or "", p[7] or ""))

    def registrar_pago(self):
        PagoDialog(self.frame, self.app, self.load_pagos)


class PagoDialog:
    def __init__(self, parent, app, callback, cliente_id=None, cliente_nombre=None):
        self.app = app
        self.callback = callback
        self.cliente_id = cliente_id
        self.cliente_nombre = cliente_nombre

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Registrar Pago")
        self.dialog.geometry("450x420")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        # Selección de cliente
        ttk.Label(self.dialog, text="Cliente:").pack(anchor='w', padx=15, pady=(15, 0))
        self.cliente_combobox = ttk.Combobox(self.dialog, state="readonly", width=50)
        self.cliente_combobox.pack(padx=15, pady=(0, 10))
        self.clientes_data = self.app.get_db().fetch_all(
            "SELECT id, nombre FROM clientes WHERE activo = 1 ORDER BY nombre"
        )
        self.cliente_combobox['values'] = [f"{c[1]}" for c in self.clientes_data]
        if self.clientes_data:
            if self.cliente_id:
                idx = next((i for i, c in enumerate(self.clientes_data) if c[0] == self.cliente_id), 0)
                self.cliente_combobox.current(idx)
            else:
                self.cliente_combobox.current(0)
        self.cliente_combobox.bind('<<ComboboxSelected>>', self.on_cliente_cambiado)
        self.on_cliente_cambiado(None)

        # Saldo del cliente
        self.saldo_var = tk.StringVar(value="Saldo adeudado: $0.00")
        ttk.Label(self.dialog, textvariable=self.saldo_var, font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(0, 10))

        # Campos
        fields = [
            ("Monto a pagar:", "monto_entry", ""),
            ("Método de pago:", "metodo_entry", "efectivo"),
            ("Referencia:", "referencia_entry", ""),
            ("Notas:", "notas_entry", ""),
        ]

        self.entries = {}
        for label_text, attr_name, default_value in fields:
            ttk.Label(self.dialog, text=label_text).pack(anchor='w', padx=15, pady=(5, 0))
            entry = ttk.Entry(self.dialog, width=50)
            entry.pack(padx=15, pady=(0, 10))
            entry.insert(0, default_value)
            self.entries[attr_name] = entry

        # Facturas pendientes del cliente
        ttk.Label(self.dialog, text="Aplicar a factura (opcional):").pack(anchor='w', padx=15, pady=(10, 0))
        self.factura_combobox = ttk.Combobox(self.dialog, state="readonly", width=48)
        self.factura_combobox.pack(padx=15, pady=(0, 10))
        self.facturas_data = []
        self.cargar_facturas_pendientes()

        # Botones
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=20)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Registrar Pago", command=self.registrar_pago).pack(side='right', padx=10)

        self.entries['monto_entry'].focus()

    def on_cliente_cambiado(self, event):
        if self.clientes_data and self.cliente_combobox.current() >= 0:
            self.cliente_id = self.clientes_data[self.cliente_combobox.current()][0]
            self.cliente_nombre = self.clientes_data[self.cliente_combobox.current()][1]
            saldo = self.app.get_db().fetch_one(
                "SELECT saldo_adeudado FROM clientes WHERE id = ?", (self.cliente_id,)
            )
            saldo_val = saldo[0] if saldo else 0
            self.saldo_var.set(f"Saldo adeudado: ${saldo_val:.2f}")
            self.cargar_facturas_pendientes()

    def cargar_facturas_pendientes(self):
        if not self.cliente_id:
            self.factura_combobox['values'] = []
            return
        self.facturas_data = self.app.get_db().fetch_all(
            """SELECT id, numero_factura, total FROM facturas
               WHERE cliente_id = ? AND estado = 'pendiente' ORDER BY fecha""",
            (self.cliente_id,)
        )
        self.factura_combobox['values'] = [f"{f[1]} - ${f[2]:.2f}" for f in self.facturas_data]
        if self.facturas_data:
            self.factura_combobox.current(0)
        else:
            self.factura_combobox.set('')

    def registrar_pago(self):
        monto_str = self.entries['monto_entry'].get().strip()
        metodo = self.entries['metodo_entry'].get().strip()
        referencia = self.entries['referencia_entry'].get().strip()
        notas = self.entries['notas_entry'].get().strip()

        if not monto_str:
            messagebox.showerror("Error", "El monto es obligatorio")
            return

        try:
            monto = float(monto_str)
            if monto <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "El monto debe ser un número mayor a 0")
            return

        factura_id = None
        if self.facturas_data and self.factura_combobox.current() >= 0:
            factura_id = self.facturas_data[self.factura_combobox.current()][0]

        try:
            fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.app.get_db().execute_query(
                """INSERT INTO pagos (cliente_id, factura_id, monto, fecha, metodo_pago, referencia, notas)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (self.cliente_id, factura_id, monto, fecha, metodo, referencia, notas)
            )

            # Actualizar saldo adeudado del cliente
            self.app.get_db().execute_query(
                "UPDATE clientes SET saldo_adeudado = MAX(0, saldo_adeudado - ?) WHERE id = ?",
                (monto, self.cliente_id)
            )

            # Si se pagó una factura específica y cubre el total, marcarla como pagada
            if factura_id:
                factura = self.app.get_db().fetch_one("SELECT total FROM facturas WHERE id = ?", (factura_id,))
                if factura and monto >= factura[0]:
                    self.app.get_db().execute_query(
                        "UPDATE facturas SET estado = 'pagada' WHERE id = ?", (factura_id,)
                    )

            self.callback()
            self.dialog.destroy()
            messagebox.showinfo("Éxito", "Pago registrado correctamente")

        except Exception as e:
            messagebox.showerror("Error", f"Error al registrar pago: {str(e)}")
