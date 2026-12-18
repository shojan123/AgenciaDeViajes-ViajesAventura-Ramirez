"""Repositorio CRUD de paquetes turisticos y su relacion N:M con destinos."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

from dominio.destino import Destino
from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado
from dominio.paquete import PaqueteTuristico
from infraestructura.conexion import GestorConexion
from repositorio.base import RepositorioBase
from repositorio.destino_repo import DestinoRepositorio


class PaqueteRepositorio(RepositorioBase[PaqueteTuristico]):
    """Persiste paquetes turisticos junto con sus destinos asociados."""

    def __init__(self, gestor: GestorConexion) -> None:
        super().__init__(gestor)

    def _cargar_destinos(self, con: sqlite3.Connection, paquete_id: int) -> list[Destino]:
        filas = con.execute(
            """
            SELECT d.*
            FROM destinos d
            INNER JOIN paquete_destinos pd ON pd.destino_id = d.id
            WHERE pd.paquete_id = ?
            ORDER BY pd.orden ASC, d.id ASC
            """,
            (paquete_id,),
        ).fetchall()
        return [DestinoRepositorio._fila_a_destino(f) for f in filas]

    def _fila_a_paquete(
        self, con: sqlite3.Connection, fila: sqlite3.Row
    ) -> PaqueteTuristico:
        destinos = self._cargar_destinos(con, int(fila["id"]))
        return PaqueteTuristico(
            paquete_id=int(fila["id"]),
            nombre=fila["nombre"],
            descripcion=fila["descripcion"],
            fecha_inicio=fila["fecha_inicio"],
            fecha_fin=fila["fecha_fin"],
            cupos_totales=int(fila["cupos_totales"]),
            cupos_disponibles=int(fila["cupos_disponibles"]),
            margen_agencia=int(fila["margen_agencia"]),
            politica_precio=fila["politica_precio"],
            destinos=destinos,
            activo=bool(fila["activo"]),
        )

    def crear(self, paquete: PaqueteTuristico) -> PaqueteTuristico:
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute(
                    """
                    INSERT INTO paquetes (
                        nombre, descripcion, fecha_inicio, fecha_fin,
                        cupos_totales, cupos_disponibles, margen_agencia,
                        politica_precio, activo, creado_en
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        paquete.nombre,
                        paquete.descripcion,
                        paquete.fecha_inicio.isoformat(),
                        paquete.fecha_fin.isoformat(),
                        paquete.cupos_totales,
                        paquete.cupos_disponibles,
                        paquete.margen_agencia,
                        paquete.politica_precio.codigo,
                        1 if paquete.activo else 0,
                        ahora,
                    ),
                )
                paquete_id = int(cursor.lastrowid)

                for orden, destino in enumerate(paquete.destinos, start=1):
                    if destino.id is None:
                        raise ErrorNegocio("Todos los destinos del paquete deben existir en la BD.")
                    con.execute(
                        """
                        INSERT INTO paquete_destinos (paquete_id, destino_id, orden)
                        VALUES (?, ?, ?)
                        """,
                        (paquete_id, destino.id, orden),
                    )
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                f"No se pudo crear el paquete '{paquete.nombre}' (nombre duplicado o destino inexistente)."
            ) from exc

        creado = self.obtener_por_id(paquete_id)
        if creado is None:
            raise ErrorNoEncontrado("No se pudo recuperar el paquete recien creado.")
        return creado

    def obtener_por_id(self, entidad_id: int) -> PaqueteTuristico | None:
        with self._gestor.sesion() as con:
            fila = con.execute(
                "SELECT * FROM paquetes WHERE id = ?", (entidad_id,)
            ).fetchone()
            if not fila:
                return None
            return self._fila_a_paquete(con, fila)

    def listar_todos(self, solo_activos: bool = False) -> list[PaqueteTuristico]:
        with self._gestor.sesion() as con:
            if solo_activos:
                filas = con.execute(
                    "SELECT * FROM paquetes WHERE activo = 1 ORDER BY fecha_inicio ASC, id ASC"
                ).fetchall()
            else:
                filas = con.execute(
                    "SELECT * FROM paquetes ORDER BY fecha_inicio ASC, id ASC"
                ).fetchall()
            return [self._fila_a_paquete(con, f) for f in filas]

    def listar_disponibles(
        self,
        personas: int = 1,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
    ) -> list[PaqueteTuristico]:
        """Consulta paquetes activos con cupos suficientes y filtro opcional de fechas."""
        hoy_iso = (fecha_desde or date.today()).isoformat()
        with self._gestor.sesion() as con:
            if fecha_hasta is not None:
                filas = con.execute(
                    """
                    SELECT * FROM paquetes
                    WHERE activo = 1
                      AND cupos_disponibles >= ?
                      AND fecha_inicio >= ?
                      AND fecha_fin <= ?
                    ORDER BY fecha_inicio ASC
                    """,
                    (personas, hoy_iso, fecha_hasta.isoformat()),
                ).fetchall()
            else:
                filas = con.execute(
                    """
                    SELECT * FROM paquetes
                    WHERE activo = 1
                      AND cupos_disponibles >= ?
                      AND fecha_inicio >= ?
                    ORDER BY fecha_inicio ASC
                    """,
                    (personas, hoy_iso),
                ).fetchall()
            return [self._fila_a_paquete(con, f) for f in filas]

    def actualizar(self, paquete: PaqueteTuristico) -> PaqueteTuristico:
        if paquete.id is None:
            raise ErrorNegocio("El paquete debe tener un ID valido para actualizarse.")
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute(
                    """
                    UPDATE paquetes
                    SET nombre = ?, descripcion = ?, fecha_inicio = ?, fecha_fin = ?,
                        cupos_totales = ?, cupos_disponibles = ?, margen_agencia = ?,
                        politica_precio = ?, activo = ?
                    WHERE id = ?
                    """,
                    (
                        paquete.nombre,
                        paquete.descripcion,
                        paquete.fecha_inicio.isoformat(),
                        paquete.fecha_fin.isoformat(),
                        paquete.cupos_totales,
                        paquete.cupos_disponibles,
                        paquete.margen_agencia,
                        paquete.politica_precio.codigo,
                        1 if paquete.activo else 0,
                        paquete.id,
                    ),
                )
                if cursor.rowcount == 0:
                    raise ErrorNoEncontrado(f"No existe el paquete con ID {paquete.id}.")

                con.execute(
                    "DELETE FROM paquete_destinos WHERE paquete_id = ?", (paquete.id,)
                )
                for orden, destino in enumerate(paquete.destinos, start=1):
                    if destino.id is None:
                        raise ErrorNegocio("Todos los destinos deben existir en la BD.")
                    con.execute(
                        """
                        INSERT INTO paquete_destinos (paquete_id, destino_id, orden)
                        VALUES (?, ?, ?)
                        """,
                        (paquete.id, destino.id, orden),
                    )
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "No se pudo actualizar el paquete por conflicto de nombre o restriccion de cupos."
            ) from exc

        actualizado = self.obtener_por_id(paquete.id)
        if actualizado is None:
            raise ErrorNoEncontrado(f"No existe el paquete con ID {paquete.id}.")
        return actualizado

    def eliminar(self, entidad_id: int) -> None:
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute("DELETE FROM paquetes WHERE id = ?", (entidad_id,))
                if cursor.rowcount == 0:
                    raise ErrorNoEncontrado(f"No existe el paquete con ID {entidad_id}.")
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "No se puede eliminar un paquete que ya posee reservas en el historial."
            ) from exc
