"""Prueba automatizada que verifica el cumplimiento de la auditoria de seguridad."""

from __future__ import annotations

import unittest

from auditar_seguridad import ejecutar_auditoria


class TestAuditoriaSeguridad(unittest.TestCase):
    def test_auditoria_estatica_e_higiene_sin_hallazgos(self) -> None:
        reporte = ejecutar_auditoria()
        self.assertEqual(
            reporte["total_hallazgos"],
            0,
            msg=f"Hallazgos detectados: {reporte['hallazgos']}",
        )
        self.assertEqual(reporte["estado"], "APROBADO")
        self.assertGreaterEqual(int(reporte["archivos_auditados"]), 15)


if __name__ == "__main__":
    unittest.main()
