"""Punto de entrada principal de la aplicacion de consola Viajes Aventura.

Uso:
    python main.py configurar   # Genera .env con clave Fernet unica e inicializa la BD
    python main.py alta-admin   # Crea la cuenta inicial de administrador
    python main.py              # Inicia la interfaz interactiva en consola
"""

from __future__ import annotations

import getpass
import sys

from cli.interfaz import InterfazConsola, construir_aplicacion
from dominio.excepciones import ErrorViajesAventura
from infraestructura.configuracion import cargar_configuracion, inicializar_archivo_env


def _comando_configurar() -> int:
    ruta_env, creado = inicializar_archivo_env()
    if creado:
        print(f"[OK] Archivo {ruta_env.name} creado con una clave Fernet unica.")
    else:
        print(f"[Info] {ruta_env.name} ya existe; no se sobrescribio para proteger los datos.")

    config = cargar_configuracion(ruta_env)
    app = construir_aplicacion(config)
    app.cerrar()
    print(f"[OK] Base de datos SQLite inicializada en: {config.ruta_bd}")
    return 0


def _comando_alta_admin() -> int:
    config = cargar_configuracion()
    app = construir_aplicacion(config)
    try:
        if app.usuario_repo.existe_administrador():
            print("[Error] Ya existe un administrador registrado en la base de datos.")
            return 1

        print("=== Creacion de Administrador Inicial (Viajes Aventura) ===")
        usuario = input("Nombre de usuario: ").strip()
        nombre = input("Nombre completo: ").strip()
        correo = input("Correo electronico: ").strip()
        rut = input("RUT chileno (ej. 12345678-5): ").strip()
        telefono = input("Telefono (ej. +56912345678): ").strip()
        area = input("Area de gestion [Operaciones]: ").strip() or "Operaciones"
        print("Contrasena: 12-128 caracteres, mayuscula, minuscula, numero y simbolo.")
        clave = getpass.getpass("Contrasena: ")
        confirma = getpass.getpass("Confirme contrasena: ")
        if clave != confirma:
            print("[Error] Las contrasenas no coinciden.")
            return 1

        admin = app.auth.registrar_administrador(
            nombre_usuario=usuario,
            nombre_completo=nombre,
            correo=correo,
            rut=rut,
            telefono=telefono,
            contrasena=clave,
            area_gestion=area,
        )
        print(f"[OK] Administrador '{admin.nombre_usuario}' creado con exito.")
        return 0
    finally:
        app.cerrar()


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if args and args[0] == "configurar":
            return _comando_configurar()
        if args and args[0] == "alta-admin":
            return _comando_alta_admin()
        if args:
            print("Comandos disponibles: configurar | alta-admin | (sin argumentos para CLI)")
            return 2

        config = cargar_configuracion()
        app = construir_aplicacion(config)
        try:
            InterfazConsola(app).ejecutar()
        finally:
            app.cerrar()
        return 0
    except ErrorViajesAventura as exc:
        print(f"[Error] {exc}")
        return 1
    except KeyboardInterrupt:
        print("\nOperacion interrumpida por el usuario.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
