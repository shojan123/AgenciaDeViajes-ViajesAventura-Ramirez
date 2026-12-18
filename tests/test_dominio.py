"""Pruebas unitarias de la capa de dominio: POO, validaciones y polimorfismo."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from dominio.destino import Destino
from dominio.excepciones import ErrorNegocio, ErrorValidacion
from dominio.paquete import PaqueteTuristico
from dominio.politica_precio import (
    PoliticaPrecio,
    PrecioEstandar,
    PrecioGrupo,
    PrecioTemporadaAlta,
    obtener_politica_precio,
)
from dominio.reserva import Reserva
from dominio.usuario import Administrador, Cliente, Usuario
from dominio.validaciones import validar_contrasena_fuerte, validar_correo, validar_rut


class TestDominioPOO(unittest.TestCase):
    def test_usuario_es_clase_abstracta(self) -> None:
        with self.assertRaises(TypeError):
            Usuario("usr", "Nombre Completo", "a@b.cl", "11111111-1", "+56912345678")  # type: ignore[abstract]

    def test_herencia_y_polimorfismo_de_roles(self) -> None:
        cliente = Cliente("ana.perez", "Ana Perez", "ana@ejemplo.cl", "12345678-5", "+56912345678")
        admin = Administrador("root.va", "Root Admin", "root@va.cl", "11111111-1", "+56999999999")

        self.assertIsInstance(cliente, Usuario)
        self.assertIsInstance(admin, Usuario)
        self.assertTrue(cliente.puede_ejecutar("reservas.crear"))
        self.assertFalse(cliente.puede_ejecutar("destinos.gestionar"))
        self.assertTrue(admin.puede_ejecutar("destinos.gestionar"))
        self.assertIn("Cliente", cliente.mostrar_resumen())
        self.assertIn("Administrador", admin.mostrar_resumen())

    def test_validacion_rut_modulo_11(self) -> None:
        self.assertEqual(validar_rut("12.345.678-5"), "12345678-5")
        self.assertEqual(validar_rut("111111111"), "11111111-1")
        with self.assertRaises(ErrorValidacion):
            validar_rut("12.345.678-9")

    def test_validacion_correo_y_contrasena_fuerte(self) -> None:
        self.assertEqual(validar_correo("  Usuario@Viajes.CL "), "usuario@viajes.cl")
        with self.assertRaises(ErrorValidacion):
            validar_correo("correo-invalido")

        self.assertEqual(validar_contrasena_fuerte("Segura#2026!"), "Segura#2026!")
        for debil in ("corta1!", "sinmayusculas123!", "SINMINUSCULAS123!", "SinSimbolos2026", "Con Espacio#2026"):
            with self.assertRaises(ErrorValidacion):
                validar_contrasena_fuerte(debil)

    def test_encapsulamiento_y_polimorfismo_precios_paquete(self) -> None:
        d1 = Destino("Torres", "Chile", "Natales", "Glaciares australes", "Trekking", 200_000, destino_id=1)
        d2 = Destino("Chiloe", "Chile", "Castro", "Palafitos e iglesias", "Navegacion", 100_000, destino_id=2)

        inicio = date.today() + timedelta(days=10)
        fin = inicio + timedelta(days=4)

        p_estandar = PaqueteTuristico(
            "Ruta Sur", "Viaje completo por el sur", inicio, fin, 10, [d1, d2],
            margen_agencia=50_000, politica_precio=PrecioEstandar()
        )
        p_alta = PaqueteTuristico(
            "Ruta Sur Alta", "Viaje en temporada alta", inicio, fin, 10, [d1, d2],
            margen_agencia=50_000, politica_precio=PrecioTemporadaAlta()
        )
        p_grupo = PaqueteTuristico(
            "Ruta Sur Grupo", "Viaje con descuento grupal", inicio, fin, 10, [d1, d2],
            margen_agencia=50_000, politica_precio=PrecioGrupo()
        )

        self.assertEqual(p_estandar.duracion_dias(), 5)
        self.assertEqual(p_estandar.costo_por_persona(), 350_000)
        self.assertEqual(p_estandar.calcular_precio_total(4), 1_400_000)
        self.assertEqual(p_alta.calcular_precio_total(2), 805_000)  # 700.000 * 1.15
        self.assertEqual(p_grupo.calcular_precio_total(2), 700_000)  # < 4 personas: sin descuento
        self.assertEqual(p_grupo.calcular_precio_total(4), 1_260_000)  # >= 4 personas: -10%
        self.assertIsInstance(p_estandar.destinos, tuple)
        self.assertIsInstance(obtener_politica_precio("grupo"), PoliticaPrecio)

    def test_paquete_rechaza_fechas_invertidas_y_destinos_vacios(self) -> None:
        d1 = Destino("Atacama", "Chile", "San Pedro", "Desierto florido y salar", "Tours", 150_000, destino_id=1)
        hoy = date.today()
        with self.assertRaises(ErrorValidacion):
            PaqueteTuristico("Invalido", "Fechas al reves", hoy + timedelta(days=5), hoy, 5, [d1])
        with self.assertRaises(ErrorValidacion):
            PaqueteTuristico("Sin Destinos", "Sin destinos asociados", hoy, hoy + timedelta(days=2), 5, [])

    def test_reserva_evita_doble_cancelacion(self) -> None:
        r = Reserva("VA-1234ABCD", 1, 1, 2, 100_000, 200_000)
        self.assertTrue(r.esta_activa())
        r.cancelar()
        self.assertFalse(r.esta_activa())
        self.assertIsNotNone(r.cancelada_en)
        with self.assertRaises(ErrorNegocio):
            r.cancelar()


if __name__ == "__main__":
    unittest.main()
