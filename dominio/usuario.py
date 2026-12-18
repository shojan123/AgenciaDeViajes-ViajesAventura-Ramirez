"""Jerarquia de usuarios de Viajes Aventura.

Demuestra abstraccion (Usuario ABC), encapsulamiento (@property con validacion),
herencia (Cliente y Administrador) y polimorfismo (obtener_permisos, mostrar_resumen).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from dominio.excepciones import ErrorValidacion
from dominio.validaciones import (
    validar_correo,
    validar_nombre_usuario,
    validar_rut,
    validar_telefono,
    validar_texto,
)


class Usuario(ABC):
    """Clase base abstracta para cualquier usuario autenticable del sistema."""

    def __init__(
        self,
        nombre_usuario: str,
        nombre_completo: str,
        correo: str,
        rut: str,
        telefono: str,
        usuario_id: int | None = None,
        activo: bool = True,
    ) -> None:
        self._id = usuario_id
        self.nombre_usuario = nombre_usuario
        self.nombre_completo = nombre_completo
        self.correo = correo
        self.rut = rut
        self.telefono = telefono
        self._activo = bool(activo)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def nombre_usuario(self) -> str:
        return self._nombre_usuario

    @nombre_usuario.setter
    def nombre_usuario(self, valor: str) -> None:
        self._nombre_usuario = validar_nombre_usuario(valor)

    @property
    def nombre_completo(self) -> str:
        return self._nombre_completo

    @nombre_completo.setter
    def nombre_completo(self, valor: str) -> None:
        self._nombre_completo = validar_texto(valor, "El nombre completo", 3, 100)

    @property
    def correo(self) -> str:
        return self._correo

    @correo.setter
    def correo(self, valor: str) -> None:
        self._correo = validar_correo(valor)

    @property
    def rut(self) -> str:
        return self._rut

    @rut.setter
    def rut(self, valor: str) -> None:
        self._rut = validar_rut(valor)

    @property
    def telefono(self) -> str:
        return self._telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        self._telefono = validar_telefono(valor)

    @property
    def activo(self) -> bool:
        return self._activo

    def desactivar(self) -> None:
        self._activo = False

    def activar(self) -> None:
        self._activo = True

    def puede_ejecutar(self, permiso: str) -> bool:
        """Evalua autorizacion delegando polimorficamente a obtener_permisos()."""
        return self._activo and permiso in self.obtener_permisos()

    @property
    @abstractmethod
    def rol(self) -> str:
        """Identificador persistente del rol ('cliente' o 'administrador')."""

    @property
    @abstractmethod
    def atributo_rol(self) -> str:
        """Atributo especializado de la subclase para persistencia relacional."""

    @abstractmethod
    def obtener_permisos(self) -> frozenset[str]:
        """Retorna el conjunto de permisos autorizados para el rol."""

    @abstractmethod
    def mostrar_resumen(self) -> str:
        """Retorna un resumen legible para la interfaz de consola."""


class Cliente(Usuario):
    """Usuario cliente que consulta paquetes y administra sus propias reservas."""

    CATEGORIAS_VALIDAS = ("Estandar", "Frecuente")

    def __init__(
        self,
        nombre_usuario: str,
        nombre_completo: str,
        correo: str,
        rut: str,
        telefono: str,
        categoria_viajero: str = "Estandar",
        usuario_id: int | None = None,
        activo: bool = True,
    ) -> None:
        super().__init__(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            usuario_id=usuario_id,
            activo=activo,
        )
        self.categoria_viajero = categoria_viajero

    @property
    def categoria_viajero(self) -> str:
        return self._categoria_viajero

    @categoria_viajero.setter
    def categoria_viajero(self, valor: str) -> None:
        limpio = (valor or "Estandar").strip().capitalize()
        if limpio not in self.CATEGORIAS_VALIDAS:
            raise ErrorValidacion(
                f"La categoria de viajero debe ser una de: {', '.join(self.CATEGORIAS_VALIDAS)}."
            )
        self._categoria_viajero = limpio

    @property
    def rol(self) -> str:
        return "cliente"

    @property
    def atributo_rol(self) -> str:
        return self._categoria_viajero

    def obtener_permisos(self) -> frozenset[str]:
        return frozenset(
            {
                "destinos.listar",
                "paquetes.listar",
                "paquetes.disponibilidad",
                "reservas.crear",
                "reservas.historial_propio",
                "reservas.cancelar_propia",
            }
        )

    def mostrar_resumen(self) -> str:
        return (
            f"Cliente [{self.nombre_usuario}] - {self.nombre_completo} "
            f"(Categoria: {self.categoria_viajero})"
        )


class Administrador(Usuario):
    """Usuario administrador encargado de destinos, paquetes, usuarios y auditoria."""

    def __init__(
        self,
        nombre_usuario: str,
        nombre_completo: str,
        correo: str,
        rut: str,
        telefono: str,
        area_gestion: str = "Operaciones",
        usuario_id: int | None = None,
        activo: bool = True,
    ) -> None:
        super().__init__(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            usuario_id=usuario_id,
            activo=activo,
        )
        self.area_gestion = area_gestion

    @property
    def area_gestion(self) -> str:
        return self._area_gestion

    @area_gestion.setter
    def area_gestion(self, valor: str) -> None:
        self._area_gestion = validar_texto(
            valor or "Operaciones", "El area de gestion", 3, 60
        )

    @property
    def rol(self) -> str:
        return "administrador"

    @property
    def atributo_rol(self) -> str:
        return self._area_gestion

    def obtener_permisos(self) -> frozenset[str]:
        return frozenset(
            {
                "destinos.listar",
                "destinos.gestionar",
                "paquetes.listar",
                "paquetes.disponibilidad",
                "paquetes.gestionar",
                "reservas.ver_todas",
                "reservas.cancelar_cualquiera",
                "usuarios.gestionar",
                "auditoria.ver",
            }
        )

    def mostrar_resumen(self) -> str:
        return (
            f"Administrador [{self.nombre_usuario}] - {self.nombre_completo} "
            f"(Area: {self.area_gestion})"
        )


def crear_entidad_usuario(
    rol: str,
    nombre_usuario: str,
    nombre_completo: str,
    correo: str,
    rut: str,
    telefono: str,
    atributo_rol: str = "",
    usuario_id: int | None = None,
    activo: bool = True,
) -> Usuario:
    """Fabrica polimorfica que instancia la subclase concreta segun el rol."""
    if rol == "administrador":
        return Administrador(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            area_gestion=atributo_rol or "Operaciones",
            usuario_id=usuario_id,
            activo=activo,
        )
    if rol == "cliente":
        return Cliente(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            categoria_viajero=atributo_rol or "Estandar",
            usuario_id=usuario_id,
            activo=activo,
        )
    raise ErrorValidacion(f"Rol de usuario no reconocido: {rol!r}.")
