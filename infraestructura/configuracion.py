"""Carga segura de configuracion y secretos desde variables de entorno (.env).

Las credenciales nunca se almacenan en el codigo fuente. Si falta la clave
maestra VIAJES_AVENTURA_KEY, la aplicacion falla de forma controlada con un
mensaje claro antes de abrir la base de datos.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import load_dotenv

from dominio.excepciones import ErrorConfiguracion

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Configuracion:
    """Parametros inmutables de ejecucion cargados desde entorno."""

    clave_maestra: str
    ruta_bd: Path
    ruta_log: Path
    max_intentos_login: int
    minutos_bloqueo: int


def _validar_clave_fernet(clave: str) -> str:
    limpia = (clave or "").strip()
    if not limpia:
        raise ErrorConfiguracion(
            "Falta la variable VIAJES_AVENTURA_KEY. "
            "Ejecute 'python main.py configurar' o definala en el archivo .env."
        )
    try:
        Fernet(limpia.encode("utf-8"))
    except (TypeError, ValueError) as exc:
        raise ErrorConfiguracion(
            "VIAJES_AVENTURA_KEY no es una clave Fernet valida (32 bytes en base64 URL-safe)."
        ) from exc
    return limpia


def _leer_entero_env(nombre: str, defecto: int, minimo: int, maximo: int) -> int:
    bruto = os.getenv(nombre, str(defecto)).strip()
    try:
        valor = int(bruto)
    except ValueError as exc:
        raise ErrorConfiguracion(f"La variable {nombre} debe ser un numero entero.") from exc
    if not (minimo <= valor <= maximo):
        raise ErrorConfiguracion(
            f"La variable {nombre} debe estar entre {minimo} y {maximo}."
        )
    return valor


def cargar_configuracion(ruta_env: Path | None = None) -> Configuracion:
    """Carga variables desde .env (sin sobrescribir el entorno del sistema) y valida."""
    archivo_env = ruta_env or (RAIZ_PROYECTO / ".env")
    if archivo_env.exists():
        load_dotenv(dotenv_path=archivo_env, override=False)

    clave = _validar_clave_fernet(os.getenv("VIAJES_AVENTURA_KEY", ""))

    ruta_bd_raw = os.getenv("VIAJES_AVENTURA_DB", "datos/viajes_aventura.db").strip()
    ruta_log_raw = os.getenv("VIAJES_AVENTURA_LOG", "logs/seguridad.log").strip()

    ruta_bd = Path(ruta_bd_raw)
    if not ruta_bd.is_absolute():
        ruta_bd = RAIZ_PROYECTO / ruta_bd

    ruta_log = Path(ruta_log_raw)
    if not ruta_log.is_absolute():
        ruta_log = RAIZ_PROYECTO / ruta_log

    return Configuracion(
        clave_maestra=clave,
        ruta_bd=ruta_bd,
        ruta_log=ruta_log,
        max_intentos_login=_leer_entero_env("VIAJES_AVENTURA_MAX_INTENTOS", 5, 3, 20),
        minutos_bloqueo=_leer_entero_env("VIAJES_AVENTURA_BLOQUEO_MIN", 15, 1, 1440),
    )


def inicializar_archivo_env(ruta_env: Path | None = None) -> tuple[Path, bool]:
    """Crea .env con una clave Fernet unica si no existe.

    Retorna (ruta, creado). Nunca sobrescribe un .env existente para evitar
    perder la clave con la que se cifro la base de datos.
    """
    destino = ruta_env or (RAIZ_PROYECTO / ".env")
    if destino.exists():
        return destino, False

    clave_nueva = Fernet.generate_key().decode("ascii")
    contenido = (
        "# Archivo de configuracion local generado automaticamente (NO subir a Git)\n"
        f"VIAJES_AVENTURA_KEY={clave_nueva}\n"
        "VIAJES_AVENTURA_DB=datos/viajes_aventura.db\n"
        "VIAJES_AVENTURA_LOG=logs/seguridad.log\n"
        "VIAJES_AVENTURA_MAX_INTENTOS=5\n"
        "VIAJES_AVENTURA_BLOQUEO_MIN=15\n"
    )
    destino.write_text(contenido, encoding="utf-8")
    try:
        os.chmod(destino, 0o600)
    except OSError:
        # En sistemas Windows sin soporte POSIX completo, chmod es de mejor esfuerzo.
        pass
    return destino, True
