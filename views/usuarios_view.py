# views/usuarios_view.py
import tkinter as tk
from tkinter import ttk, messagebox


class UsuariosView:
    def __init__(self, parent, app, usuario_actual_id=None):
        self.app = app
        self.usuario_actual_id = usuario_actual_id
        self.frame = ttk.Frame(parent)
        self.setup_ui()

    def setup_ui(self):
        # Verificar permisos de administrador
        if not self.app.es_administrador():
            ttk.Label(
                self.frame,
                text="Acceso denegado: solo los administradores pueden gestionar usuarios",
                font=("Arial", 12, "bold"),
                foreground="#c0392b"
            ).pack(expand=True)
            return

        # Treeview para usuarios
        columns = ('id', 'username', 'nombre', 'email', 'rol', 'activo', 'fecha_creacion')
        self.usuarios_tree = ttk.Treeview(self.frame, columns=columns, show='headings')

        for col in columns:
            self.usuarios_tree.heading(col, text=col.capitalize().replace('_', ' '))
            self.usuarios_tree.column(col, width=130)

        self.usuarios_tree.pack(fill='both', expand=True, padx=5, pady=5)

        # Botones
        button_frame = ttk.Frame(self.frame)
        button_frame.pack(fill='x', pady=5)

        left_button_frame = ttk.Frame(button_frame)
        left_button_frame.pack(side='left')

        ttk.Button(left_button_frame, text="Agregar Usuario", command=self.agregar_usuario).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Editar Usuario", command=self.editar_usuario).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Cambiar Contraseña", command=self.cambiar_password).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Activar/Desactivar", command=self.activar_desactivar).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Eliminar Usuario", command=self.eliminar_usuario).pack(side='left', padx=5)
        ttk.Button(left_button_frame, text="Actualizar", command=self.load_usuarios).pack(side='left', padx=5)

    def load_usuarios(self):
        usuarios = self.app.get_db().obtener_usuarios()

        for item in self.usuarios_tree.get_children():
            self.usuarios_tree.delete(item)

        for u in usuarios:
            activo_texto = "Activo" if u[5] else "Inactivo"
            valores = (u[0], u[1], u[2], u[3], u[4], activo_texto, u[6])
            tags = ()
            if not u[5]:
                tags = ('inactivo',)
            self.usuarios_tree.insert('', 'end', values=valores, tags=tags)

        self.usuarios_tree.tag_configure('inactivo', background='#ecf0f1', foreground='#7f8c8d')

    def agregar_usuario(self):
        UsuarioDialog(self.frame, self.app, self.load_usuarios)

    def editar_usuario(self):
        selection = self.usuarios_tree.selection()
        if selection:
            item = self.usuarios_tree.item(selection[0])
            UsuarioDialog(self.frame, self.app, self.load_usuarios, item['values'])
        else:
            messagebox.showerror("Error", "Seleccione un usuario para editar")

    def cambiar_password(self):
        selection = self.usuarios_tree.selection()
        if selection:
            item = self.usuarios_tree.item(selection[0])
            CambiarPasswordDialog(self.frame, self.app, usuario_id=item['values'][0], username=item['values'][1])
        else:
            messagebox.showerror("Error", "Seleccione un usuario para cambiar su contraseña")

    def activar_desactivar(self):
        selection = self.usuarios_tree.selection()
        if not selection:
            messagebox.showerror("Error", "Seleccione un usuario")
            return

        item = self.usuarios_tree.item(selection[0])
        usuario_id = item['values'][0]
        username = item['values'][1]
        activo_texto = item['values'][5]
        nuevo_activo = 0 if activo_texto == "Activo" else 1

        # No permitir desactivar al único admin
        if nuevo_activo == 0:
            usuario = self.app.get_db().obtener_usuario_por_id(usuario_id)
            if usuario and usuario[4] == 'admin':
                admins = self.app.get_db().fetch_all(
                    "SELECT id FROM usuarios WHERE rol = 'admin' AND activo = 1"
                )
                if len(admins) <= 1:
                    messagebox.showerror("Error", "No se puede desactivar el único administrador")
                    return
            # No permitirse desactivar a sí mismo
            if self.usuario_actual_id and usuario_id == self.usuario_actual_id:
                messagebox.showerror("Error", "No puede desactivar su propio usuario")
                return

        confirmar = messagebox.askyesno(
            "Confirmar",
            f"¿{'Desactivar' if nuevo_activo == 0 else 'Activar'} el usuario '{username}'?"
        )
        if confirmar:
            try:
                self.app.get_db().actualizar_usuario(usuario_id, activo=nuevo_activo)
                self.load_usuarios()
                messagebox.showinfo("Éxito", "Usuario actualizado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"Error al actualizar usuario: {str(e)}")

    def eliminar_usuario(self):
        selection = self.usuarios_tree.selection()
        if not selection:
            messagebox.showerror("Error", "Seleccione un usuario")
            return

        item = self.usuarios_tree.item(selection[0])
        usuario_id = item['values'][0]
        username = item['values'][1]

        # No permitirse eliminar a sí mismo
        if self.usuario_actual_id and usuario_id == self.usuario_actual_id:
            messagebox.showerror("Error", "No puede eliminar su propio usuario")
            return

        if messagebox.askyesno("Confirmar", f"¿Está seguro de eliminar el usuario '{username}'?"):
            try:
                exito = self.app.get_db().eliminar_usuario(usuario_id)
                if not exito:
                    messagebox.showerror(
                        "Error",
                        "No se puede eliminar el usuario (es el único administrador o no existe)"
                    )
                    return
                self.load_usuarios()
                messagebox.showinfo("Éxito", "Usuario eliminado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"Error al eliminar usuario: {str(e)}")


class UsuarioDialog:
    def __init__(self, parent, app, callback, usuario_data=None):
        self.app = app
        self.callback = callback
        self.usuario_data = usuario_data  # (id, username, nombre, email, rol, activo, fecha_creacion)

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Agregar Usuario" if not usuario_data else "Editar Usuario")
        self.dialog.geometry("420x420")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        fields = [
            ("Usuario (username):", "username_entry", ""),
            ("Nombre completo:", "nombre_entry", ""),
            ("Email:", "email_entry", ""),
            ("Contraseña:", "password_entry", ""),
            ("Rol:", "rol_entry", "usuario"),
        ]

        self.entries = {}
        for i, (label_text, attr_name, default_value) in enumerate(fields):
            ttk.Label(self.dialog, text=label_text).grid(row=i, column=0, padx=5, pady=5, sticky='e')
            entry = ttk.Entry(self.dialog, width=35)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entry.insert(0, default_value)
            self.entries[attr_name] = entry

        # Combobox de rol (más limpio que entry libre)
        self.rol_var = tk.StringVar(value="usuario")
        ttk.Label(self.dialog, text="Rol:").grid(row=len(fields), column=0, padx=5, pady=5, sticky='e')
        rol_combo = ttk.Combobox(self.dialog, textvariable=self.rol_var, values=["admin", "usuario"], state="readonly", width=33)
        rol_combo.grid(row=len(fields), column=1, padx=5, pady=5)

        # Checkbox activo
        self.activo_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.dialog, text="Usuario activo", variable=self.activo_var).grid(
            row=len(fields) + 1, column=0, columnspan=2, pady=10
        )

        # Llenar campos si es edición
        if self.usuario_data:
            # usuario_data: (id, username, nombre, email, rol, activo, fecha_creacion)
            self.entries['username_entry'].insert(0, self.usuario_data[1])
            self.entries['nombre_entry'].insert(0, self.usuario_data[2] or "")
            self.entries['email_entry'].insert(0, self.usuario_data[3] or "")
            self.rol_var.set(self.usuario_data[4] or "usuario")
            self.activo_var.set(bool(self.usuario_data[5]))
            # En edición, el campo password se deja vacío (no se cambia si está vacío)
            self.entries['password_entry'].insert(0, "")
            self.entries['password_entry'].config(show="•")

        # Botones
        button_frame = ttk.Frame(self.dialog)
        button_frame.grid(row=len(fields) + 2, column=0, columnspan=2, pady=20)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Guardar", command=self.guardar_usuario).pack(side='right', padx=10)

        self.entries['username_entry'].focus()

    def guardar_usuario(self):
        username = self.entries['username_entry'].get().strip()
        nombre = self.entries['nombre_entry'].get().strip()
        email = self.entries['email_entry'].get().strip()
        password = self.entries['password_entry'].get().strip()
        rol = self.rol_var.get()
        activo = 1 if self.activo_var.get() else 0

        if not username:
            messagebox.showerror("Error", "El nombre de usuario es obligatorio")
            return

        if not self.usuario_data and not password:
            messagebox.showerror("Error", "La contraseña es obligatoria para usuarios nuevos")
            return

        try:
            if self.usuario_data:  # Edición
                self.app.get_db().actualizar_usuario(
                    self.usuario_data[0],
                    nombre=nombre,
                    email=email,
                    rol=rol,
                    activo=activo,
                    password=password if password else None
                )
            else:  # Inserción
                exito = self.app.get_db().crear_usuario(username, password, nombre, email, rol, activo)
                if not exito:
                    messagebox.showerror("Error", "El nombre de usuario ya existe")
                    return

            self.callback()
            self.dialog.destroy()
            messagebox.showinfo("Éxito", "Usuario guardado correctamente")

        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar usuario: {str(e)}")


class CambiarPasswordDialog:
    def __init__(self, parent, app, usuario_id, username):
        self.app = app
        self.usuario_id = usuario_id
        self.username = username

        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Cambiar Contraseña - {username}")
        self.dialog.geometry("350x250")
        self.dialog.resizable(False, False)

        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui()

    def setup_ui(self):
        ttk.Label(self.dialog, text=f"Usuario: {self.username}", font=('Arial', 11, 'bold')).pack(pady=(20, 10))

        ttk.Label(self.dialog, text="Nueva contraseña:").pack(anchor='w', padx=30, pady=(10, 0))
        self.password_entry = ttk.Entry(self.dialog, width=30, show="•")
        self.password_entry.pack(padx=30, pady=(0, 10))

        ttk.Label(self.dialog, text="Confirmar contraseña:").pack(anchor='w', padx=30, pady=(0, 0))
        self.confirm_entry = ttk.Entry(self.dialog, width=30, show="•")
        self.confirm_entry.pack(padx=30, pady=(0, 20))

        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=10)

        ttk.Button(button_frame, text="Cancelar", command=self.dialog.destroy).pack(side='left', padx=10)
        ttk.Button(button_frame, text="Cambiar", command=self.cambiar).pack(side='right', padx=10)

        self.password_entry.focus()

    def cambiar(self):
        password = self.password_entry.get().strip()
        confirm = self.confirm_entry.get().strip()

        if not password:
            messagebox.showerror("Error", "La contraseña es obligatoria")
            return
        if password != confirm:
            messagebox.showerror("Error", "Las contraseñas no coinciden")
            return

        try:
            self.app.get_db().cambiar_password(self.usuario_id, password)
            self.dialog.destroy()
            messagebox.showinfo("Éxito", "Contraseña cambiada correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al cambiar contraseña: {str(e)}")
