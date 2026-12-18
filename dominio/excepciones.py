"""Jerarquia de excepciones del dominio y seguridad de Viajes Aventura."""


class ErrorViajesAventura(Exception):
    """Excepcion base para errores controlados de la aplicacion."""


class ErrorValidacion(ErrorViajesAventura):
    """Se lanza cuando una entrada incumple reglas de formato o rango."""


class ErrorAutenticacion(ErrorViajesAventura):
    """Se lanza ante credenciales invalidas o cuenta inactiva."""


class ErrorCuentaBloqueada(ErrorAutenticacion):
    """Se lanza cuando una cuenta excede el limite de intentos fallidos."""


class ErrorAutorizacion(ErrorViajesAventura):
    """Se lanza cuando un usuario intenta operar sin permisos suficientes."""


class ErrorNegocio(ErrorViajesAventura):
    """Se lanza cuando se viola una regla de negocio (ej. sin cupos disponibles)."""


class ErrorNoEncontrado(ErrorViajesAventura):
    """Se lanza cuando el registro solicitado no existe en el sistema."""


class ErrorConfiguracion(ErrorViajesAventura):
    """Se lanza cuando faltan variables criticas o claves de seguridad validas."""
