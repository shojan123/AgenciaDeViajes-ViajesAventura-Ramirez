"""Repositorio CRUD de destinos turisticos sobre SQLite."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from dominio.destino import Destino
from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado
from infraestructura.conexion import GestorConexion
from repositorio.base import RepositorioBase


class DestinoRepositorio(RepositorioBase[Destino]):
    """Administra la persistencia de la entidad Destino con SQL parametrizado."""

    def __init__(self, gestor: GestorConexion) -> None:
        super().__init__(gestor)

    @staticmethod
    def _fila_a_destino(fila: sqlite3.Row) -> Destino:
        return Destino(
            destino_id=int(fila["id"]),
            nombre=fila["nombre"],
            pais=fila["pais"],
            ciudad=fila["ciudad"],
            descripcion=fila["descripcion"],
            actividades=fila["actividades"],
            costo_base=int(fila["costo_base"]),
            activo=bool(fila["activo"]),
        )

    def crear(self, destino: Destino) -> Destino:
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute(
                    """
                    INSERT INTO destinos (
                        nombre, pais, ciudad, descripcion, actividades,
                        costo_base, activo, creado_en
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        destino.nombre,
                        destino.pais,
                        destino.ciudad,
                        destino.descripcion,
                        destino.actividades,
                        destino.costo_base,
                        1 if destino.activo else 0,
                        ahora,
                    ),
                )
                nuevo_id = int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                f"Ya existe un destino llamado '{destino.nombre}' en {destino.ciudad}, {destino.pais}."
            ) from exc

        creado = self.obtener_por_id(nuevo_id)
        if creado is None:
            raise ErrorNoEncontrado("No se pudo recuperar el destino creado.")
        return creado

    def obtener_por_id(self, entidad_id: int) -> Destino | None:
        with self._gestor.sesion() as con:
            fila = con.execute(
                "SELECT * FROM destinos WHERE id = ?", (entidad_id,)
            ).fetchone()
        return self._fila_a_destino(fila) if fila else None

    def listar_todos(self, solo_activos: bool = False) -> list[Destino]:
        with self._gestor.sesion() as con:
            if solo_activos:
                filas = con.execute(
                    "SELECT * FROM destinos WHERE activo = 1 ORDER BY id ASC"
                ).fetchall()
            else:
                filas = con.execute("SELECT * FROM destinos ORDER BY id ASC").fetchall()
        return [self._fila_a_destino(f) for f in filas]

    def buscar_por_texto(self, termino: str) -> list[Destino]:
        patron = f"%{termino.strip()}%"
        with self._gestor.sesion() as con:
            filas = con.execute(
                """
                SELECT * FROM destinos
                WHERE activo = 1
                  AND (nombre LIKE ? OR pais LIKE ? OR ciudad LIKE ? OR actividades LIKE ?)
                ORDER BY nombre ASC
                """,
                (patron, patron, patron, patron),
            ).fetchall()
        return [self._fila_a_destino(f) for f in filas]

    def actualizar(self, destino: Destino) -> Destino:
        if destino.id is None:
            raise ErrorNegocio("El destino debe tener un ID valido para actualizarse.")
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute(
                    """
                    UPDATE destinos
                    SET nombre = ?, pais = ?, ciudad = ?, descripcion = ?,
                        actividades = ?, costo_base = ?, activo = ?
                    WHERE id = ?
                    """,
                    (
                        destino.nombre,
                        destino.pais,
                        destino.ciudad,
                        destino.descripcion,
                        destino.actividades,
                        destino.costo_base,
                        1 if destino.activo else 0,
                        destino.id,
                    ),
                )
                if cursor.rowcount == 0:
                    raise ErrorNoEncontrado(f"No existe el destino con ID {destino.id}.")
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "Ya existe otro destino con el mismo nombre, pais y ciudad."
            ) from exc

        actualizado = self.obtener_por_id(destino.id)
        if actualizado is None:
            raise ErrorNoEncontrado(f"No existe el destino con ID {destino.id}.")
        return actualizado

    def eliminar(self, entidad_id: int) -> None:
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute("DELETE FROM destinos WHERE id = ?", (entidad_id,))
                if cursor.rowcount == 0:
                    raise ErrorNoEncontrado(f"No existe el destino con ID {entidad_id}.")
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "No se puede eliminar el destino porque esta asociado a uno o mas paquetes turisticos."
            ) from exc
