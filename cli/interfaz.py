"""Menus de consola y presentacion legible para Viajes Aventura."""

from __future__ import annotations

import getpass
from dataclasses import dataclass

from dominio.destino import Destino
from dominio.excepciones import ErrorViajesAventura
from dominio.paquete import PaqueteTuristico
from dominio.reserva import Reserva
from dominio.usuario import Administrador, Cliente, Usuario
from infraestructura.auditoria import RegistradorAuditoria
from infraestructura.conexion import GestorConexion
from infraestructura.configuracion import Configuracion
from infraestructura.seguridad import ProtectorDatos
from repositorio.auditoria_repo import AuditoriaRepositorio
from repositorio.destino_repo import DestinoRepositorio
from repositorio.paquete_repo import PaqueteRepositorio
from repositorio.reserva_repo import ReservaRepositorio
from repositorio.usuario_repo import UsuarioRepositorio
from servicios.auth_service import ServicioAutenticacion
from servicios.destino_service import ServicioDestinos
from servicios.paquete_service import ServicioPaquetes
from servicios.reserva_service import ServicioReservas


@dataclass
class ContenedorAplicacion:
    """Agrupa las dependencias listas para usar desde CLI, pruebas o demostracion."""

    config: Configuracion
    gestor_bd: GestorConexion
    protector: ProtectorDatos
    auditoria: RegistradorAuditoria
    usuario_repo: UsuarioRepositorio
    destino_repo: DestinoRepositorio
    paquete_repo: PaqueteRepositorio
    reserva_repo: ReservaRepositorio
    auditoria_repo: AuditoriaRepositorio
    auth: ServicioAutenticacion
    destinos: ServicioDestinos
    paquetes: ServicioPaquetes
    reservas: ServicioReservas

    def cerrar(self) -> None:
        self.auditoria.cerrar()


def construir_aplicacion(config: Configuracion) -> ContenedorAplicacion:
    """Ensambla todas las capas respetando inyeccion de dependencias."""
    gestor_bd = GestorConexion(config.ruta_bd)
    gestor_bd.inicializar_esquema()
    protector = ProtectorDatos(config.clave_maestra)
    auditoria = RegistradorAuditoria(gestor_bd, config.ruta_log)

    usuario_repo = UsuarioRepositorio(gestor_bd, protector)
    destino_repo = DestinoRepositorio(gestor_bd)
    paquete_repo = PaqueteRepositorio(gestor_bd)
    reserva_repo = ReservaRepositorio(gestor_bd)
    auditoria_repo = AuditoriaRepositorio(gestor_bd)

    auth = ServicioAutenticacion(
        usuario_repo=usuario_repo,
        protector=protector,
        auditoria=auditoria,
        auditoria_repo=auditoria_repo,
        max_intentos=config.max_intentos_login,
        minutos_bloqueo=config.minutos_bloqueo,
    )
    destinos = ServicioDestinos(destino_repo, auth, auditoria)
    paquetes = ServicioPaquetes(paquete_repo, destino_repo, auth, auditoria)
    reservas = ServicioReservas(reserva_repo, paquete_repo, auth, auditoria)

    return ContenedorAplicacion(
        config=config,
        gestor_bd=gestor_bd,
        protector=protector,
        auditoria=auditoria,
        usuario_repo=usuario_repo,
        destino_repo=destino_repo,
        paquete_repo=paquete_repo,
        reserva_repo=reserva_repo,
        auditoria_repo=auditoria_repo,
        auth=auth,
        destinos=destinos,
        paquetes=paquetes,
        reservas=reservas,
    )


def formato_clp(monto: int) -> str:
    return f"${monto:,}".replace(",", ".")


def _leer_texto(mensaje: str, opcional: bool = False) -> str:
    valor = input(mensaje).strip()
    if not opcional and not valor:
        raise ErrorViajesAventura("El campo no puede quedar vacio.")
    return valor


