"""Pruebas de seguridad: Argon2id, Fernet, indice ciego, bloqueo, RBAC y SQLi."""

from __future__ import annotations

from contextlib import closing
import os
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from cryptography.fernet import Fernet

from cli.interfaz import construir_aplicacion
from dominio.excepciones import (
    ErrorAutenticacion,
    ErrorAutorizacion,
    ErrorConfiguracion,
    ErrorCuentaBloqueada,
)
from infraestructura.configuracion import (
    Configuracion,
    cargar_configuracion,
    inicializar_archivo_env,
)
from infraestructura.seguridad import ProtectorDatos


class TestSeguridad(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="va_test_sec_")
        self._dir = Path(self._tmp.name)
        self._clave = Fernet.generate_key().decode("ascii")
        self._config = Configuracion(
            clave_maestra=self._clave,
            ruta_bd=self._dir / "seguridad.db",
            ruta_log=self._dir / "seguridad.log",
            max_intentos_login=3,
            minutos_bloqueo=10,
        )
        self.app = construir_aplicacion(self._config)
        self.admin = self.app.auth.registrar_administrador(
            "admin_sec", "Admin Seguridad", "admin@va.cl", "11111111-1",
            "+56911111111", "Admin#Segura2026!", "Seguridad",
        )
        self.cliente = self.app.auth.registrar_cliente(
            "cliente_sec", "Cliente Prueba", "cliente@ejemplo.cl", "12345678-5",
            "+56987654321", "Cliente#Segura2026!",
        )

    def tearDown(self) -> None:
        self.app.cerrar()
        self._tmp.cleanup()

    def test_argon2id_sal_unica_por_cuenta(self) -> None:
        protector = ProtectorDatos(self._clave)
        h1 = protector.generar_hash_contrasena("MismaClave#2026!")
        h2 = protector.generar_hash_contrasena("MismaClave#2026!")
        self.assertTrue(h1.startswith("$argon2id$"))
        self.assertNotEqual(h1, h2)
        self.assertTrue(protector.verificar_contrasena("MismaClave#2026!", h1))
        self.assertFalse(protector.verificar_contrasena("ClaveDistinta#2026!", h1))

    def test_pii_cifrada_en_sqlite_sin_texto_plano(self) -> None:
        with closing(sqlite3.connect(self._config.ruta_bd)) as con:
            fila = con.execute(
                "SELECT correo_cifrado, rut_cifrado, telefono_cifrado, contrasena_hash "
                "FROM usuarios WHERE nombre_usuario = ?",
                ("cliente_sec",),
            ).fetchone()
        self.assertNotIn("cliente@ejemplo.cl", fila[0])
        self.assertNotIn("12345678-5", fila[1])
        self.assertNotIn("+56987654321", fila[2])
        self.assertTrue(fila[3].startswith("$argon2id$"))
        self.assertNotIn("Cliente#Segura2026!", fila[3])

        # Sin embargo, al iniciar sesion por correo (indice ciego) recupera los datos descifrados.
        autenticado = self.app.auth.iniciar_sesion("cliente@ejemplo.cl", "Cliente#Segura2026!")
        self.assertEqual(autenticado.rut, "12345678-5")
        self.assertEqual(autenticado.correo, "cliente@ejemplo.cl")

    def test_bloqueo_por_fuerza_bruta(self) -> None:
        for _ in range(2):
            with self.assertRaises(ErrorAutenticacion):
                self.app.auth.iniciar_sesion("cliente_sec", "MalaClave#2026!")
        with self.assertRaises(ErrorCuentaBloqueada):
            self.app.auth.iniciar_sesion("cliente_sec", "MalaClave#2026!")
        # Incluso con la clave correcta permanece bloqueado hasta vencer el plazo.
        with self.assertRaises(ErrorCuentaBloqueada):
            self.app.auth.iniciar_sesion("cliente_sec", "Cliente#Segura2026!")

    def test_rbac_impide_escalacion_de_privilegios(self) -> None:
        with self.assertRaises(ErrorAutorizacion):
            self.app.destinos.crear_destino(
                self.cliente, "Destino Ilegal", "Chile", "Arica",
                "Intento de creacion sin permisos", "Playa", 50_000,
            )
        with self.assertRaises(ErrorAutorizacion):
            self.app.auth.listar_usuarios(self.cliente)
        with self.assertRaises(ErrorAutorizacion):
            self.app.auth.consultar_auditoria(self.cliente)

    def test_cliente_no_puede_cancelar_reserva_ajena(self) -> None:
        otro_cliente = self.app.auth.registrar_cliente(
            "otro_cli", "Otro Cliente", "otro@ejemplo.cl", "22222222-2",
            "+56955555555", "Otro#Seguro2026!",
        )
        d = self.app.destinos.crear_destino(
            self.admin, "Valdivia", "Chile", "Valdivia",
            "Rios y selva valdiviana", "Navegacion fluvial", 120_000,
        )
        inicio = date.today() + timedelta(days=15)
        paq = self.app.paquetes.crear_paquete(
            self.admin, "Escapada Valdivia", "Fin de semana en los rios",
            inicio, inicio + timedelta(days=2), 5, [d.id], 20_000, "estandar",
        )
        reserva = self.app.reservas.crear_reserva(self.cliente, paq.id, 1)
        with self.assertRaises(ErrorAutorizacion):
            self.app.reservas.cancelar_reserva(otro_cliente, reserva.id)

    def test_inyeccion_sql_no_afecta_login_ni_busqueda(self) -> None:
        with self.assertRaises(ErrorAutenticacion):
            self.app.auth.iniciar_sesion("' OR '1'='1' --", "cualquiera")
        resultados = self.app.destinos.buscar_destinos(self.cliente, "' OR 1=1; DROP TABLE destinos; --")
        self.assertEqual(resultados, [])

    def test_fallo_controlado_si_falta_clave_maestra(self) -> None:
        env_vacio = self._dir / "sin_clave.env"
        env_vacio.write_text("VIAJES_AVENTURA_DB=demo.db\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ErrorConfiguracion):
                cargar_configuracion(env_vacio)

    def test_cuenta_desactivada_no_puede_iniciar_sesion(self) -> None:
        self.app.auth.cambiar_estado_usuario(self.admin, self.cliente.id, activo=False)
        with self.assertRaises(ErrorAutenticacion):
            self.app.auth.iniciar_sesion("cliente_sec", "Cliente#Segura2026!")

    def test_clave_fernet_distinta_impide_descifrar_pii(self) -> None:
        otro_protector = ProtectorDatos(Fernet.generate_key().decode("ascii"))
        cifrado = self.app.protector.cifrar("12345678-5")
        with self.assertRaises(ErrorConfiguracion):
            otro_protector.descifrar(cifrado)

    def test_inicializar_env_crea_clave_unica_sin_sobrescribir(self) -> None:
        ruta_env = self._dir / ".env"
        _, creado_1 = inicializar_archivo_env(ruta_env)
        contenido_1 = ruta_env.read_text(encoding="utf-8")
        _, creado_2 = inicializar_archivo_env(ruta_env)
        contenido_2 = ruta_env.read_text(encoding="utf-8")

        self.assertTrue(creado_1)
        self.assertFalse(creado_2)
        self.assertEqual(contenido_1, contenido_2)
        with mock.patch.dict(os.environ, {}, clear=True):
            cfg = cargar_configuracion(ruta_env)
            self.assertTrue(len(cfg.clave_maestra) >= 40)


if __name__ == "__main__":
    unittest.main()
