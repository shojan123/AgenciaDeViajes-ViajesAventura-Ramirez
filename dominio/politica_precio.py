"""Politicas de calculo de precios mediante polimorfismo (patron Strategy).

Permite variar el calculo del precio total de un paquete turistico sin
modificar la clase PaqueteTuristico (principio Abierto/Cerrado).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from dominio.excepciones import ErrorValidacion
from dominio.validaciones import validar_entero


class PoliticaPrecio(ABC):
    """Contrato abstracto para calcular el precio total de una reserva."""

    @property
    @abstractmethod
    def codigo(self) -> str:
        """Codigo persistido en la base de datos."""

    @property
    @abstractmethod
    def descripcion(self) -> str:
        """Explicacion legible de la regla comercial."""

    @abstractmethod
    def calcular_total(self, costo_por_persona: int, cantidad_personas: int) -> int:
        """Calcula el precio final en CLP para la cantidad de personas dada."""


class PrecioEstandar(PoliticaPrecio):
    """Tarifa base sin recargo ni descuento."""

    @property
    def codigo(self) -> str:
        return "estandar"

    @property
    def descripcion(self) -> str:
        return "Tarifa estandar (sin recargos ni descuentos)"

    def calcular_total(self, costo_por_persona: int, cantidad_personas: int) -> int:
        costo = validar_entero(costo_por_persona, "El costo por persona", minimo=1)
        personas = validar_entero(cantidad_personas, "La cantidad de personas", minimo=1, maximo=50)
        return costo * personas


class PrecioTemporadaAlta(PoliticaPrecio):
    """Aplica un recargo del 15% por alta demanda estacional."""

    RECARGO_PORCENTAJE = 15

    @property
    def codigo(self) -> str:
        return "temporada_alta"

    @property
    def descripcion(self) -> str:
        return f"Temporada alta (+{self.RECARGO_PORCENTAJE}% sobre tarifa base)"

    def calcular_total(self, costo_por_persona: int, cantidad_personas: int) -> int:
        costo = validar_entero(costo_por_persona, "El costo por persona", minimo=1)
        personas = validar_entero(cantidad_personas, "La cantidad de personas", minimo=1, maximo=50)
        subtotal = costo * personas
        return round(subtotal * (100 + self.RECARGO_PORCENTAJE) / 100)


class PrecioGrupo(PoliticaPrecio):
    """Otorga 10% de descuento automatico para grupos de 4 o mas viajeros."""

    MINIMO_GRUPO = 4
    DESCUENTO_PORCENTAJE = 10

    @property
    def codigo(self) -> str:
        return "grupo"

    @property
    def descripcion(self) -> str:
        return (
            f"Descuento grupal (-{self.DESCUENTO_PORCENTAJE}% desde "
            f"{self.MINIMO_GRUPO} personas)"
        )

    def calcular_total(self, costo_por_persona: int, cantidad_personas: int) -> int:
        costo = validar_entero(costo_por_persona, "El costo por persona", minimo=1)
        personas = validar_entero(cantidad_personas, "La cantidad de personas", minimo=1, maximo=50)
        subtotal = costo * personas
        if personas >= self.MINIMO_GRUPO:
            return round(subtotal * (100 - self.DESCUENTO_PORCENTAJE) / 100)
        return subtotal


_POLITICAS: dict[str, type[PoliticaPrecio]] = {
    "estandar": PrecioEstandar,
    "temporada_alta": PrecioTemporadaAlta,
    "grupo": PrecioGrupo,
}


def obtener_politica_precio(codigo: str) -> PoliticaPrecio:
    """Devuelve la instancia de PoliticaPrecio asociada a su codigo."""
    clave = (codigo or "estandar").strip().lower()
    clase = _POLITICAS.get(clave)
    if clase is None:
        validas = ", ".join(sorted(_POLITICAS))
        raise ErrorValidacion(f"Politica de precio invalida '{codigo}'. Use: {validas}.")
    return clase()
