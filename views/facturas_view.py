# views/facturas_view.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import os


class FacturasView:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Frame superior: controles
        top_frame = ttk.Frame(self.frame)
        top_frame.pack(fill='x', padx=5, pady=5)

        ttk.Button(top_frame, text="Generar Factura", command=self.generar_factura).pack(side='left', padx=5)
        ttk.Button(top_frame, text="Ver Detalle", command=self.ver_detalle).pack(side='left', padx=5)
        ttk.Button(top_frame, text="Generar Ticket", command=self.generar_ticket).pack(side='left', padx=5)
        ttk.Button(top_frame, text="Actualizar", command=self.load_facturas).pack(side='left', padx=5)

        # Treeview para facturas
        columns = ('id', 'numero_factura', 'cliente', 'fecha', 'subtotal', 'iva', 'total', 'estado')
        self.facturas_tree = ttk.Treeview(self.frame, columns=columns, show='headings')

        for col in columns:
            self.facturas_tree.heading(col, text=col.capitalize().replace('_', ' '))
            self.facturas_tree.column(col, width=120)

        self.facturas_tree.pack(fill='both', expand=True, padx=5, pady=5)

        self.factura_seleccionada_id = None

    def load_facturas(self):
        facturas = self.app.get_db().fetch_all(
            """SELECT f.id, f.numero_factura, c.nombre, f.fecha, f.subtotal, f.iva, f.total, f.estado
               FROM facturas f
               JOIN clientes c ON f.cliente_id = c.id
               ORDER BY f.fecha DESC"""
        )

        for item in self.facturas_tree.get_children():
            self.facturas_tree.delete(item)

        for f in facturas:
            tags = ()
            if f[7] == 'pendiente':
                tags = ('pendiente',)
            elif f[7] == 'pagada':
                tags = ('pagada',)
            elif f[7] == 'anulada':
                tags = ('anulada',)
            self.facturas_tree.insert('', 'end', values=f, tags=tags)

        self.facturas_tree.tag_configure('pendiente', background='#fdecea', foreground='#c0392b')
        self.facturas_tree.tag_configure('pagada', background='#e8f8f5', foreground='#27ae60')
        self.facturas_tree.tag_configure('anulada', background='#ecf0f1', foreground='#7f8c8d')

        self.facturas_tree.bind('<<TreeviewSelect>>', self.on_factura_seleccionada)

    def on_factura_seleccionada(self, event):
        selection = self.facturas_tree.selection()
        if selection:
            item = self.facturas_tree.item(selection[0])
            self.factura_seleccionada_id = item['values'][0]

    def generar_factura(self):
        GenerarFacturaDialog(self.frame, self.app, self.load_facturas)

    def ver_detalle(self):
        if not self.factura_seleccionada_id:
            messagebox.showerror("Error", "Seleccione una factura")
            return
        VerDetalleFacturaDialog(self.frame, self.app, self.factura_seleccionada_id)

    def generar_ticket(self):
        if not self.factura_seleccionada_id:
            messagebox.showerror("Error", "Seleccione una factura para generar el ticket")
            return
        factura = self.app.get_db().fetch_one(
            """SELECT f.id, f.numero_factura, c.nombre, c.telefono, c.direccion, f.fecha,
                      f.subtotal, f.iva, f.total, f.estado, f.notas
               FROM facturas f JOIN clientes c ON f.cliente_id = c.id WHERE f.id = ?""",
            (self.factura_seleccionada_id,)
        )
        if not factura:
            messagebox.showerror("Error", "No se encontró la factura")
            return

        detalle = self.app.get_db().fetch_all(
            """SELECT descripcion, cantidad, precio_unitario, subtotal
               FROM factura_detalle WHERE factura_id = ?""",
            (self.factura_seleccionada_id,)
        )

        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Archivo de texto", "*.txt"), ("All files", "*.*")],
            title="Guardar Ticket",
            initialfile=f"ticket_{factura[1]}.txt"
        )
        if not filepath:
            return

        lineas = []
        lineas.append("=" * 40)
        lineas.append("          TICKET / FACTURA")
        lineas.append("=" * 40)
        lineas.append(f"Número: {factura[1]}")
        lineas.append(f"Fecha: {factura[5]}")
        lineas.append("-" * 40)
        lineas.append(f"Cliente: {factura[2]}")
        if factura[3]:
            lineas.append(f"Teléfono: {factura[3]}")
        if factura[4]:
            lineas.append(f"Dirección: {factura[4]}")
        lineas.append("-" * 40)
        lineas.append(f"{'Descripción':<25} {'Cant':>5} {'P.Unit':>8} {'Subtotal':>9}")
        lineas.append("-" * 40)
        for d in detalle:
            lineas.append(f"{d[0]:<25} {d[1]:>5} {d[2]:>8.2f} {d[3]:>9.2f}")
        lineas.append("-" * 40)
        lineas.append(f"{'Subtotal':<38} {factura[6]:>10.2f}")
        lineas.append(f"{'IVA':<38} {factura[7]:>10.2f}")
        lineas.append(f"{'TOTAL':<38} {factura[8]:>10.2f}")
        lineas.append("-" * 40)
        lineas.append(f"Estado: {factura[9]}")
        if factura[10]:
            lineas.append(f"Notas: {factura[10]}")
        lineas.append("=" * 40)
        lineas.append("          ¡Gracias por su preferencia!")
        lineas.append("=" * 40)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("\n".join(lineas))
            messagebox.showinfo("Éxito", f"Ticket guardado en:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar ticket: {str(e)}")


