"""Entidad PaqueteTuristico que agrega multiples destinos y calcula costos."""

from __future__ import annotations

from datetime import date

from dominio.destino import Destino
from dominio.excepciones import ErrorValidacion
from dominio.politica_precio import PoliticaPrecio, obtener_politica_precio
from dominio.validaciones import validar_entero, validar_rango_fechas, validar_texto


class PaqueteTuristico:
    """Agrupa uno o mas destinos con fechas, cupos y politica de precios."""

    def __init__(
        self,
        nombre: str,
        descripcion: str,
        fecha_inicio: date | str,
        fecha_fin: date | str,
        cupos_totales: int,
        destinos: list[Destino],
        margen_agencia: int = 0,
        politica_precio: PoliticaPrecio | str = "estandar",
        cupos_disponibles: int | None = None,
        paquete_id: int | None = None,
        activo: bool = True,
    ) -> None:
        self._id = paquete_id
        self.nombre = nombre
        self.descripcion = descripcion
        self._fecha_inicio, self._fecha_fin = validar_rango_fechas(fecha_inicio, fecha_fin)
        self._cupos_totales = validar_entero(
            cupos_totales, "Los cupos totales", minimo=1, maximo=500
        )
        disponibles = cupos_totales if cupos_disponibles is None else cupos_disponibles
        self._cupos_disponibles = validar_entero(
            disponibles,
            "Los cupos disponibles",
            minimo=0,
            maximo=self._cupos_totales,
        )
        self.margen_agencia = margen_agencia
        self.politica_precio = (
            politica_precio
            if isinstance(politica_precio, PoliticaPrecio)
            else obtener_politica_precio(politica_precio)
        )
        self._destinos: list[Destino] = []
        self._asignar_destinos(destinos)
        self._activo = bool(activo)

    def _asignar_destinos(self, destinos: list[Destino]) -> None:
        if not destinos:
            raise ErrorValidacion("Un paquete turistico debe incluir al menos un destino.")
        vistos: set[tuple[int | None, str]] = set()
        lista_limpia: list[Destino] = []
        for destino in destinos:
            if not isinstance(destino, Destino):
                raise ErrorValidacion("Todos los elementos de destinos deben ser instancias de Destino.")
            clave = (destino.id, destino.nombre.lower())
            if clave in vistos:
                raise ErrorValidacion(f"El destino '{destino.nombre}' esta duplicado en el paquete.")
            vistos.add(clave)
            lista_limpia.append(destino)
        self._destinos = lista_limpia

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = validar_texto(valor, "El nombre del paquete", 3, 100)

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = validar_texto(valor, "La descripcion del paquete", 5, 350)

    @property
    def fecha_inicio(self) -> date:
        return self._fecha_inicio

    @property
    def fecha_fin(self) -> date:
        return self._fecha_fin

    @property
    def cupos_totales(self) -> int:
        return self._cupos_totales

    @property
    def cupos_disponibles(self) -> int:
        return self._cupos_disponibles

    @property
    def margen_agencia(self) -> int:
        return self._margen_agencia

    @margen_agencia.setter
    def margen_agencia(self, valor: int) -> None:
        self._margen_agencia = validar_entero(
            valor, "El margen de agencia (CLP)", minimo=0, maximo=20_000_000
        )

    @property
    def politica_precio(self) -> PoliticaPrecio:
        return self._politica_precio

    @politica_precio.setter
    def politica_precio(self, valor: PoliticaPrecio) -> None:
        if not isinstance(valor, PoliticaPrecio):
            raise ErrorValidacion("La politica de precio debe heredar de PoliticaPrecio.")
        self._politica_precio = valor

    @property
    def destinos(self) -> tuple[Destino, ...]:
        """Devuelve una tupla inmutable para proteger la encapsulacion interna."""
        return tuple(self._destinos)

    @property
    def activo(self) -> bool:
        return self._activo

    def duracion_dias(self) -> int:
        """Calcula la duracion inclusiva en dias del paquete."""
        return (self._fecha_fin - self._fecha_inicio).days + 1

    def costo_destinos(self) -> int:
        """Suma el costo base de todos los destinos que componen el paquete."""
        return sum(destino.costo_base for destino in self._destinos)

    def costo_por_persona(self) -> int:
        """Calcula el costo base unitario: suma de destinos + margen de agencia."""
        return self.costo_destinos() + self._margen_agencia

    def calcular_precio_total(self, cantidad_personas: int = 1) -> int:
        """Delega polimorficamente el calculo final a la politica de precio activa."""
        return self._politica_precio.calcular_total(
            self.costo_por_persona(), cantidad_personas
        )

    def tiene_disponibilidad(self, cantidad_personas: int = 1, fecha_referencia: date | None = None) -> bool:
        """Verifica estado activo, cupos suficientes y fecha vigente."""
        personas = validar_entero(cantidad_personas, "La cantidad de personas", minimo=1, maximo=50)
        hoy = fecha_referencia or date.today()
        return self._activo and self._cupos_disponibles >= personas and self._fecha_inicio >= hoy
