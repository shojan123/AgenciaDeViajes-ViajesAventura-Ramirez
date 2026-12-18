"""Repositorio de reservas con descuento y devolucion atomica de cupos."""

from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timezone

from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado
from dominio.reserva import Reserva
from infraestructura.conexion import GestorConexion
from repositorio.base import RepositorioBase


class ReservaRepositorio(RepositorioBase[Reserva]):
    """Persiste reservas garantizando consistencia de cupos mediante transacciones."""

    def __init__(self, gestor: GestorConexion) -> None:
        super().__init__(gestor)

    @staticmethod
    def _fila_a_reserva(fila: sqlite3.Row) -> Reserva:
        return Reserva(
            reserva_id=int(fila["id"]),
            codigo=fila["codigo"],
            cliente_id=int(fila["cliente_id"]),
            paquete_id=int(fila["paquete_id"]),
            cantidad_personas=int(fila["cantidad_personas"]),
            precio_unitario=int(fila["precio_unitario"]),
            precio_total=int(fila["precio_total"]),
            estado=fila["estado"],
            creada_en=fila["creada_en"],
            cancelada_en=fila["cancelada_en"],
            paquete_nombre=fila["paquete_nombre"],
            cliente_usuario=fila["cliente_usuario"],
        )

    @staticmethod
    def _generar_codigo() -> str:
        sufijo = secrets.token_hex(4).upper()
        return f"VA-{sufijo}"

    def crear_atomica(
        self,
        cliente_id: int,
        paquete_id: int,
        cantidad_personas: int,
        precio_unitario: int,
        precio_total: int,
    ) -> Reserva:
        """Descuenta cupos y crea la reserva en una sola transaccion atomica.

        Evita sobreventa incluso si dos operaciones consultaron el mismo paquete.
        """
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        codigo = self._generar_codigo()

        with self._gestor.sesion() as con:
            actualizacion = con.execute(
                """
                UPDATE paquetes
                SET cupos_disponibles = cupos_disponibles - ?
                WHERE id = ?
                  AND activo = 1
                  AND cupos_disponibles >= ?
                """,
                (cantidad_personas, paquete_id, cantidad_personas),
            )
            if actualizacion.rowcount == 0:
                raise ErrorNegocio(
                    "No hay cupos suficientes disponibles o el paquete se encuentra inactivo."
                )

            cursor = con.execute(
                """
                INSERT INTO reservas (
                    codigo, cliente_id, paquete_id, cantidad_personas,
                    precio_unitario, precio_total, estado, creada_en
                )
                VALUES (?, ?, ?, ?, ?, ?, 'CONFIRMADA', ?)
                """,
                (
                    codigo,
                    cliente_id,
                    paquete_id,
                    cantidad_personas,
                    precio_unitario,
                    precio_total,
                    ahora,
                ),
            )
            reserva_id = int(cursor.lastrowid)

        creada = self.obtener_por_id(reserva_id)
        if creada is None:
            raise ErrorNoEncontrado("No se pudo recuperar la reserva creada.")
        return creada

    def cancelar_atomica(self, reserva_id: int) -> Reserva:
        """Marca una reserva como CANCELADA y devuelve sus cupos al paquete."""
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._gestor.sesion() as con:
            fila = con.execute(
                "SELECT id, paquete_id, cantidad_personas, estado FROM reservas WHERE id = ?",
                (reserva_id,),
            ).fetchone()
            if not fila:
                raise ErrorNoEncontrado(f"No existe la reserva con ID {reserva_id}.")
            if fila["estado"] == "CANCELADA":
                raise ErrorNegocio("La reserva ya fue cancelada previamente.")

            cursor = con.execute(
                """
                UPDATE reservas
                SET estado = 'CANCELADA', cancelada_en = ?
                WHERE id = ? AND estado = 'CONFIRMADA'
                """,
                (ahora, reserva_id),
            )
            if cursor.rowcount == 0:
                raise ErrorNegocio("No fue posible cancelar la reserva.")

            con.execute(
                """
                UPDATE paquetes
                SET cupos_disponibles = MIN(cupos_totales, cupos_disponibles + ?)
                WHERE id = ?
                """,
                (int(fila["cantidad_personas"]), int(fila["paquete_id"])),
            )

        actualizada = self.obtener_por_id(reserva_id)
        if actualizada is None:
            raise ErrorNoEncontrado(f"No existe la reserva con ID {reserva_id}.")
        return actualizada

    def obtener_por_id(self, entidad_id: int) -> Reserva | None:
        with self._gestor.sesion() as con:
            fila = con.execute(
                """
                SELECT r.*, p.nombre AS paquete_nombre, u.nombre_usuario AS cliente_usuario
                FROM reservas r
                INNER JOIN paquetes p ON p.id = r.paquete_id
                INNER JOIN usuarios u ON u.id = r.cliente_id
                WHERE r.id = ?
                """,
                (entidad_id,),
            ).fetchone()
        return self._fila_a_reserva(fila) if fila else None

    def listar_por_cliente(self, cliente_id: int) -> list[Reserva]:
        with self._gestor.sesion() as con:
            filas = con.execute(
                """
                SELECT r.*, p.nombre AS paquete_nombre, u.nombre_usuario AS cliente_usuario
                FROM reservas r
                INNER JOIN paquetes p ON p.id = r.paquete_id
                INNER JOIN usuarios u ON u.id = r.cliente_id
                WHERE r.cliente_id = ?
                ORDER BY r.creada_en DESC, r.id DESC
                """,
                (cliente_id,),
            ).fetchall()
        return [self._fila_a_reserva(f) for f in filas]

    def listar_todos(self) -> list[Reserva]:
        with self._gestor.sesion() as con:
            filas = con.execute(
                """
                SELECT r.*, p.nombre AS paquete_nombre, u.nombre_usuario AS cliente_usuario
                FROM reservas r
                INNER JOIN paquetes p ON p.id = r.paquete_id
                INNER JOIN usuarios u ON u.id = r.cliente_id
                ORDER BY r.creada_en DESC, r.id DESC
                """
            ).fetchall()
        return [self._fila_a_reserva(f) for f in filas]

    def eliminar(self, entidad_id: int) -> None:
        raise ErrorNegocio(
            "Por trazabilidad comercial, las reservas no se borran fisicamente; use cancelar()."
        )
