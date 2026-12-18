"""Servicio de negocio para la gestion de reservas de paquetes turisticos."""

from __future__ import annotations

from datetime import date

from dominio.excepciones import ErrorAutorizacion, ErrorNegocio, ErrorNoEncontrado
from dominio.reserva import Reserva
from dominio.usuario import Usuario
from dominio.validaciones import validar_entero
from infraestructura.auditoria import RegistradorAuditoria
from repositorio.paquete_repo import PaqueteRepositorio
from repositorio.reserva_repo import ReservaRepositorio
from servicios.auth_service import ServicioAutenticacion


class ServicioReservas:
    """Gestiona creacion atomica de reservas, consulta de historial y cancelaciones."""

    def __init__(
        self,
        reserva_repo: ReservaRepositorio,
        paquete_repo: PaqueteRepositorio,
        auth_service: ServicioAutenticacion,
        auditoria: RegistradorAuditoria,
    ) -> None:
        self._reserva_repo = reserva_repo
        self._paquete_repo = paquete_repo
        self._auth = auth_service
        self._auditoria = auditoria

    def crear_reserva(
        self, actor: Usuario, paquete_id: int, cantidad_personas: int
    ) -> Reserva:
        cliente = self._auth.exigir_permiso(actor, "reservas.crear")
        assert cliente.id is not None

        personas = validar_entero(
            cantidad_personas, "La cantidad de personas", minimo=1, maximo=50
        )
        paquete = self._paquete_repo.obtener_por_id(paquete_id)
        if paquete is None:
            raise ErrorNoEncontrado(f"No existe el paquete turistico con ID {paquete_id}.")
        if not paquete.activo:
            raise ErrorNegocio("El paquete turistico no se encuentra disponible.")
        if paquete.fecha_inicio < date.today():
            raise ErrorNegocio(
                "No se pueden reservar paquetes cuya fecha de inicio ya paso."
            )
        if paquete.cupos_disponibles < personas:
            raise ErrorNegocio(
                f"Cupos insuficientes: solo quedan {paquete.cupos_disponibles} cupo(s) disponibles."
            )

        precio_unitario = paquete.costo_por_persona()
        precio_total = paquete.calcular_precio_total(personas)

        reserva = self._reserva_repo.crear_atomica(
            cliente_id=cliente.id,
            paquete_id=paquete_id,
            cantidad_personas=personas,
            precio_unitario=precio_unitario,
            precio_total=precio_total,
        )
        self._auditoria.registrar(
            "RESERVA_CREAR",
            cliente.nombre_usuario,
            "OK",
            f"Reserva {reserva.codigo} creada para paquete id={paquete_id} ({personas} pers.)",
        )
        return reserva

    def consultar_historial_propio(self, actor: Usuario) -> list[Reserva]:
        cliente = self._auth.exigir_permiso(actor, "reservas.historial_propio")
        assert cliente.id is not None
        return self._reserva_repo.listar_por_cliente(cliente.id)

    def listar_todas_las_reservas(self, actor: Usuario) -> list[Reserva]:
        self._auth.exigir_permiso(actor, "reservas.ver_todas")
        return self._reserva_repo.listar_todos()

    def cancelar_reserva(self, actor: Usuario, reserva_id: int) -> Reserva:
        """Cancela una reserva propia (cliente) o cualquiera (administrador)."""
        reserva = self._reserva_repo.obtener_por_id(reserva_id)
        if reserva is None:
            raise ErrorNoEncontrado(f"No existe la reserva con ID {reserva_id}.")

        if actor.puede_ejecutar("reservas.cancelar_cualquiera"):
            responsable = self._auth.exigir_permiso(actor, "reservas.cancelar_cualquiera")
        else:
            responsable = self._auth.exigir_permiso(actor, "reservas.cancelar_propia")
            if reserva.cliente_id != responsable.id:
                self._auditoria.registrar(
                    "RESERVA_CANCELAR",
                    responsable.nombre_usuario,
                    "RECHAZADO",
                    f"Intento de cancelar reserva ajena id={reserva_id}",
                )
                raise ErrorAutorizacion(
                    "Solo puede cancelar sus propias reservas."
                )

        cancelada = self._reserva_repo.cancelar_atomica(reserva_id)
        self._auditoria.registrar(
            "RESERVA_CANCELAR",
            responsable.nombre_usuario,
            "OK",
            f"Reserva {cancelada.codigo} cancelada y cupos liberados",
        )
        return cancelada
