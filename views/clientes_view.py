# views/clientes_view.py
import tkinter as tk
from tkinter import ttk, messagebox


class ClientesView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Treeview para clientes
        columns = ('id', 'nombre', 'telefono', 'email', 'direccion', 'saldo_adeudado', 'activo')
        self.clientes_tree = ttk.Treeview(self.frame, columns=columns, show='headings')

        for col in columns:
            self.clientes_tree.heading(col, text=col.capitalize().replace('_', ' '))
            self.clientes_tree.column(col, width=120)

        self.clientes_tree.pack(fill='both', expand=True, padx=5, pady=5)

        # Botones
        button_frame = ttk.Frame(self.frame)
        button_frame.pack(fill='x', pady=5)

        left_button_frame = ttk.Frame(button_frame)
        left_button_frame.pack(side='left')

        ttk.Button(left_button_frame, text="Agregar Cliente", command=self.agregar_cliente).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Editar Cliente", command=self.editar_cliente).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Eliminar Cliente", command=self.eliminar_cliente).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Registrar Pago", command=self.registrar_pago).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Actualizar", command=self.load_clientes).pack(side='left', padx=5)

    def load_clientes(self):
        clientes = self.app.get_db().fetch_all(
            "SELECT id, nombre, telefono, email, direccion, saldo_adeudado, activo FROM clientes ORDER BY nombre"
        )

        for item in self.clientes_tree.get_children():
            self.clientes_tree.delete(item)

        for cliente in clientes:
            valores = list(cliente)
            # Resaltar clientes con saldo adeudado > 0
            tags = ()
            if cliente[5] and cliente[5] > 0:
                tags = ('deudor',)
            elif not cliente[6]:
                tags = ('inactivo',)
            self.clientes_tree.insert('', 'end', values=valores, tags=tags)

        self.clientes_tree.tag_configure('deudor', background='#fdecea', foreground='#c0392b')
        self.clientes_tree.tag_configure('inactivo', background='#ecf0f1', foreground='#7f8c8d')

    def agregar_cliente(self):
        ClienteDialog(self.frame, self.app, self.load_clientes)

    def editar_cliente(self):
        selection = self.clientes_tree.selection()
        if selection:
            item = self.clientes_tree.item(selection[0])
            ClienteDialog(self.frame, self.app, self.load_clientes, item['values'])
        else:
            messagebox.showerror("Error", "Seleccione un cliente para editar")

    def eliminar_cliente(self):
        selection = self.clientes_tree.selection()
        if selection:
            item = self.clientes_tree.item(selection[0])
            if messagebox.askyesno("Confirmar", "¿Está seguro de eliminar este cliente?"):
                try:
                    self.app.get_db().execute_query("DELETE FROM clientes WHERE id = ?", (item['values'][0],))
                    self.load_clientes()
                    messagebox.showinfo("Éxito", "Cliente eliminado correctamente")
                except Exception as e:
                    messagebox.showerror("Error", f"Error al eliminar cliente: {str(e)}")
        else:
            messagebox.showerror("Error", "Seleccione un cliente para eliminar")

    def registrar_pago(self):
        selection = self.clientes_tree.selection()
        if selection:
            item = self.clientes_tree.item(selection[0])
            PagoDialog(self.frame, self.app, self.load_clientes, cliente_id=item['values'][0],
                       cliente_nombre=item['values'][1])
        else:
            messagebox.showerror("Error", "Seleccione un cliente para registrar un pago")