def _leer_entero(mensaje: str, opcional: bool = False) -> int | None:
    valor = input(mensaje).strip()
    if opcional and not valor:
        return None
    try:
        return int(valor)
    except ValueError as exc:
        raise ErrorViajesAventura("Debe ingresar un numero entero valido.") from exc


def _leer_ids(mensaje: str) -> list[int]:
    texto = _leer_texto(mensaje)
    try:
        return [int(parte.strip()) for parte in texto.split(",") if parte.strip()]
    except ValueError as exc:
        raise ErrorViajesAventura("Ingrese IDs numericos separados por coma (ej. 1,2).") from exc


def _leer_clave(mensaje: str) -> str:
    return getpass.getpass(mensaje)


def _imprimir_titulo(texto: str) -> None:
    linea = "=" * 68
    print(f"\n{linea}\n  {texto}\n{linea}")


def _imprimir_destinos(destinos: list[Destino]) -> None:
    if not destinos:
        print("  (No hay destinos registrados.)")
        return
    for d in destinos:
        estado = "Activo" if d.activo else "Inactivo"
        print(
            f"  [ID {d.id}] {d.nombre} — {d.ciudad}, {d.pais} | "
            f"Costo base: {formato_clp(d.costo_base)} | {estado}"
        )
        print(f"       Actividades: {d.actividades}")
        print(f"       Descripcion: {d.descripcion}")


def _imprimir_paquetes(paquetes: list[PaqueteTuristico]) -> None:
    if not paquetes:
        print("  (No hay paquetes disponibles.)")
        return
    for p in paquetes:
        estado = "Activo" if p.activo else "Inactivo"
        nombres_dest = ", ".join(f"{d.nombre} ({d.ciudad})" for d in p.destinos)
        print(
            f"  [ID {p.id}] {p.nombre} | {p.fecha_inicio} -> {p.fecha_fin} "
            f"({p.duracion_dias()} dias) | {estado}"
        )
        print(f"       Destinos: {nombres_dest}")
        print(
            f"       Costo/pers.: {formato_clp(p.costo_por_persona())} "
            f"(Destinos: {formato_clp(p.costo_destinos())} + Margen: {formato_clp(p.margen_agencia)})"
        )
        print(
            f"       Politica: {p.politica_precio.descripcion} | "
            f"Cupos: {p.cupos_disponibles}/{p.cupos_totales}"
        )


def _imprimir_reservas(reservas: list[Reserva]) -> None:
    if not reservas:
        print("  (No hay reservas registradas.)")
        return
    for r in reservas:
        extra = f" | Cancelada: {r.cancelada_en}" if r.cancelada_en else ""
        print(
            f"  [ID {r.id}] Codigo: {r.codigo} | Estado: {r.estado} | "
            f"Paquete: {r.paquete_nombre} | Cliente: {r.cliente_usuario}"
        )
        print(
            f"       Personas: {r.cantidad_personas} | Unitario: {formato_clp(r.precio_unitario)} | "
            f"Total: {formato_clp(r.precio_total)} | Fecha: {r.creada_en}{extra}"
        )


