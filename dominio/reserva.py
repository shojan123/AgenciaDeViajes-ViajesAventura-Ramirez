"""Entidad Reserva que vincula un Cliente con un PaqueteTuristico."""

from __future__ import annotations

from datetime import datetime, timezone

from dominio.excepciones import ErrorNegocio, ErrorValidacion
from dominio.validaciones import validar_entero, validar_texto


class Reserva:
    """Representa una reserva de un paquete turistico realizada por un cliente."""

    ESTADOS_VALIDOS = ("CONFIRMADA", "CANCELADA")

    def __init__(
        self,
        codigo: str,
        cliente_id: int,
        paquete_id: int,
        cantidad_personas: int,
        precio_unitario: int,
        precio_total: int,
        estado: str = "CONFIRMADA",
        creada_en: str | None = None,
        cancelada_en: str | None = None,
        reserva_id: int | None = None,
        paquete_nombre: str = "",
        cliente_usuario: str = "",
    ) -> None:
        self._id = reserva_id
        self._codigo = validar_texto(codigo, "El codigo de reserva", 4, 32)
        self._cliente_id = validar_entero(cliente_id, "El ID de cliente", minimo=1)
        self._paquete_id = validar_entero(paquete_id, "El ID de paquete", minimo=1)
        self._cantidad_personas = validar_entero(
            cantidad_personas, "La cantidad de personas", minimo=1, maximo=50
        )
        self._precio_unitario = validar_entero(
            precio_unitario, "El precio unitario", minimo=1
        )
        self._precio_total = validar_entero(
            precio_total, "El precio total", minimo=1
        )
        if estado not in self.ESTADOS_VALIDOS:
            raise ErrorValidacion(f"Estado de reserva invalido: {estado!r}.")
        self._estado = estado
        self._creada_en = creada_en or datetime.now(timezone.utc).isoformat(timespec="seconds")
        self._cancelada_en = cancelada_en
        self._paquete_nombre = paquete_nombre
        self._cliente_usuario = cliente_usuario

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def codigo(self) -> str:
        return self._codigo

    @property
    def cliente_id(self) -> int:
        return self._cliente_id

    @property
    def paquete_id(self) -> int:
        return self._paquete_id

    @property
    def cantidad_personas(self) -> int:
        return self._cantidad_personas

    @property
    def precio_unitario(self) -> int:
        return self._precio_unitario

    @property
    def precio_total(self) -> int:
        return self._precio_total

    @property
    def estado(self) -> str:
        return self._estado

    @property
    def creada_en(self) -> str:
        return self._creada_en

    @property
    def cancelada_en(self) -> str | None:
        return self._cancelada_en

    @property
    def paquete_nombre(self) -> str:
        return self._paquete_nombre

    @property
    def cliente_usuario(self) -> str:
        return self._cliente_usuario

    def esta_activa(self) -> bool:
        return self._estado == "CONFIRMADA"

    def cancelar(self) -> None:
        """Cambia el estado de la reserva a CANCELADA evitando doble cancelacion."""
        if self._estado == "CANCELADA":
            raise ErrorNegocio("La reserva ya se encuentra cancelada.")
        self._estado = "CANCELADA"
        self._cancelada_en = datetime.now(timezone.utc).isoformat(timespec="seconds")
