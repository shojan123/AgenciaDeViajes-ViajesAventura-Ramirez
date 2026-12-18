"""Repositorio de usuarios con cifrado transparente de PII y control de bloqueos."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado
from dominio.usuario import Usuario, crear_entidad_usuario
from infraestructura.conexion import GestorConexion
from infraestructura.seguridad import ProtectorDatos
from repositorio.base import RepositorioBase


@dataclass(frozen=True)
class RegistroCredencial:
    """Datos internos necesarios para autenticar y controlar intentos fallidos."""

    usuario: Usuario
    contrasena_hash: str
    intentos_fallidos: int
    bloqueado_hasta: str | None


class UsuarioRepositorio(RepositorioBase[Usuario]):
    """Persiste entidades Cliente y Administrador protegiendo credenciales y PII."""

    def __init__(self, gestor: GestorConexion, protector: ProtectorDatos) -> None:
        super().__init__(gestor)
        self._protector = protector

    def _fila_a_usuario(self, fila: sqlite3.Row) -> Usuario:
        return crear_entidad_usuario(
            rol=fila["rol"],
            nombre_usuario=fila["nombre_usuario"],
            nombre_completo=fila["nombre_completo"],
            correo=self._protector.descifrar(fila["correo_cifrado"]),
            rut=self._protector.descifrar(fila["rut_cifrado"]),
            telefono=self._protector.descifrar(fila["telefono_cifrado"]),
            atributo_rol=fila["atributo_rol"],
            usuario_id=fila["id"],
            activo=bool(fila["activo"]),
        )

    def crear(self, usuario: Usuario, contrasena_hash: str) -> Usuario:
        """Inserta un nuevo usuario cifrando correo, RUT y telefono en reposo."""
        ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        correo_indice = self._protector.indice_ciego(usuario.correo)
        correo_cifrado = self._protector.cifrar(usuario.correo)
        rut_cifrado = self._protector.cifrar(usuario.rut)
        telefono_cifrado = self._protector.cifrar(usuario.telefono)

        try:
            with self._gestor.sesion() as con:
                cursor = con.execute(
                    """
                    INSERT INTO usuarios (
                        nombre_usuario, nombre_completo, rol, correo_indice,
                        correo_cifrado, rut_cifrado, telefono_cifrado,
                        contrasena_hash, atributo_rol, activo, creado_en
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        usuario.nombre_usuario,
                        usuario.nombre_completo,
                        usuario.rol,
                        correo_indice,
                        correo_cifrado,
                        rut_cifrado,
                        telefono_cifrado,
                        contrasena_hash,
                        usuario.atributo_rol,
                        1 if usuario.activo else 0,
                        ahora,
                    ),
                )
                nuevo_id = int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "Ya existe un usuario registrado con ese nombre de usuario o correo."
            ) from exc

        creado = self.obtener_por_id(nuevo_id)
        if creado is None:
            raise ErrorNoEncontrado("No se pudo recuperar el usuario recien creado.")
        return creado

    def obtener_por_id(self, entidad_id: int) -> Usuario | None:
        with self._gestor.sesion() as con:
            fila = con.execute(
                "SELECT * FROM usuarios WHERE id = ?", (entidad_id,)
            ).fetchone()
        return self._fila_a_usuario(fila) if fila else None

    def obtener_credencial(self, identificador: str) -> RegistroCredencial | None:
        """Busca una cuenta por nombre_usuario o por indice ciego de correo."""
        limpio = identificador.strip().lower()
        indice_correo = self._protector.indice_ciego(limpio)
        with self._gestor.sesion() as con:
            fila = con.execute(
                """
                SELECT * FROM usuarios
                WHERE nombre_usuario = ? OR correo_indice = ?
                """,
                (limpio, indice_correo),
            ).fetchone()
        if not fila:
            return None
        return RegistroCredencial(
            usuario=self._fila_a_usuario(fila),
            contrasena_hash=fila["contrasena_hash"],
            intentos_fallidos=int(fila["intentos_fallidos"]),
            bloqueado_hasta=fila["bloqueado_hasta"],
        )

    def registrar_intento_fallido(
        self, usuario_id: int, nuevos_intentos: int, bloqueado_hasta: str | None
    ) -> None:
        with self._gestor.sesion() as con:
            con.execute(
                """
                UPDATE usuarios
                SET intentos_fallidos = ?, bloqueado_hasta = ?
                WHERE id = ?
                """,
                (nuevos_intentos, bloqueado_hasta, usuario_id),
            )

    def reiniciar_intentos(self, usuario_id: int) -> None:
        with self._gestor.sesion() as con:
            con.execute(
                """
                UPDATE usuarios
                SET intentos_fallidos = 0, bloqueado_hasta = NULL
                WHERE id = ?
                """,
                (usuario_id,),
            )

    def actualizar_hash_contrasena(self, usuario_id: int, nuevo_hash: str) -> None:
        with self._gestor.sesion() as con:
            cursor = con.execute(
                "UPDATE usuarios SET contrasena_hash = ? WHERE id = ?",
                (nuevo_hash, usuario_id),
            )
            if cursor.rowcount == 0:
                raise ErrorNoEncontrado("Usuario no encontrado.")

    def cambiar_estado_activo(self, usuario_id: int, activo: bool) -> None:
        with self._gestor.sesion() as con:
            cursor = con.execute(
                "UPDATE usuarios SET activo = ? WHERE id = ?",
                (1 if activo else 0, usuario_id),
            )
            if cursor.rowcount == 0:
                raise ErrorNoEncontrado("Usuario no encontrado.")

    def existe_administrador(self) -> bool:
        with self._gestor.sesion() as con:
            fila = con.execute(
                "SELECT 1 FROM usuarios WHERE rol = 'administrador' AND activo = 1 LIMIT 1"
            ).fetchone()
        return fila is not None

    def listar_todos(self) -> list[Usuario]:
        with self._gestor.sesion() as con:
            filas = con.execute("SELECT * FROM usuarios ORDER BY id ASC").fetchall()
        return [self._fila_a_usuario(f) for f in filas]

    def eliminar(self, entidad_id: int) -> None:
        try:
            with self._gestor.sesion() as con:
                cursor = con.execute("DELETE FROM usuarios WHERE id = ?", (entidad_id,))
                if cursor.rowcount == 0:
                    raise ErrorNoEncontrado("Usuario no encontrado.")
        except sqlite3.IntegrityError as exc:
            raise ErrorNegocio(
                "No se puede eliminar un usuario que posee reservas registradas."
            ) from exc
