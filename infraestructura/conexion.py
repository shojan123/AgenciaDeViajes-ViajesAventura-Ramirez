"""Gestion de conexiones y transacciones atomicas en SQLite 3."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from infraestructura.configuracion import RAIZ_PROYECTO

RUTA_ESQUEMA = RAIZ_PROYECTO / "db" / "schema.sql"


class GestorConexion:
    """Administra conexiones seguras con llaves foraneas y modo WAL habilitados."""

    def __init__(self, ruta_bd: Path) -> None:
        self._ruta_bd = ruta_bd

    @property
    def ruta_bd(self) -> Path:
        return self._ruta_bd

    def inicializar_esquema(self) -> None:
        """Crea el directorio de datos y aplica db/schema.sql de forma idempotente."""
        self._ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        sql_esquema = RUTA_ESQUEMA.read_text(encoding="utf-8")
        with self.sesion() as con:
            con.executescript(sql_esquema)

    @contextmanager
    def sesion(self) -> Iterator[sqlite3.Connection]:
        """Entrega una conexion transaccional: commit si todo sale bien, rollback si falla."""
        self._ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self._ruta_bd, timeout=10.0)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON;")
        con.execute("PRAGMA journal_mode = WAL;")
        con.execute("PRAGMA busy_timeout = 5000;")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
