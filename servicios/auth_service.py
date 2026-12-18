"""Servicio de autenticacion, autorizacion (RBAC) y gestion segura de usuarios."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dominio.excepciones import (
    ErrorAutenticacion,
    ErrorAutorizacion,
    ErrorCuentaBloqueada,
    ErrorNegocio,
    ErrorNoEncontrado,
    ErrorValidacion,
)
from dominio.usuario import Administrador, Cliente, Usuario
from dominio.validaciones import validar_contrasena_fuerte
from infraestructura.auditoria import RegistradorAuditoria
from infraestructura.seguridad import ProtectorDatos
from repositorio.auditoria_repo import AuditoriaRepositorio, EventoAuditoria
from repositorio.usuario_repo import UsuarioRepositorio


class ServicioAutenticacion:
    """Gestiona registro, login con control de fuerza bruta, RBAC y cambios de clave."""

    def __init__(
        self,
        usuario_repo: UsuarioRepositorio,
        protector: ProtectorDatos,
        auditoria: RegistradorAuditoria,
        auditoria_repo: AuditoriaRepositorio,
        max_intentos: int = 5,
        minutos_bloqueo: int = 15,
    ) -> None:
        self._usuario_repo = usuario_repo
        self._protector = protector
        self._auditoria = auditoria
        self._auditoria_repo = auditoria_repo
        self._max_intentos = max_intentos
        self._minutos_bloqueo = minutos_bloqueo

    def exigir_permiso(self, actor: Usuario | None, permiso: str) -> Usuario:
        """Verifica que exista sesion activa y que el rol posea el permiso requerido."""
        if actor is None or actor.id is None:
            self._auditoria.registrar(
                "AUTORIZACION", "anonimo", "RECHAZADO", f"Intento sin sesion para {permiso}"
            )
            raise ErrorAutenticacion("Debe iniciar sesion para ejecutar esta accion.")

        actualizado = self._usuario_repo.obtener_por_id(actor.id)
        if actualizado is None or not actualizado.activo:
            self._auditoria.registrar(
                "AUTORIZACION", actor.nombre_usuario, "RECHAZADO", "Cuenta inactiva o inexistente"
            )
            raise ErrorAutenticacion("La sesion ya no es valida porque la cuenta esta inactiva.")

        if not actualizado.puede_ejecutar(permiso):
            self._auditoria.registrar(
                "AUTORIZACION",
                actualizado.nombre_usuario,
                "RECHAZADO",
                f"Permiso denegado: {permiso}",
            )
            raise ErrorAutorizacion(
                f"Acceso denegado: su rol '{actualizado.rol}' no tiene permiso para '{permiso}'."
            )
        return actualizado

    def registrar_cliente(
        self,
        nombre_usuario: str,
        nombre_completo: str,
        correo: str,
        rut: str,
        telefono: str,
        contrasena: str,
        categoria_viajero: str = "Estandar",
    ) -> Cliente:
        """Registra un nuevo cliente validando entradas y aplicando Argon2id + Fernet."""
        validar_contrasena_fuerte(contrasena)
        cliente = Cliente(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            categoria_viajero=categoria_viajero,
        )
        hash_clave = self._protector.generar_hash_contrasena(contrasena)
        creado = self._usuario_repo.crear(cliente, hash_clave)
        self._auditoria.registrar(
            "REGISTRO_CLIENTE",
            creado.nombre_usuario,
            "OK",
            f"Cliente registrado (id={creado.id})",
        )
        assert isinstance(creado, Cliente)
        return creado

    def registrar_administrador(
        self,
        nombre_usuario: str,
        nombre_completo: str,
        correo: str,
        rut: str,
        telefono: str,
        contrasena: str,
        area_gestion: str = "Operaciones",
        actor: Usuario | None = None,
    ) -> Administrador:
        """Crea el primer administrador o exige un administrador autenticado para los siguientes."""
        if self._usuario_repo.existe_administrador():
            self.exigir_permiso(actor, "usuarios.gestionar")

        validar_contrasena_fuerte(contrasena)
        admin = Administrador(
            nombre_usuario=nombre_usuario,
            nombre_completo=nombre_completo,
            correo=correo,
            rut=rut,
            telefono=telefono,
            area_gestion=area_gestion,
        )
        hash_clave = self._protector.generar_hash_contrasena(contrasena)
        creado = self._usuario_repo.crear(admin, hash_clave)
        responsable = actor.nombre_usuario if actor else creado.nombre_usuario
        self._auditoria.registrar(
            "REGISTRO_ADMIN",
            responsable,
            "OK",
            f"Administrador creado: {creado.nombre_usuario} (id={creado.id})",
        )
        assert isinstance(creado, Administrador)
        return creado

    def iniciar_sesion(self, identificador: str, contrasena: str) -> Usuario:
        """Autentica por usuario o correo aplicando mitigacion de fuerza bruta."""
        id_limpio = (identificador or "").strip().lower()
        if not id_limpio or not isinstance(contrasena, str) or not contrasena:
            raise ErrorAutenticacion("Debe ingresar usuario/correo y contrasena.")

        credencial = self._usuario_repo.obtener_credencial(id_limpio)
        if credencial is None:
            self._auditoria.registrar(
                "LOGIN", id_limpio, "RECHAZADO", "Credenciales invalidas"
            )
            raise ErrorAutenticacion("Credenciales invalidas.")

        usuario = credencial.usuario
        assert usuario.id is not None

        if not usuario.activo:
            self._auditoria.registrar(
                "LOGIN", usuario.nombre_usuario, "RECHAZADO", "Cuenta desactivada"
            )
            raise ErrorAutenticacion("Credenciales invalidas.")

        ahora = datetime.now(timezone.utc)
        if credencial.bloqueado_hasta:
            hasta = datetime.fromisoformat(credencial.bloqueado_hasta)
            if ahora < hasta:
                minutos_restantes = max(1, int((hasta - ahora).total_seconds() // 60) + 1)
                self._auditoria.registrar(
                    "LOGIN",
                    usuario.nombre_usuario,
                    "BLOQUEADO",
                    f"Intento durante bloqueo ({minutos_restantes} min restantes)",
                )
                raise ErrorCuentaBloqueada(
                    f"Cuenta bloqueada temporalmente por intentos fallidos. "
                    f"Reintente en aproximadamente {minutos_restantes} minuto(s)."
                )

        if not self._protector.verificar_contrasena(contrasena, credencial.contrasena_hash):
            nuevos_intentos = credencial.intentos_fallidos + 1
            if nuevos_intentos >= self._max_intentos:
                bloqueo = (ahora + timedelta(minutes=self._minutos_bloqueo)).isoformat(
                    timespec="seconds"
                )
                self._usuario_repo.registrar_intento_fallido(
                    usuario.id, nuevos_intentos, bloqueo
                )
                self._auditoria.registrar(
                    "LOGIN",
                    usuario.nombre_usuario,
                    "BLOQUEADO",
                    f"Cuenta bloqueada tras {nuevos_intentos} intentos fallidos",
                )
                raise ErrorCuentaBloqueada(
                    f"Cuenta bloqueada por {self._minutos_bloqueo} minutos debido a "
                    f"multiples intentos fallidos."
                )

            self._usuario_repo.registrar_intento_fallido(usuario.id, nuevos_intentos, None)
            self._auditoria.registrar(
                "LOGIN",
                usuario.nombre_usuario,
                "RECHAZADO",
                f"Contrasena incorrecta (intento {nuevos_intentos}/{self._max_intentos})",
            )
            raise ErrorAutenticacion("Credenciales invalidas.")

        self._usuario_repo.reiniciar_intentos(usuario.id)
        self._auditoria.registrar(
            "LOGIN", usuario.nombre_usuario, "OK", f"Inicio de sesion exitoso ({usuario.rol})"
        )
        return usuario

    def cambiar_contrasena(
        self, actor: Usuario, contrasena_actual: str, contrasena_nueva: str
    ) -> None:
        """Permite al usuario autenticado rotar su contrasena de forma segura."""
        if actor.id is None:
            raise ErrorAutenticacion("Sesion invalida.")
        credencial = self._usuario_repo.obtener_credencial(actor.nombre_usuario)
        if credencial is None:
            raise ErrorNoEncontrado("La cuenta ya no existe.")
        if not self._protector.verificar_contrasena(
            contrasena_actual, credencial.contrasena_hash
        ):
            self._auditoria.registrar(
                "CAMBIO_CLAVE", actor.nombre_usuario, "RECHAZADO", "Clave actual incorrecta"
            )
            raise ErrorAutenticacion("La contrasena actual es incorrecta.")
        if contrasena_actual == contrasena_nueva:
            raise ErrorValidacion("La nueva contrasena debe ser distinta a la actual.")

        validar_contrasena_fuerte(contrasena_nueva)
        nuevo_hash = self._protector.generar_hash_contrasena(contrasena_nueva)
        self._usuario_repo.actualizar_hash_contrasena(actor.id, nuevo_hash)
        self._auditoria.registrar(
            "CAMBIO_CLAVE", actor.nombre_usuario, "OK", "Contrasena actualizada con Argon2id"
        )

    def listar_usuarios(self, actor: Usuario) -> list[Usuario]:
        self.exigir_permiso(actor, "usuarios.gestionar")
        return self._usuario_repo.listar_todos()

    def cambiar_estado_usuario(
        self, actor: Usuario, usuario_id: int, activo: bool
    ) -> None:
        admin = self.exigir_permiso(actor, "usuarios.gestionar")
        if admin.id == usuario_id and not activo:
            raise ErrorNegocio("Un administrador no puede desactivar su propia cuenta.")
        self._usuario_repo.cambiar_estado_activo(usuario_id, activo)
        estado_txt = "activado" if activo else "desactivado"
        self._auditoria.registrar(
            "ESTADO_USUARIO",
            admin.nombre_usuario,
            "OK",
            f"Usuario id={usuario_id} {estado_txt}",
        )

    def consultar_auditoria(self, actor: Usuario, limite: int = 30) -> list[EventoAuditoria]:
        self.exigir_permiso(actor, "auditoria.ver")
        return self._auditoria_repo.listar_recientes(limite=limite)
