"""Repositorio de consulta para el registro de auditoria de seguridad."""

from __future__ import annotations

from dataclasses import dataclass

from infraestructura.conexion import GestorConexion


@dataclass(frozen=True)
class EventoAuditoria:
    """Representa una fila del registro de auditoria."""

    id: int
    ocurrido_en: str
    evento: str
    actor: str
    resultado: str
    detalle: str


class AuditoriaRepositorio:
    """Permite a los administradores revisar los ultimos eventos de seguridad."""

    def __init__(self, gestor: GestorConexion) -> None:
        self._gestor = gestor

    def listar_recientes(self, limite: int = 30) -> list[EventoAuditoria]:
        with self._gestor.sesion() as con:
            filas = con.execute(
                """
                SELECT id, ocurrido_en, evento, actor, resultado, detalle
                FROM auditoria_seguridad
                ORDER BY id DESC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()
        return [
            EventoAuditoria(
                id=int(f["id"]),
                ocurrido_en=f["ocurrido_en"],
                evento=f["evento"],
                actor=f["actor"],
                resultado=f["resultado"],
                detalle=f["detalle"],
            )
            for f in filas
        ]
