"""Servicio de negocio para la gestion de paquetes turisticos y cotizaciones."""

from __future__ import annotations

from datetime import date

from dominio.destino import Destino
from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado, ErrorValidacion
from dominio.paquete import PaqueteTuristico
from dominio.usuario import Usuario
from dominio.validaciones import validar_entero, validar_fecha_iso
from infraestructura.auditoria import RegistradorAuditoria
from repositorio.destino_repo import DestinoRepositorio
from repositorio.paquete_repo import PaqueteRepositorio
from servicios.auth_service import ServicioAutenticacion


class ServicioPaquetes:
    """Administra paquetes combinando destinos, fechas, cupos y calculo de costos."""

    def __init__(
        self,
        paquete_repo: PaqueteRepositorio,
        destino_repo: DestinoRepositorio,
        auth_service: ServicioAutenticacion,
        auditoria: RegistradorAuditoria,
    ) -> None:
        self._paquete_repo = paquete_repo
        self._destino_repo = destino_repo
        self._auth = auth_service
        self._auditoria = auditoria

    def _resolver_destinos(self, destino_ids: list[int]) -> list[Destino]:
        if not destino_ids:
            raise ErrorValidacion("Debe seleccionar al menos un destino para el paquete.")
        destinos: list[Destino] = []
        for destino_id in destino_ids:
            destino = self._destino_repo.obtener_por_id(destino_id)
            if destino is None:
                raise ErrorNoEncontrado(f"No existe el destino con ID {destino_id}.")
            if not destino.activo:
                raise ErrorNegocio(
                    f"El destino '{destino.nombre}' (ID {destino_id}) esta inactivo."
                )
            destinos.append(destino)
        return destinos

    def crear_paquete(
        self,
        actor: Usuario,
        nombre: str,
        descripcion: str,
        fecha_inicio: date | str,
        fecha_fin: date | str,
        cupos_totales: int,
        destino_ids: list[int],
        margen_agencia: int = 0,
        politica_precio: str = "estandar",
    ) -> PaqueteTuristico:
        admin = self._auth.exigir_permiso(actor, "paquetes.gestionar")
        destinos = self._resolver_destinos(destino_ids)
        paquete = PaqueteTuristico(
            nombre=nombre,
            descripcion=descripcion,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            cupos_totales=cupos_totales,
            destinos=destinos,
            margen_agencia=margen_agencia,
            politica_precio=politica_precio,
        )
        creado = self._paquete_repo.crear(paquete)
        self._auditoria.registrar(
            "PAQUETE_CREAR",
            admin.nombre_usuario,
            "OK",
            f"Paquete creado id={creado.id} ({creado.nombre}, {len(destinos)} destino(s))",
        )
        return creado

    def listar_paquetes(
        self, actor: Usuario, solo_activos: bool = True
    ) -> list[PaqueteTuristico]:
        self._auth.exigir_permiso(actor, "paquetes.listar")
        return self._paquete_repo.listar_todos(solo_activos=solo_activos)

    def consultar_disponibilidad(
        self,
        actor: Usuario,
        personas: int = 1,
        fecha_desde: date | str | None = None,
        fecha_hasta: date | str | None = None,
    ) -> list[PaqueteTuristico]:
        self._auth.exigir_permiso(actor, "paquetes.disponibilidad")
        cant = validar_entero(personas, "La cantidad de personas", minimo=1, maximo=50)
        desde = (
            validar_fecha_iso(fecha_desde, "La fecha desde")
            if fecha_desde is not None
            else date.today()
        )
        hasta = (
            validar_fecha_iso(fecha_hasta, "La fecha hasta")
            if fecha_hasta is not None
            else None
        )
        if hasta is not None and hasta < desde:
            raise ErrorValidacion("La fecha 'hasta' no puede ser anterior a 'desde'.")
        return self._paquete_repo.listar_disponibles(
            personas=cant, fecha_desde=desde, fecha_hasta=hasta
        )

    def obtener_paquete(self, actor: Usuario, paquete_id: int) -> PaqueteTuristico:
        self._auth.exigir_permiso(actor, "paquetes.listar")
        paquete = self._paquete_repo.obtener_por_id(paquete_id)
        if paquete is None:
            raise ErrorNoEncontrado(f"No existe el paquete con ID {paquete_id}.")
        return paquete

    def cotizar_paquete(
        self, actor: Usuario, paquete_id: int, cantidad_personas: int
    ) -> dict[str, int | str]:
        """Calcula el desglose de costos en base a los destinos y la politica vigente."""
        paquete = self.obtener_paquete(actor, paquete_id)
        personas = validar_entero(
            cantidad_personas, "La cantidad de personas", minimo=1, maximo=50
        )
        return {
            "paquete": paquete.nombre,
            "cantidad_destinos": len(paquete.destinos),
            "costo_destinos": paquete.costo_destinos(),
            "margen_agencia": paquete.margen_agencia,
            "costo_por_persona": paquete.costo_por_persona(),
            "politica_precio": paquete.politica_precio.descripcion,
            "cantidad_personas": personas,
            "precio_total": paquete.calcular_precio_total(personas),
            "cupos_disponibles": paquete.cupos_disponibles,
        }

    def modificar_paquete(
        self,
        actor: Usuario,
        paquete_id: int,
        nombre: str | None = None,
        descripcion: str | None = None,
        fecha_inicio: date | str | None = None,
        fecha_fin: date | str | None = None,
        cupos_totales: int | None = None,
        destino_ids: list[int] | None = None,
        margen_agencia: int | None = None,
        politica_precio: str | None = None,
        activo: bool | None = None,
    ) -> PaqueteTuristico:
        admin = self._auth.exigir_permiso(actor, "paquetes.gestionar")
        actual = self._paquete_repo.obtener_por_id(paquete_id)
        if actual is None:
            raise ErrorNoEncontrado(f"No existe el paquete con ID {paquete_id}.")

        reservados = actual.cupos_totales - actual.cupos_disponibles
        nuevos_totales = actual.cupos_totales if cupos_totales is None else cupos_totales
        if nuevos_totales < reservados:
            raise ErrorNegocio(
                f"Los cupos totales ({nuevos_totales}) no pueden ser menores "
                f"a los ya reservados ({reservados})."
            )
        nuevos_disponibles = nuevos_totales - reservados

        destinos = (
            list(actual.destinos)
            if destino_ids is None
            else self._resolver_destinos(destino_ids)
        )

        modificado = PaqueteTuristico(
            paquete_id=actual.id,
            nombre=actual.nombre if nombre is None else nombre,
            descripcion=actual.descripcion if descripcion is None else descripcion,
            fecha_inicio=actual.fecha_inicio if fecha_inicio is None else fecha_inicio,
            fecha_fin=actual.fecha_fin if fecha_fin is None else fecha_fin,
            cupos_totales=nuevos_totales,
            cupos_disponibles=nuevos_disponibles,
            destinos=destinos,
            margen_agencia=(
                actual.margen_agencia if margen_agencia is None else margen_agencia
            ),
            politica_precio=(
                actual.politica_precio
                if politica_precio is None
                else politica_precio
            ),
            activo=actual.activo if activo is None else activo,
        )
        guardado = self._paquete_repo.actualizar(modificado)
        self._auditoria.registrar(
            "PAQUETE_MODIFICAR",
            admin.nombre_usuario,
            "OK",
            f"Paquete actualizado id={guardado.id} ({guardado.nombre})",
        )
        return guardado

    def eliminar_paquete(self, actor: Usuario, paquete_id: int) -> None:
        admin = self._auth.exigir_permiso(actor, "paquetes.gestionar")
        self._paquete_repo.eliminar(paquete_id)
        self._auditoria.registrar(
            "PAQUETE_ELIMINAR",
            admin.nombre_usuario,
            "OK",
            f"Paquete eliminado id={paquete_id}",
        )