class GenerarFacturaDialog:
    def __init__(self, parent, app, callback):
        self.app = app
        self.callback = callback

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Generar Factura")
        self.dialog.geometry("550x600")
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
            self.cliente_combobox.current(0)

        # Servicios del cliente (por vehículo)
        ttk.Label(self.dialog, text="Seleccionar servicios a facturar:").pack(anchor='w', padx=15, pady=(10, 0))

        # Frame con scroll para servicios
        frame_servicios = ttk.Frame(self.dialog)
        frame_servicios.pack(fill='both', expand=True, padx=15, pady=5)

        self.servicios_tree = ttk.Treeview(
            frame_servicios,
            columns=('vehiculo', 'fecha', 'tipo', 'costo'),
            show='headings',
            height=10,
            selectmode='extended'
        )
        self.servicios_tree.heading('vehiculo', text='Vehículo')
        self.servicios_tree.heading('fecha', text='Fecha')
        self.servicios_tree.heading('tipo', text='Tipo de Servicio')
        self.servicios_tree.heading('costo', text='Costo')
        self.servicios_tree.column('vehiculo', width=140)
        self.servicios_tree.column('fecha', width=100)
        self.servicios_tree.column('tipo', width=150)
        self.servicios_tree.column('costo', width=80)

        scrollbar = ttk.Scrollbar(frame_servicios, orient='vertical', command=self.servicios_tree.yview)
        self.servicios_tree.configure(yscroll=scrollbar.set)
        self.servicios_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.servicios_tree.bind('<<TreeviewSelect>>', self.on_servicio_seleccionado)
        self.cargar_servicios()

        # Detalle editable (descripción y precio)
        ttk.Label(self.dialog, text="Detalle de la factura:").pack(anchor='w', padx=15, pady=(10, 0))

        self.detalle_tree = ttk.Treeview(
            self.dialog,
            columns=('descripcion', 'cantidad', 'precio', 'subtotal'),
            show='headings',
            height=6
        )
        self.detalle_tree.heading('descripcion', text='Descripción')
        self.detalle_tree.heading('cantidad', text='Cantidad')
        self.detalle_tree.heading('precio', text='Precio Unit.')
        self.detalle_tree.heading('subtotal', text='Subtotal')
        self.detalle_tree.column('descripcion', width=200)
        self.detalle_tree.column('cantidad', width=70)
        self.detalle_tree.column('precio', width=90)
        self.detalle_tree.column('subtotal', width=90)
        self.detalle_tree.pack(fill='x', padx=15, pady=5)

        # Botones para agregar/quitar detalle
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(fill='x', padx=15, pady=5)
        ttk.Button(btn_frame, text="Agregar servicio seleccionado", command=self.agregar_servicio_detalle).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="Quitar seleccionado", command=self.quitar_detalle).pack(side='left', padx=5)

        # Totales
        self.total_var = tk.StringVar(value="Total: $0.00")
        ttk.Label(self.dialog, textvariable=self.total_var, font=('Arial', 11, 'bold')).pack(anchor='e', padx=15, pady=(5, 10))

        # Botones principales
        btn_guardar = ttk.Frame(self.dialog)
        btn_guardar.pack(pady=15)
        ttk.Button(btn_guardar, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(btn_guardar, text="Generar Factura", command=self.generar).pack(side='right', padx=10)

    def cargar_servicios(self):
        # Cargar servicios de vehículos del cliente seleccionado (si hay cliente) o todos
        # Por simplicidad, mostramos servicios sin facturar (que no estén en factura_detalle)
        servicios = self.app.get_db().fetch_all(
            """SELECT s.id, v.placa, v.marca, v.modelo, s.fecha_servicio, s.tipo_servicio, s.costo
               FROM servicios s
               JOIN vehiculos v ON s.vehiculo_id = v.id
               WHERE s.id NOT IN (SELECT servicio_id FROM factura_detalle WHERE servicio_id IS NOT NULL)
               ORDER BY s.fecha_servicio DESC"""
        )
        self.servicios_data = servicios
        for s in servicios:
            self.servicios_tree.insert('', 'end', values=(f"{s[1]} {s[2]} {s[3]}", s[4], s[5], f"${s[6]:.2f}"), tags=(s[0],))

    def on_servicio_seleccionado(self, event):
        pass

    def agregar_servicio_detalle(self):
        selection = self.servicios_tree.selection()
        if not selection:
            messagebox.showerror("Error", "Seleccione un servicio de la lista")
            return

        item = self.servicios_tree.item(selection[0])
        servicio_id = item['tags'][0]
        valores = item['values']

        # Buscar datos completos del servicio
        servicio = next((s for s in self.servicios_data if s[0] == int(servicio_id)), None)
        if not servicio:
            return

        # Agregar al detalle
        descripcion = f"{servicio[5]} - {servicio[1]} {servicio[2]} {servicio[3]}"
        cantidad = 1
        precio = servicio[6]
        subtotal = precio

        self.detalle_tree.insert('', 'end', values=(descripcion, cantidad, f"{precio:.2f}", f"{subtotal:.2f}"), tags=(servicio_id,))
        self.actualizar_total()

    def quitar_detalle(self):
        selection = self.detalle_tree.selection()
        if selection:
            self.detalle_tree.delete(selection[0])
            self.actualizar_total()

    def actualizar_total(self):
        total = 0.0
        for item in self.detalle_tree.get_children():
            valores = self.detalle_tree.item(item)['values']
            total += float(valores[3])
        self.total_var.set(f"Total: ${total:.2f}")

    def generar(self):
        if not self.clientes_data or self.cliente_combobox.current() < 0:
            messagebox.showerror("Error", "Seleccione un cliente")
            return

        items = self.detalle_tree.get_children()
        if not items:
            messagebox.showerror("Error", "Debe agregar al menos un servicio a la factura")
            return

        cliente_id = self.clientes_data[self.cliente_combobox.current()][0]

        # Calcular totales
        subtotal = 0.0
        detalle_items = []
        for item in items:
            valores = self.detalle_tree.item(item)['values']
            servicio_id = int(self.detalle_tree.item(item)['tags'][0])
            desc = valores[0]
            cantidad = int(valores[1])
            precio = float(valores[2])
            sub = float(valores[3])
            subtotal += sub
            detalle_items.append((servicio_id, desc, cantidad, precio, sub))

        iva_porcentaje = 21.0
        cfg = self.app.get_db().fetch_one("SELECT iva_porcentaje FROM configuracion WHERE id = 1")
        if cfg:
            iva_porcentaje = cfg[0]

        iva = round(subtotal * iva_porcentaje / 100, 2)
        total = round(subtotal + iva, 2)

        # Generar número de factura
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        numero_factura = f"FAC-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        try:
            self.app.get_db().execute_query(
                """INSERT INTO facturas (numero_factura, cliente_id, fecha, subtotal, iva, total, estado, fecha_vencimiento)
                   VALUES (?, ?, ?, ?, ?, ?, 'pendiente', ?)""",
                (numero_factura, cliente_id, fecha, subtotal, iva, total, fecha)
            )
            factura_id = self.app.get_db().fetch_one("SELECT last_insert_rowid()")[0]

            for servicio_id, desc, cantidad, precio, sub in detalle_items:
                self.app.get_db().execute_query(
                    """INSERT INTO factura_detalle (factura_id, servicio_id, descripcion, cantidad, precio_unitario, subtotal)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (factura_id, servicio_id, desc, cantidad, precio, sub)
                )

            # Actualizar saldo adeudado del cliente
            self.app.get_db().execute_query(
                "UPDATE clientes SET saldo_adeudado = saldo_adeudado + ? WHERE id = ?",
                (total, cliente_id)
            )

            self.callback()
            self.dialog.destroy()
            messagebox.showinfo("Éxito", f"Factura {numero_factura} generada correctamente. Total: ${total:.2f}")

        except Exception as e:
            messagebox.showerror("Error", f"Error al generar factura: {str(e)}")


class VerDetalleFacturaDialog:
    def __init__(self, parent, app, factura_id):
        self.app = app
        self.factura_id = factura_id

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Detalle de Factura")
        self.dialog.geometry("500x450")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        factura = self.app.get_db().fetch_one(
            """SELECT f.numero_factura, c.nombre, c.telefono, c.direccion, f.fecha,
                      f.subtotal, f.iva, f.total, f.estado, f.notas
               FROM facturas f JOIN clientes c ON f.cliente_id = c.id WHERE f.id = ?""",
            (self.factura_id,)
        )

        if factura:
            ttk.Label(self.dialog, text=f"Factura: {factura[0]}", font=('Arial', 12, 'bold')).pack(pady=(15, 5))
            ttk.Label(self.dialog, text=f"Cliente: {factura[1]}").pack(anchor='w', padx=20)
            if factura[2]:
                ttk.Label(self.dialog, text=f"Teléfono: {factura[2]}").pack(anchor='w', padx=20)
            if factura[3]:
                ttk.Label(self.dialog, text=f"Dirección: {factura[3]}").pack(anchor='w', padx=20)
            ttk.Label(self.dialog, text=f"Fecha: {factura[4]}").pack(anchor='w', padx=20)
            ttk.Label(self.dialog, text=f"Estado: {factura[8]}").pack(anchor='w', padx=20)
            if factura[9]:
                ttk.Label(self.dialog, text=f"Notas: {factura[9]}").pack(anchor='w', padx=20)

        ttk.Separator(self.dialog, orient='horizontal').pack(fill='x', padx=20, pady=10)

        # Detalle
        columns = ('descripcion', 'cantidad', 'precio', 'subtotal')
        tree = ttk.Treeview(self.dialog, columns=columns, show='headings', height=10)
        for col in columns:
            tree.heading(col, text=col.capitalize().replace('_', ' '))
            tree.column(col, width=100)
        tree.pack(fill='both', expand=True, padx=20, pady=5)

        detalle = self.app.get_db().fetch_all(
            """SELECT descripcion, cantidad, precio_unitario, subtotal
               FROM factura_detalle WHERE factura_id = ?""",
            (self.factura_id,)
        )
        for d in detalle:
            tree.insert('', 'end', values=d)

        ttk.Separator(self.dialog, orient='horizontal').pack(fill='x', padx=20, pady=10)

        if factura:
            total_frame = ttk.Frame(self.dialog)
            total_frame.pack(fill='x', padx=20, pady=5)
            ttk.Label(total_frame, text=f"Subtotal: ${factura[5]:.2f}", font=('Arial', 10)).pack(side='left')
            ttk.Label(total_frame, text=f"IVA: ${factura[6]:.2f}", font=('Arial', 10)).pack(side='right')

            total_frame2 = ttk.Frame(self.dialog)
            total_frame2.pack(fill='x', padx=20, pady=5)
            ttk.Label(total_frame2, text=f"TOTAL: ${factura[7]:.2f}", font=('Arial', 12, 'bold')).pack(side='right')

        ttk.Button(self.dialog, text="Cerrar", command=self.dialog.destroy).pack(pady=15)
