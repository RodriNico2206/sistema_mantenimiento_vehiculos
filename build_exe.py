# build_exe.py
"""
Script para construir el ejecutable de Windows (.exe)
Sistema de Mantenimiento de Vehículos - Tkinter + SQLite

No requiere archivo .spec. Genera todo directamente con argumentos de PyInstaller.

Uso:
    python build_exe.py
"""

import os
import sys
import subprocess
import shutil


def limpiar_todo():
    """Elimina carpetas de caché, build, dist y archivos .spec antiguos"""
    carpetas = ['build', 'dist', 'temps_files', '__pycache__']
    for carpeta in carpetas:
        ruta = os.path.join(os.getcwd(), carpeta)
        if os.path.exists(ruta):
            print(f"🗑 Eliminando {carpeta}/...")
            shutil.rmtree(ruta)

    # Eliminar archivos .spec en la raiz (se regeneran si es necesario)
    for archivo in os.listdir('.'):
        if archivo.endswith('.spec'):
            print(f"🗑 Eliminando {archivo}...")
            os.remove(archivo)

    # Limpiar __pycache__ en subcarpetas
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            shutil.rmtree(os.path.join(root, '__pycache__'), ignore_errors=True)
            dirs.remove('__pycache__')


def verificar_pyinstaller():
    """Verifica si PyInstaller está instalado"""
    try:
        import PyInstaller
        print(f"✓ PyInstaller {PyInstaller.__version__} está instalado")
        return True
    except ImportError:
        print("✗ PyInstaller no está instalado")
        print("Instálalo con: pip install pyinstaller")
        return False


def agregar_archivos_datos(cmd):
    """Agrega carpetas y archivos de datos al ejecutable (templates, assets, etc.)"""
    import platform
    separador = ';' if platform.system() == 'Windows' else ':'

    carpeta_raiz = os.getcwd()

    carpetas_datos = [
        ('templates', 'templates'),
        ('assets', 'assets'),
    ]

    for carpeta_origen, carpeta_destino in carpetas_datos:
        ruta_origen = os.path.abspath(os.path.join(carpeta_raiz, carpeta_origen))
        if os.path.exists(ruta_origen):
            cmd.append(f"--add-data={ruta_origen}{separador}{carpeta_destino}")
            print(f"    Incluyendo datos: {ruta_origen} -> {carpeta_destino}/")


def encontrar_ejecutable(dist_dir, nombre_base):
    """Busca el ejecutable generado en dist_dir.
    
    PyInstaller puede generar:
    - Un archivo .exe (Windows, modo --onefile)
    - Un archivo sin extensión (Linux/macOS, modo --onefile)
    - Una carpeta con el nombre base (modo --onedir)
    
    Retorna la ruta completa al ejecutable o None.
    """
    # 1. Buscar archivo .exe directo
    exe_con_extension = os.path.join(dist_dir, f"{nombre_base}.exe")
    if os.path.isfile(exe_con_extension):
        return exe_con_extension

    # 2. Buscar archivo sin extensión (Linux/macOS)
    exe_sin_extension = os.path.join(dist_dir, nombre_base)
    if os.path.isfile(exe_sin_extension):
        return exe_sin_extension

    # 3. Buscar carpeta generada (modo --onedir) y buscar el exe dentro
    carpeta_posible = os.path.join(dist_dir, nombre_base)
    if os.path.isdir(carpeta_posible):
        # Dentro de la carpeta buscar el ejecutable principal
        for entrada in os.listdir(carpeta_posible):
            ruta_entrada = os.path.join(carpeta_posible, entrada)
            if os.path.isfile(ruta_entrada) and entrada == nombre_base:
                return ruta_entrada
            if os.path.isfile(ruta_entrada) and entrada == f"{nombre_base}.exe":
                return ruta_entrada

    # 4. Como último recurso, listar todo lo que haya en dist y buscar coincidencia
    if os.path.isdir(dist_dir):
        for entrada in os.listdir(dist_dir):
            ruta_entrada = os.path.join(dist_dir, entrada)
            if os.path.isfile(ruta_entrada) and entrada.startswith(nombre_base):
                return ruta_entrada

    return None


def construir_ejecutable():
    """Construye el ejecutable usando PyInstaller directamente sin .spec"""
    print("▶ Iniciando construcción limpia del ejecutable...")

    # Verificar que main.py existe
    if not os.path.exists('main.py'):
        print("✗ Error: No se encontró main.py en la carpeta actual")
        print("  Asegúrate de ejecutar este script desde la carpeta del proyecto")
        return False

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconsole",           # Sin ventana de consola (app de Windows)
        "--onedir",              # Generar carpeta con el ejecutable y sus dependencias
        "--name", "SistemaMantenimientoVehiculos",
        "--distpath", "temps_files",  # Carpeta de salida en la raíz del proyecto
        "--workpath", "temps_files/build",  # Carpeta de trabajo temporal dentro de temps_files/
        "--specpath", "temps_files",  # Donde guardar el .spec dentro de temps_files/
    ]

    # Agregar archivos de datos (plantillas HTML, imágenes, etc.)
    agregar_archivos_datos(cmd)

    cmd.append("main.py")  # Punto de entrada

    print(f"▶ Ejecutando PyInstaller...")
    print(f"    Comando: {' '.join(cmd)}")
    print("")

    resultado = subprocess.run(cmd)

    if resultado.returncode == 0:
        nombre_base = "SistemaMantenimientoVehiculos"
        exe_path = encontrar_ejecutable('temps_files', nombre_base)

        if exe_path and os.path.exists(exe_path):
            tamano = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"\n✓ ¡Ejecutable construido exitosamente!")
            print(f"  Ubicación: {exe_path}")
            print(f"  Tamaño: {tamano:.2f} MB")
            return True
        else:
            print("\n✗ Error: No se encontró el archivo ejecutable después de construir")
            print(f"  Contenido de temps_files/: {os.listdir('temps_files') if os.path.exists('temps_files') else 'no existe'}")
            return False
    else:
        print("\n✗ Error al construir el ejecutable")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("  Constructor de Ejecutable - Sistema Mantenimiento Vehículos")
    print("=" * 60)

    if not verificar_pyinstaller():
        sys.exit(1)

    limpiar_todo()
    exito = construir_ejecutable()

    if exito:
        print("\n" + "=" * 60)
        print("  ¡Listo! El ejecutable está en la carpeta temps_files/")
        print("=" * 60)
    else:
        sys.exit(1)