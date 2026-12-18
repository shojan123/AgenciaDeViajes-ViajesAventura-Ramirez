"""Servicio de negocio para la gestion CRUD de destinos turisticos."""

from __future__ import annotations

from dominio.destino import Destino
from dominio.excepciones import ErrorNoEncontrado
from dominio.usuario import Usuario
from infraestructura.auditoria import RegistradorAuditoria
from repositorio.destino_repo import DestinoRepositorio
from servicios.auth_service import ServicioAutenticacion


class ServicioDestinos:
    """Orquesta creacion, consulta, modificacion y eliminacion de destinos."""

    def __init__(
        self,
        destino_repo: DestinoRepositorio,
        auth_service: ServicioAutenticacion,
        auditoria: RegistradorAuditoria,
    ) -> None:
        self._repo = destino_repo
        self._auth = auth_service
        self._auditoria = auditoria

    def crear_destino(
        self,
        actor: Usuario,
        nombre: str,
        pais: str,
        ciudad: str,
        descripcion: str,
        actividades: str,
        costo_base: int,
    ) -> Destino:
        admin = self._auth.exigir_permiso(actor, "destinos.gestionar")
        destino = Destino(
            nombre=nombre,
            pais=pais,
            ciudad=ciudad,
            descripcion=descripcion,
            actividades=actividades,
            costo_base=costo_base,
        )
        creado = self._repo.crear(destino)
        self._auditoria.registrar(
            "DESTINO_CREAR",
            admin.nombre_usuario,
            "OK",
            f"Destino creado id={creado.id} ({creado.nombre})",
        )
        return creado

    def listar_destinos(
        self, actor: Usuario, solo_activos: bool = True
    ) -> list[Destino]:
        self._auth.exigir_permiso(actor, "destinos.listar")
        return self._repo.listar_todos(solo_activos=solo_activos)

    def buscar_destinos(self, actor: Usuario, termino: str) -> list[Destino]:
        self._auth.exigir_permiso(actor, "destinos.listar")
        if not termino or not termino.strip():
            return self._repo.listar_todos(solo_activos=True)
        return self._repo.buscar_por_texto(termino)

    def obtener_destino(self, actor: Usuario, destino_id: int) -> Destino:
        self._auth.exigir_permiso(actor, "destinos.listar")
        destino = self._repo.obtener_por_id(destino_id)
        if destino is None:
            raise ErrorNoEncontrado(f"No existe un destino con ID {destino_id}.")
        return destino

    def modificar_destino(
        self,
        actor: Usuario,
        destino_id: int,
        nombre: str | None = None,
        pais: str | None = None,
        ciudad: str | None = None,
        descripcion: str | None = None,
        actividades: str | None = None,
        costo_base: int | None = None,
        activo: bool | None = None,
    ) -> Destino:
        admin = self._auth.exigir_permiso(actor, "destinos.gestionar")
        actual = self._repo.obtener_por_id(destino_id)
        if actual is None:
            raise ErrorNoEncontrado(f"No existe un destino con ID {destino_id}.")

        actualizado = Destino(
            destino_id=actual.id,
            nombre=actual.nombre if nombre is None else nombre,
            pais=actual.pais if pais is None else pais,
            ciudad=actual.ciudad if ciudad is None else ciudad,
            descripcion=actual.descripcion if descripcion is None else descripcion,
            actividades=actual.actividades if actividades is None else actividades,
            costo_base=actual.costo_base if costo_base is None else costo_base,
            activo=actual.activo if activo is None else activo,
        )
        guardado = self._repo.actualizar(actualizado)
        self._auditoria.registrar(
            "DESTINO_MODIFICAR",
            admin.nombre_usuario,
            "OK",
            f"Destino actualizado id={guardado.id} ({guardado.nombre})",
        )
        return guardado

    def eliminar_destino(self, actor: Usuario, destino_id: int) -> None:
        admin = self._auth.exigir_permiso(actor, "destinos.gestionar")
        self._repo.eliminar(destino_id)
        self._auditoria.registrar(
            "DESTINO_ELIMINAR",
            admin.nombre_usuario,
            "OK",
            f"Destino eliminado id={destino_id}",
        )