class InterfazConsola:
    """Controla el flujo interactivo en consola para Viajes Aventura."""

    def __init__(self, app: ContenedorAplicacion) -> None:
        self._app = app
        self._usuario_actual: Usuario | None = None

    def ejecutar(self) -> None:
        _imprimir_titulo("VIAJES AVENTURA - Sistema de Gestion de Agencia de Viajes")
        if not self._app.usuario_repo.existe_administrador():
            print(
                "  [Aviso] Aun no existe un administrador. "
                "Ejecute 'python main.py alta-admin' para crearlo."
            )

        while True:
            if self._usuario_actual is None:
                if not self._menu_inicio():
                    print("\nHasta pronto.")
                    break
            elif isinstance(self._usuario_actual, Administrador):
                self._menu_administrador(self._usuario_actual)
            elif isinstance(self._usuario_actual, Cliente):
                self._menu_cliente(self._usuario_actual)

    def _menu_inicio(self) -> bool:
        print("\n--- Menu de Acceso ---")
        print("1. Iniciar sesion")
        print("2. Registrarse como cliente")
        print("0. Salir")
        opcion = input("Seleccione una opcion: ").strip()

        try:
            if opcion == "1":
                identificador = _leer_texto("Usuario o correo: ")
                clave = _leer_clave("Contrasena: ")
                self._usuario_actual = self._app.auth.iniciar_sesion(identificador, clave)
                print(f"\nBienvenido(a): {self._usuario_actual.mostrar_resumen()}")
            elif opcion == "2":
                self._flujo_registro_cliente()
            elif opcion == "0":
                return False
            else:
                print("Opcion no reconocida.")
        except ErrorViajesAventura as exc:
            print(f"[Error] {exc}")
        return True

    def _flujo_registro_cliente(self) -> None:
        _imprimir_titulo("Registro de Nuevo Cliente")
        usuario = _leer_texto("Nombre de usuario (3-32 caracteres): ")
        nombre = _leer_texto("Nombre completo: ")
        correo = _leer_texto("Correo electronico: ")
        rut = _leer_texto("RUT chileno (ej. 12345678-5): ")
        telefono = _leer_texto("Telefono (ej. +56912345678): ")
        print("Requisitos clave: 12-128 caracteres, mayuscula, minuscula, numero y simbolo.")
        clave = _leer_clave("Contrasena: ")
        confirmacion = _leer_clave("Confirme contrasena: ")
        if clave != confirmacion:
            raise ErrorViajesAventura("Las contrasenas no coinciden.")

        creado = self._app.auth.registrar_cliente(
            nombre_usuario=usuario,
            nombre_completo=nombre,
            correo=correo,
            rut=rut,
            telefono=telefono,
            contrasena=clave,
        )
        print(f"[OK] Cuenta creada correctamente para {creado.nombre_usuario}. Ya puede iniciar sesion.")

    def _menu_administrador(self, admin: Administrador) -> None:
        print(f"\n--- Panel Administrador ({admin.nombre_usuario}) ---")
        print("1. Gestionar destinos (CRUD)")
        print("2. Gestionar paquetes turisticos (CRUD)")
        print("3. Ver todas las reservas / cancelar reserva")
        print("4. Ver usuarios y activar/desactivar cuenta")
        print("5. Ver registro de auditoria de seguridad")
        print("6. Cambiar mi contrasena")
        print("0. Cerrar sesion")
        opcion = input("Seleccione una opcion: ").strip()

        try:
            if opcion == "1":
                self._submenu_destinos(admin)
            elif opcion == "2":
                self._submenu_paquetes(admin)
            elif opcion == "3":
                self._submenu_reservas_admin(admin)
            elif opcion == "4":
                self._submenu_usuarios(admin)
            elif opcion == "5":
                eventos = self._app.auth.consultar_auditoria(admin, limite=25)
                _imprimir_titulo("Ultimos Eventos de Auditoria de Seguridad")
                for ev in eventos:
                    print(
                        f"  [{ev.ocurrido_en}] {ev.evento} | actor={ev.actor} | "
                        f"{ev.resultado} | {ev.detalle}"
                    )
            elif opcion == "6":
                self._flujo_cambio_clave(admin)
            elif opcion == "0":
                self._usuario_actual = None
                print("Sesion cerrada.")
            else:
                print("Opcion no reconocida.")
        except ErrorViajesAventura as exc:
            print(f"[Error] {exc}")

    def _submenu_destinos(self, admin: Administrador) -> None:
        print("\n--- Gestion de Destinos ---")
        print("1. Listar destinos")
        print("2. Registrar nuevo destino")
        print("3. Modificar destino")
        print("4. Eliminar destino")
        print("0. Volver")
        op = input("Seleccione una opcion: ").strip()

        if op == "1":
            _imprimir_destinos(self._app.destinos.listar_destinos(admin, solo_activos=False))
        elif op == "2":
            nombre = _leer_texto("Nombre del destino: ")
            pais = _leer_texto("Pais: ")
            ciudad = _leer_texto("Ciudad: ")
            descripcion = _leer_texto("Descripcion: ")
            actividades = _leer_texto("Actividades incluidas: ")
            costo = _leer_entero("Costo base por persona (CLP): ")
            assert costo is not None
            creado = self._app.destinos.crear_destino(
                admin, nombre, pais, ciudad, descripcion, actividades, costo
            )
            print(f"[OK] Destino registrado con ID {creado.id}.")
        elif op == "3":
            _imprimir_destinos(self._app.destinos.listar_destinos(admin, solo_activos=False))
            destino_id = _leer_entero("ID del destino a modificar: ")
            assert destino_id is not None
            print("(Deje en blanco los campos que no desea cambiar)")
            nombre = _leer_texto("Nuevo nombre: ", opcional=True) or None
            pais = _leer_texto("Nuevo pais: ", opcional=True) or None
            ciudad = _leer_texto("Nueva ciudad: ", opcional=True) or None
            descripcion = _leer_texto("Nueva descripcion: ", opcional=True) or None
            actividades = _leer_texto("Nuevas actividades: ", opcional=True) or None
            costo = _leer_entero("Nuevo costo base (CLP): ", opcional=True)
            actualizado = self._app.destinos.modificar_destino(
                admin, destino_id, nombre, pais, ciudad, descripcion, actividades, costo
            )
            print(f"[OK] Destino ID {actualizado.id} actualizado.")
        elif op == "4":
            _imprimir_destinos(self._app.destinos.listar_destinos(admin, solo_activos=False))
            destino_id = _leer_entero("ID del destino a eliminar: ")
            assert destino_id is not None
            self._app.destinos.eliminar_destino(admin, destino_id)
            print(f"[OK] Destino ID {destino_id} eliminado.")

    def _submenu_paquetes(self, admin: Administrador) -> None:
        print("\n--- Gestion de Paquetes Turisticos ---")
        print("1. Listar paquetes")
        print("2. Crear paquete combinando destinos")
        print("3. Modificar paquete")
        print("4. Cotizar paquete")
        print("5. Eliminar paquete")
        print("0. Volver")
        op = input("Seleccione una opcion: ").strip()

        if op == "1":
            _imprimir_paquetes(self._app.paquetes.listar_paquetes(admin, solo_activos=False))
        elif op == "2":
            _imprimir_destinos(self._app.destinos.listar_destinos(admin, solo_activos=True))
            nombre = _leer_texto("Nombre del paquete: ")
            descripcion = _leer_texto("Descripcion: ")
            fecha_ini = _leer_texto("Fecha de inicio (AAAA-MM-DD): ")
            fecha_fin = _leer_texto("Fecha de termino (AAAA-MM-DD): ")
            cupos = _leer_entero("Cupos totales: ")
            margen = _leer_entero("Margen de agencia (CLP, ej. 25000): ")
            politica = (
                _leer_texto(
                    "Politica de precio (estandar / temporada_alta / grupo) [estandar]: ",
                    opcional=True,
                )
                or "estandar"
            )
            destino_ids = _leer_ids("IDs de destinos separados por coma (ej. 1,2): ")
            assert cupos is not None and margen is not None
            creado = self._app.paquetes.crear_paquete(
                admin, nombre, descripcion, fecha_ini, fecha_fin,
                cupos, destino_ids, margen, politica
            )
            print(
                f"[OK] Paquete '{creado.nombre}' creado (ID {creado.id}) | "
                f"Costo por persona: {formato_clp(creado.costo_por_persona())}"
            )
        elif op == "3":
            _imprimir_paquetes(self._app.paquetes.listar_paquetes(admin, solo_activos=False))
            paquete_id = _leer_entero("ID del paquete a modificar: ")
            assert paquete_id is not None
            print("(Deje en blanco los campos que no desea cambiar)")
            nombre = _leer_texto("Nuevo nombre: ", opcional=True) or None
            descripcion = _leer_texto("Nueva descripcion: ", opcional=True) or None
            fecha_ini = _leer_texto("Nueva fecha inicio (AAAA-MM-DD): ", opcional=True) or None
            fecha_fin = _leer_texto("Nueva fecha termino (AAAA-MM-DD): ", opcional=True) or None
            cupos = _leer_entero("Nuevos cupos totales: ", opcional=True)
            margen = _leer_entero("Nuevo margen de agencia (CLP): ", opcional=True)
            politica = _leer_texto("Nueva politica (estandar/temporada_alta/grupo): ", opcional=True) or None
            ids_txt = _leer_texto("Nuevos IDs de destinos (ej. 1,3): ", opcional=True)
            destino_ids = (
                [int(x.strip()) for x in ids_txt.split(",") if x.strip()]
                if ids_txt
                else None
            )
            actualizado = self._app.paquetes.modificar_paquete(
                admin, paquete_id, nombre, descripcion, fecha_ini, fecha_fin,
                cupos, destino_ids, margen, politica
            )
            print(f"[OK] Paquete ID {actualizado.id} actualizado.")
        elif op == "4":
            paquete_id = _leer_entero("ID del paquete: ")
            personas = _leer_entero("Cantidad de personas: ")
            assert paquete_id is not None and personas is not None
            cot = self._app.paquetes.cotizar_paquete(admin, paquete_id, personas)
            print(
                f"  Paquete: {cot['paquete']} | Destinos: {cot['cantidad_destinos']} | "
                f"Politica: {cot['politica_precio']}\n"
                f"  Unitario: {formato_clp(int(cot['costo_por_persona']))} x {cot['cantidad_personas']} pers. "
                f"=> TOTAL: {formato_clp(int(cot['precio_total']))}"
            )
        elif op == "5":
            paquete_id = _leer_entero("ID del paquete a eliminar: ")
            assert paquete_id is not None
            self._app.paquetes.eliminar_paquete(admin, paquete_id)
            print(f"[OK] Paquete ID {paquete_id} eliminado.")

    def _submenu_reservas_admin(self, admin: Administrador) -> None:
        reservas = self._app.reservas.listar_todas_las_reservas(admin)
        _imprimir_titulo("Reservas Registradas en el Sistema")
        _imprimir_reservas(reservas)
        cancelar_id = _leer_entero(
            "\nIngrese ID de reserva a cancelar (o Enter para volver): ", opcional=True
        )
        if cancelar_id is not None:
            cancelada = self._app.reservas.cancelar_reserva(admin, cancelar_id)
            print(f"[OK] Reserva {cancelada.codigo} cancelada y cupos liberados.")

    def _submenu_usuarios(self, admin: Administrador) -> None:
        usuarios = self._app.auth.listar_usuarios(admin)
        _imprimir_titulo("Usuarios Registrados")
        for u in usuarios:
            estado = "Activo" if u.activo else "Inactivo"
            print(
                f"  [ID {u.id}] {u.mostrar_resumen()} | "
                f"Correo: {u.correo} | RUT: {u.rut} | {estado}"
            )
        uid = _leer_entero("\nID de usuario para cambiar estado (o Enter para volver): ", opcional=True)
        if uid is not None:
            accion = _leer_texto("Escriba 'activar' o 'desactivar': ").lower()
            if accion not in ("activar", "desactivar"):
                raise ErrorViajesAventura("Accion invalida. Use 'activar' o 'desactivar'.")
            self._app.auth.cambiar_estado_usuario(admin, uid, activo=(accion == "activar"))
            print(f"[OK] Estado del usuario ID {uid} actualizado.")

    def _menu_cliente(self, cliente: Cliente) -> None:
        print(f"\n--- Panel Cliente ({cliente.nombre_usuario}) ---")
        print("1. Consultar destinos disponibles")
        print("2. Consultar paquetes disponibles y cotizar")
        print("3. Realizar una reserva")
        print("4. Consultar mi historial de reservas")
        print("5. Cancelar una reserva propia")
        print("6. Cambiar mi contrasena")
        print("0. Cerrar sesion")
        opcion = input("Seleccione una opcion: ").strip()

        try:
            if opcion == "1":
                termino = _leer_texto("Filtrar por texto (Enter para ver todos): ", opcional=True)
                destinos = self._app.destinos.buscar_destinos(cliente, termino)
                _imprimir_destinos(destinos)
            elif opcion == "2":
                personas = _leer_entero("Personas a viajar [1]: ", opcional=True) or 1
                desde = _leer_texto("Fecha desde (AAAA-MM-DD, opcional): ", opcional=True) or None
                hasta = _leer_texto("Fecha hasta (AAAA-MM-DD, opcional): ", opcional=True) or None
                paquetes = self._app.paquetes.consultar_disponibilidad(
                    cliente, personas=personas, fecha_desde=desde, fecha_hasta=hasta
                )
                _imprimir_paquetes(paquetes)
                for p in paquetes:
                    print(
                        f"     -> Estimado para {personas} pers. en [{p.id}] {p.nombre}: "
                        f"{formato_clp(p.calcular_precio_total(personas))}"
                    )
            elif opcion == "3":
                paquetes = self._app.paquetes.consultar_disponibilidad(cliente, personas=1)
                _imprimir_paquetes(paquetes)
                if not paquetes:
                    return
                paquete_id = _leer_entero("ID del paquete a reservar: ")
                personas = _leer_entero("Cantidad de personas: ")
                assert paquete_id is not None and personas is not None
                cot = self._app.paquetes.cotizar_paquete(cliente, paquete_id, personas)
                print(
                    f"Resumen: {cot['paquete']} | {personas} pers. | "
                    f"Total a pagar: {formato_clp(int(cot['precio_total']))}"
                )
                confirma = input("Confirmar reserva? (s/n): ").strip().lower()
                if confirma == "s":
                    reserva = self._app.reservas.crear_reserva(cliente, paquete_id, personas)
                    print(
                        f"[OK] Reserva confirmada. Codigo: {reserva.codigo} | "
                        f"Total: {formato_clp(reserva.precio_total)}"
                    )
                else:
                    print("Reserva cancelada por el usuario.")
            elif opcion == "4":
                historial = self._app.reservas.consultar_historial_propio(cliente)
                _imprimir_titulo(f"Historial de Reservas de {cliente.nombre_usuario}")
                _imprimir_reservas(historial)
            elif opcion == "5":
                historial = self._app.reservas.consultar_historial_propio(cliente)
                _imprimir_reservas(historial)
                reserva_id = _leer_entero("ID de la reserva a cancelar: ")
                assert reserva_id is not None
                cancelada = self._app.reservas.cancelar_reserva(cliente, reserva_id)
                print(f"[OK] Reserva {cancelada.codigo} cancelada.")
            elif opcion == "6":
                self._flujo_cambio_clave(cliente)
            elif opcion == "0":
                self._usuario_actual = None
                print("Sesion cerrada.")
            else:
                print("Opcion no reconocida.")
        except ErrorViajesAventura as exc:
            print(f"[Error] {exc}")

    def _flujo_cambio_clave(self, usuario: Usuario) -> None:
        actual = _leer_clave("Contrasena actual: ")
        nueva = _leer_clave("Nueva contrasena (12+ chars, mayus, minus, numero, simbolo): ")
        confirma = _leer_clave("Confirme nueva contrasena: ")
        if nueva != confirma:
            raise ErrorViajesAventura("Las contrasenas nuevas no coinciden.")
        self._app.auth.cambiar_contrasena(usuario, actual, nueva)
        print("[OK] Contrasena actualizada correctamente.")
