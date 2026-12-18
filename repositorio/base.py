"""Contrato abstracto para los repositorios de persistencia."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from infraestructura.conexion import GestorConexion

T = TypeVar("T")


class RepositorioBase(ABC, Generic[T]):
    """Define la interfaz polimorfica basica de acceso a datos."""

    def __init__(self, gestor: GestorConexion) -> None:
        self._gestor = gestor

    @abstractmethod
    def obtener_por_id(self, entidad_id: int) -> T | None:
        """Busca una entidad por su llave primaria."""

    @abstractmethod
    def listar_todos(self) -> list[T]:
        """Retorna todas las entidades registradas."""

    @abstractmethod
    def eliminar(self, entidad_id: int) -> None:
        """Elimina una entidad por su llave primaria."""
