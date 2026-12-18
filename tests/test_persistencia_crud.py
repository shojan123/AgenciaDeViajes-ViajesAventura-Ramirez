"""Pruebas de integracion de persistencia SQLite y operaciones CRUD completas."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from cryptography.fernet import Fernet

from cli.interfaz import construir_aplicacion
from dominio.excepciones import ErrorNegocio, ErrorNoEncontrado
from infraestructura.configuracion import Configuracion


class TestPersistenciaCRUD(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="va_test_crud_")
        carpeta = Path(self._tmp.name)
        config = Configuracion(
            clave_maestra=Fernet.generate_key().decode("ascii"),
            ruta_bd=carpeta / "crud.db",
            ruta_log=carpeta / "crud.log",
            max_intentos_login=5,
            minutos_bloqueo=15,
        )
        self.app = construir_aplicacion(config)
        self.admin = self.app.auth.registrar_administrador(
            "admin_crud", "Admin CRUD", "admin.crud@va.cl", "11111111-1",
            "+56911111111", "Admin#Crud2026!", "Operaciones",
        )
        self.cliente = self.app.auth.registrar_cliente(
            "viajero1", "Sofia Rojas", "sofia@ejemplo.cl", "12345678-5",
            "+56922222222", "Viajero#Crud2026!",
        )

    def tearDown(self) -> None:
        self.app.cerrar()
        self._tmp.cleanup()

    def test_crud_completo_destinos_y_proteccion_referencial(self) -> None:
        d1 = self.app.destinos.crear_destino(
            self.admin, "Pucon", "Chile", "Pucon",
            "Lago Villarrica y volcan activo", "Canopy, termas", 110_000,
        )
        d2 = self.app.destinos.crear_destino(
            self.admin, "La Serena", "Chile", "La Serena",
            "Playas y Valle del Elqui", "Observatorio, playas", 95_000,
        )
        self.assertEqual(len(self.app.destinos.listar_destinos(self.admin)), 2)

        actualizado = self.app.destinos.modificar_destino(
            self.admin, d1.id, costo_base=125_000, actividades="Canopy, termas, rafting"
        )
        self.assertEqual(actualizado.costo_base, 125_000)

        # Eliminar destino sin paquetes asociados funciona.
        self.app.destinos.eliminar_destino(self.admin, d2.id)
        with self.assertRaises(ErrorNoEncontrado):
            self.app.destinos.obtener_destino(self.admin, d2.id)

        # Asociar d1 a un paquete impide borrarlo fisicamente (integridad referencial).
        ini = date.today() + timedelta(days=10)
        self.app.paquetes.crear_paquete(
            self.admin, "Aventura Pucon", "Escapada termal y volcánica",
            ini, ini + timedelta(days=3), 8, [d1.id], 15_000, "estandar",
        )
        with self.assertRaises(ErrorNegocio):
            self.app.destinos.eliminar_destino(self.admin, d1.id)

    def test_crud_paquetes_disponibilidad_y_calculo_costos(self) -> None:
        d1 = self.app.destinos.crear_destino(
            self.admin, "Puerto Varas", "Chile", "Puerto Varas",
            "Lago Llanquihue y volcan Osorno", "Saltos del Petrohue", 140_000,
        )
        d2 = self.app.destinos.crear_destino(
            self.admin, "Frutillar", "Chile", "Frutillar",
            "Teatro del Lago y tradicion alemana", "Museo, gastronomia", 80_000,
        )
        ini = date.today() + timedelta(days=30)
        paq = self.app.paquetes.crear_paquete(
            self.admin, "Lagos del Sur", "Circuito por la cuenca del Llanquihue",
            ini, ini + timedelta(days=4), 10, [d1.id, d2.id], 30_000, "temporada_alta",
        )
        self.assertEqual(paq.costo_destinos(), 220_000)
        self.assertEqual(paq.costo_por_persona(), 250_000)

        cot = self.app.paquetes.cotizar_paquete(self.cliente, paq.id, 2)
        self.assertEqual(cot["precio_total"], 575_000)  # 250.000 * 2 * 1.15

        disponibles = self.app.paquetes.consultar_disponibilidad(self.cliente, personas=5)
        self.assertEqual(len(disponibles), 1)
        self.assertEqual(disponibles[0].id, paq.id)

        # Modificar paquete
        mod = self.app.paquetes.modificar_paquete(
            self.admin, paq.id, margen_agencia=40_000, politica_precio="grupo"
        )
        self.assertEqual(mod.costo_por_persona(), 260_000)
        self.assertEqual(mod.politica_precio.codigo, "grupo")

        # Eliminar paquete sin reservas funciona
        self.app.paquetes.eliminar_paquete(self.admin, paq.id)
        self.assertEqual(self.app.paquetes.listar_paquetes(self.admin), [])

    def test_reservas_atomicas_historial_sobreventa_y_cancelacion(self) -> None:
        d1 = self.app.destinos.crear_destino(
            self.admin, "Rapa Nui", "Chile", "Hanga Roa",
            "Isla polinesica con moais y playas", "Rano Raraku, Anakena", 350_000,
        )
        ini = date.today() + timedelta(days=25)
        paq = self.app.paquetes.crear_paquete(
            self.admin, "Expedicion Rapa Nui", "Experiencia cultural en Isla de Pascua",
            ini, ini + timedelta(days=5), 4, [d1.id], 50_000, "grupo",
        )

        r1 = self.app.reservas.crear_reserva(self.cliente, paq.id, 3)
        self.assertEqual(r1.estado, "CONFIRMADA")
        self.assertEqual(r1.precio_total, 1_200_000)

        paq_despues = self.app.paquetes.obtener_paquete(self.cliente, paq.id)
        self.assertEqual(paq_despues.cupos_disponibles, 1)

        # Intentar reservar 2 cuando solo queda 1 debe fallar sin alterar la BD
        with self.assertRaises(ErrorNegocio):
            self.app.reservas.crear_reserva(self.cliente, paq.id, 2)

        # Historial del cliente
        historial = self.app.reservas.consultar_historial_propio(self.cliente)
        self.assertEqual(len(historial), 1)
        self.assertEqual(historial[0].codigo, r1.codigo)

        # Cancelar devuelve cupos
        cancelada = self.app.reservas.cancelar_reserva(self.cliente, r1.id)
        self.assertEqual(cancelada.estado, "CANCELADA")
        paq_restaurado = self.app.paquetes.obtener_paquete(self.cliente, paq.id)
        self.assertEqual(paq_restaurado.cupos_disponibles, 4)

    def test_cambio_de_contrasena_y_auditoria(self) -> None:
        self.app.auth.cambiar_contrasena(
            self.cliente, "Viajero#Crud2026!", "NuevaClave#2026!"
        )
        autenticado = self.app.auth.iniciar_sesion("viajero1", "NuevaClave#2026!")
        self.assertEqual(autenticado.id, self.cliente.id)
        eventos = self.app.auth.consultar_auditoria(self.admin, limite=20)
        self.assertTrue(any(ev.evento == "CAMBIO_CLAVE" and ev.resultado == "OK" for ev in eventos))


if __name__ == "__main__":
    unittest.main()
