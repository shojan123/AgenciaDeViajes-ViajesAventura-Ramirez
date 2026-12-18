"""Entidad Destino del dominio Viajes Aventura."""

from __future__ import annotations

from dominio.validaciones import validar_entero, validar_texto


class Destino:
    """Representa un destino turistico ofrecido por la agencia."""

    def __init__(
        self,
        nombre: str,
        pais: str,
        ciudad: str,
        descripcion: str,
        actividades: str,
        costo_base: int,
        destino_id: int | None = None,
        activo: bool = True,
    ) -> None:
        self._id = destino_id
        self.nombre = nombre
        self.pais = pais
        self.ciudad = ciudad
        self.descripcion = descripcion
        self.actividades = actividades
        self.costo_base = costo_base
        self._activo = bool(activo)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "El nombre del destino", 2, 80)

    @property
    def pais(self) -> str:
        return self._pais

    @pais.setter
    def pais(self, valor: str) -> None:
        self._pais = validar_texto(valor, "El pais", 2, 60)

    @property
    def ciudad(self) -> str:
        return self._ciudad

    @ciudad.setter
    def ciudad(self, valor: str) -> None:
        self._ciudad = validar_texto(valor, "La ciudad", 2, 60)

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = validar_texto(valor, "La descripcion", 5, 300)

    @property
    def actividades(self) -> str:
        return self._actividades

    @actividades.setter
    def actividades(self, valor: str) -> None:
        self._actividades = validar_texto(valor, "Las actividades", 3, 250)

    @property
    def costo_base(self) -> int:
        return self._costo_base

    @costo_base.setter
    def costo_base(self, valor: int) -> None:
        self._costo_base = validar_entero(
            valor, "El costo base (CLP)", minimo=1_000, maximo=50_000_000
        )

    @property
    def activo(self) -> bool:
        return self._activo

    def __repr__(self) -> str:
        return (
            f"Destino(id={self._id}, nombre={self._nombre!r}, "
            f"ciudad={self._ciudad!r}, costo_base={self._costo_base})"
        )