class ClienteDialog:
    def __init__(self, parent, app, callback, cliente_data=None):
        self.app = app
        self.callback = callback
        self.cliente_data = cliente_data

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Agregar Cliente" if not cliente_data else "Editar Cliente")
        self.dialog.geometry("400x380")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        fields = [
            ("Nombre:", "nombre_entry", ""),
            ("Teléfono:", "telefono_entry", ""),
            ("Dirección:", "direccion_entry", ""),
            ("Email:", "email_entry", ""),
            ("Saldo Adeudado:", "saldo_entry", "0"),
        ]

        self.entries = {}
        for i, (label_text, attr_name, default_value) in enumerate(fields):
            ttk.Label(self.dialog, text=label_text).grid(row=i, column=0, padx=5, pady=5, sticky='e')
            entry = ttk.Entry(self.dialog, width=35)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entry.insert(0, default_value)
            self.entries[attr_name] = entry

        # Checkbox activo
        self.activo_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.dialog, text="Cliente activo", variable=self.activo_var).grid(
            row=len(fields), column=0, columnspan=2, pady=10
        )

        # Llenar campos si es edición
        if self.cliente_data:
            # cliente_data: (id, nombre, telefono, email, direccion, saldo_adeudado, activo)
            self.entries['nombre_entry'].insert(0, self.cliente_data[1])
            self.entries['telefono_entry'].insert(0, self.cliente_data[2] or "")
            self.entries['direccion_entry'].insert(0, self.cliente_data[3] or "")
            self.entries['email_entry'].insert(0, self.cliente_data[4] or "")
            self.entries['saldo_entry'].insert(0, str(self.cliente_data[5] or 0))
            self.activo_var.set(bool(self.cliente_data[6]))

        # Botones
        button_frame = ttk.Frame(self.dialog)
        button_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=20)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Guardar", command=self.guardar_cliente).pack(side='right', padx=10)

        self.entries['nombre_entry'].focus()

    def guardar_cliente(self):
        nombre = self.entries['nombre_entry'].get().strip()
        telefono = self.entries['telefono_entry'].get().strip()
        direccion = self.entries['direccion_entry'].get().strip()
        email = self.entries['email_entry'].get().strip()
        saldo_str = self.entries['saldo_entry'].get().strip()

        if not nombre:
            messagebox.showerror("Error", "El nombre es obligatorio")
            return

        try:
            saldo = float(saldo_str) if saldo_str else 0.0
        except ValueError:
            messagebox.showerror("Error", "El saldo debe ser un número válido")
            return

        activo = 1 if self.activo_var.get() else 0

        try:
            if self.cliente_data:  # Edición
                self.app.get_db().execute_query(
                    """UPDATE clientes SET nombre=?, telefono=?, direccion=?, email=?,
                       saldo_adeudado=?, activo=? WHERE id=?""",
                    (nombre, telefono, direccion, email, saldo, activo, self.cliente_data[0])
                )
            else:  # Inserción
                self.app.get_db().execute_query(
                    """INSERT INTO clientes (nombre, telefono, direccion, email, saldo_adeudado, activo)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (nombre, telefono, direccion, email, saldo, activo)
                )

            self.callback()
            self.dialog.destroy()
            messagebox.showinfo("Éxito", "Cliente guardado correctamente")

        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar cliente: {str(e)}")


class PagoDialog:
    def __init__(self, parent, app, callback, cliente_id, cliente_nombre):
        self.app = app
        self.callback = callback
        self.cliente_id = cliente_id
        self.cliente_nombre = cliente_nombre

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Registrar Pago")
        self.dialog.geometry("400x380")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        ttk.Label(self.dialog, text=f"Cliente: {self.cliente_nombre}",
                  font=('Arial', 11, 'bold')).pack(pady=(15, 5))

        fields = [
            ("Monto a pagar:", "monto_entry", ""),
            ("Método de pago:", "metodo_entry", "efectivo"),
            ("Referencia:", "referencia_entry", ""),
            ("Notas:", "notas_entry", ""),
        ]

        self.entries = {}
        for i, (label_text, attr_name, default_value) in enumerate(fields):
            ttk.Label(self.dialog, text=label_text).pack(anchor='w', padx=20, pady=(5, 0))
            entry = ttk.Entry(self.dialog, width=35)
            entry.pack(padx=20, pady=(0, 10))
            entry.insert(0, default_value)
            self.entries[attr_name] = entry

        # Combobox de facturas pendientes del cliente
        ttk.Label(self.dialog, text="Aplicar a factura (opcional):").pack(anchor='w', padx=20, pady=(10, 0))
        self.factura_combobox = ttk.Combobox(self.dialog, state="readonly", width=33)
        self.factura_combobox.pack(padx=20, pady=(0, 10))
        self.cargar_facturas_pendientes()

        # Botones
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=20)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Registrar Pago", command=self.registrar_pago).pack(side='right', padx=10)

        self.entries['monto_entry'].focus()

    def cargar_facturas_pendientes(self):
        facturas = self.app.get_db().fetch_all(
            """SELECT f.id, f.numero_factura, f.total
               FROM facturas f
               WHERE f.cliente_id = ? AND f.estado = 'pendiente'
               ORDER BY f.fecha""",
            (self.cliente_id,)
        )
        self.facturas_data = facturas
        self.factura_combobox['values'] = [
            f"{f[1]} - ${f[2]:.2f}" for f in facturas
        ]
        if facturas:
            self.factura_combobox.current(0)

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
        if hasattr(self, 'facturas_data') and self.factura_combobox.current() >= 0:
            factura_id = self.facturas_data[self.factura_combobox.current()][0]

        try:
            from datetime import datetime
            fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.app.get_db().execute_query(
                """INSERT INTO pagos (cliente_id, factura_id, monto, fecha, metodo_pago, referencia, notas)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (self.cliente_id, factura_id, monto, fecha, metodo, referencia, notas)
            )

            # Actualizar saldo adeudado del cliente (restar el pago)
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
