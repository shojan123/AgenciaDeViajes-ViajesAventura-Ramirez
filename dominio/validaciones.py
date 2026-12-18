"""Validaciones reutilizables de entradas para el dominio Viajes Aventura.

Centralizar las reglas evita duplicacion y garantiza que tanto el dominio
como los servicios rechacen datos malformados antes de tocar la base de datos.
"""

from __future__ import annotations

import re
from datetime import date

from dominio.excepciones import ErrorValidacion

_PATRON_USUARIO = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")
_PATRON_CORREO = re.compile(r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$")
_PATRON_TELEFONO = re.compile(r"^\+?[0-9]{8,15}$")


def validar_texto(valor: str, campo: str, minimo: int = 2, maximo: int = 120) -> str:
    """Valida que el texto no este vacio y respete el largo permitido."""
    if not isinstance(valor, str):
        raise ErrorValidacion(f"{campo} debe ser un texto valido.")
    limpio = " ".join(valor.strip().split())
    if len(limpio) < minimo or len(limpio) > maximo:
        raise ErrorValidacion(
            f"{campo} debe tener entre {minimo} y {maximo} caracteres."
        )
    return limpio


def validar_nombre_usuario(usuario: str) -> str:
    """Valida un identificador de inicio de sesion seguro y legible."""
    if not isinstance(usuario, str):
        raise ErrorValidacion("El nombre de usuario debe ser texto.")
    limpio = usuario.strip().lower()
    if not _PATRON_USUARIO.fullmatch(limpio):
        raise ErrorValidacion(
            "El nombre de usuario debe tener entre 3 y 32 caracteres "
            "(letras, numeros, punto, guion o guion bajo)."
        )
    return limpio


def validar_correo(correo: str) -> str:
    """Normaliza y valida el formato de un correo electronico."""
    if not isinstance(correo, str):
        raise ErrorValidacion("El correo electronico debe ser texto.")
    limpio = correo.strip().lower()
    if len(limpio) > 254 or not _PATRON_CORREO.fullmatch(limpio):
        raise ErrorValidacion("El formato del correo electronico no es valido.")
    return limpio


def validar_rut(rut: str) -> str:
    """Valida y normaliza un RUT chileno aplicando el algoritmo modulo 11.

    Retorna el RUT normalizado con guion (ejemplo: '12345678-5').
    """
    if not isinstance(rut, str):
        raise ErrorValidacion("El RUT debe ser texto.")
    limpio = rut.strip().upper().replace(".", "").replace(" ", "")
    if "-" in limpio:
        partes = limpio.split("-")
        if len(partes) != 2:
            raise ErrorValidacion("El formato del RUT no es valido (ej. 12345678-5).")
        cuerpo, dv = partes
    else:
        if len(limpio) < 2:
            raise ErrorValidacion("El RUT es demasiado corto.")
        cuerpo, dv = limpio[:-1], limpio[-1]

    if not cuerpo.isdigit() or not (7 <= len(cuerpo) <= 8):
        raise ErrorValidacion("El cuerpo del RUT debe tener entre 7 y 8 digitos.")
    if dv not in "0123456789K":
        raise ErrorValidacion("El digito verificador del RUT debe ser 0-9 o K.")

    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1

    resto = 11 - (suma % 11)
    dv_esperado = "0" if resto == 11 else ("K" if resto == 10 else str(resto))
    if dv != dv_esperado:
        raise ErrorValidacion("El digito verificador del RUT no corresponde.")

    return f"{int(cuerpo)}-{dv}"


def validar_telefono(telefono: str) -> str:
    """Valida un numero telefonico permitiendo prefijo internacional '+'."""
    if not isinstance(telefono, str):
        raise ErrorValidacion("El telefono debe ser texto.")
    compacto = re.sub(r"[\s()-]+", "", telefono.strip())
    if not _PATRON_TELEFONO.fullmatch(compacto):
        raise ErrorValidacion(
            "El telefono debe contener entre 8 y 15 digitos (puede incluir prefijo +)."
        )
    return compacto


def validar_contrasena_fuerte(contrasena: str) -> str:
    """Aplica politica robusta de contrasenas (12-128 caracteres, 4 clases)."""
    if not isinstance(contrasena, str):
        raise ErrorValidacion("La contrasena debe ser texto.")
    if not (12 <= len(contrasena) <= 128):
        raise ErrorValidacion("La contrasena debe tener entre 12 y 128 caracteres.")
    if any(ch.isspace() for ch in contrasena):
        raise ErrorValidacion("La contrasena no debe contener espacios.")

    tiene_mayus = any(c.isupper() for c in contrasena)
    tiene_minus = any(c.islower() for c in contrasena)
    tiene_digito = any(c.isdigit() for c in contrasena)
    tiene_simbolo = any(not c.isalnum() for c in contrasena)
    if not (tiene_mayus and tiene_minus and tiene_digito and tiene_simbolo):
        raise ErrorValidacion(
            "La contrasena debe incluir mayuscula, minuscula, numero y simbolo."
        )
    return contrasena


def validar_entero(valor: int, campo: str, minimo: int = 1, maximo: int = 100_000_000) -> int:
    """Valida que un valor sea entero (excluyendo bool) dentro del rango."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErrorValidacion(f"{campo} debe ser un numero entero.")
    if valor < minimo or valor > maximo:
        raise ErrorValidacion(f"{campo} debe estar entre {minimo} y {maximo}.")
    return valor


def validar_fecha_iso(texto_fecha: str, campo: str) -> date:
    """Convierte y valida una fecha en formato ISO YYYY-MM-DD."""
    if isinstance(texto_fecha, date):
        return texto_fecha
    if not isinstance(texto_fecha, str):
        raise ErrorValidacion(f"{campo} debe tener formato AAAA-MM-DD.")
    try:
        return date.fromisoformat(texto_fecha.strip())
    except ValueError as exc:
        raise ErrorValidacion(
            f"{campo} no es una fecha valida (use formato AAAA-MM-DD)."
        ) from exc


def validar_rango_fechas(inicio: date | str, fin: date | str) -> tuple[date, date]:
    """Valida un par de fechas asegurando que fecha_fin >= fecha_inicio."""
    fecha_ini = validar_fecha_iso(inicio, "La fecha de inicio")
    fecha_fin = validar_fecha_iso(fin, "La fecha de termino")
    if fecha_fin < fecha_ini:
        raise ErrorValidacion(
            "La fecha de termino no puede ser anterior a la fecha de inicio."
        )
    return fecha_ini, fecha_fin
