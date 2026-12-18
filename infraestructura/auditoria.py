"""Registro sanitizado de eventos de seguridad en archivo y base de datos."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from infraestructura.conexion import GestorConexion


class RegistradorAuditoria:
    """Registra eventos criticos (accesos, bloqueos, reservas, cambios) sin exponer secretos."""

    def __init__(self, gestor_conexion: GestorConexion, ruta_log: Path) -> None:
        self._gestor = gestor_conexion
        self._ruta_log = ruta_log
        self._ruta_log.parent.mkdir(parents=True, exist_ok=True)
        self._logger = self._configurar_logger()

    def _configurar_logger(self) -> logging.Logger:
        nombre = f"viajes_aventura.seguridad.{self._ruta_log.resolve()}"
        logger = logging.getLogger(nombre)
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            handler = logging.FileHandler(self._ruta_log, encoding="utf-8")
            formato = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S",
            )
            handler.setFormatter(formato)
            logger.addHandler(handler)
        return logger

    def registrar(
        self,
        evento: str,
        actor: str,
        resultado: str,
        detalle: str,
    ) -> None:
        """Registra un evento en auditoria_seguridad y en el archivo de log."""
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        actor_seguro = (actor or "anonimo").strip()[:60]
        detalle_seguro = " ".join((detalle or "").split())[:240]

        self._logger.info(
            "evento=%s actor=%s resultado=%s detalle=%s",
            evento,
            actor_seguro,
            resultado,
            detalle_seguro,
        )
        with self._gestor.sesion() as con:
            con.execute(
                """
                INSERT INTO auditoria_seguridad (ocurrido_en, evento, actor, resultado, detalle)
                VALUES (?, ?, ?, ?, ?)
                """,
                (ahora, evento, actor_seguro, resultado, detalle_seguro),
            )

    def cerrar(self) -> None:
        """Libera handlers de archivo (util en pruebas automatizadas en Windows)."""
        for handler in list(self._logger.handlers):
            handler.close()
            self._logger.removeHandler(handler)
