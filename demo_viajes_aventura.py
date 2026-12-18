"""Demostracion integral y reproducible de Viajes Aventura (ES4 - TI3021).

Ejecuta el flujo completo sobre una base de datos temporal sin alterar los
datos productivos: seguridad, CRUD de destinos y paquetes, calculo polimorfico
de precios, reservas atomicas, cancelaciones, RBAC y bloqueo por fuerza bruta.
"""

from __future__ import annotations

from contextlib import closing
import sqlite3
import tempfile
from datetime import date, timedelta
from pathlib import Path

from cryptography.fernet import Fernet

from cli.interfaz import construir_aplicacion, formato_clp
from dominio.excepciones import ErrorAutenticacion, ErrorAutorizacion, ErrorCuentaBloqueada, ErrorNegocio
from infraestructura.configuracion import Configuracion


def ejecutar_demostracion() -> None:
    with tempfile.TemporaryDirectory(prefix="viajes_aventura_demo_") as tmp:
        carpeta = Path(tmp)
        clave = Fernet.generate_key().decode("ascii")
        config = Configuracion(
            clave_maestra=clave,
            ruta_bd=carpeta / "demo.db",
            ruta_log=carpeta / "demo_seguridad.log",
            max_intentos_login=3,
            minutos_bloqueo=15,
        )
        app = construir_aplicacion(config)
        try:
            print("=== 1. Registro seguro de Administrador y Cliente ===")
            admin = app.auth.registrar_administrador(
                nombre_usuario="admin_va",
                nombre_completo="Benjamin Ramirez",
                correo="admin@viajesaventura.cl",
                rut="11111111-1",
                telefono="+56911111111",
                contrasena="Admin#Seguro2026!",
                area_gestion="Direccion General",
            )
            cliente = app.auth.registrar_cliente(
                nombre_usuario="camila.soto",
                nombre_completo="Camila Soto Morales",
                correo="camila.soto@ejemplo.cl",
                rut="12345678-5",
                telefono="+56987654321",
                contrasena="Viaje#Seguro2026!",
                categoria_viajero="Frecuente",
            )
            print(" ", admin.mostrar_resumen())
            print(" ", cliente.mostrar_resumen())

            print("\n=== 2. Verificacion de proteccion en reposo en SQLite ===")
            with closing(sqlite3.connect(config.ruta_bd)) as con:
                fila = con.execute(
                    "SELECT correo_cifrado, rut_cifrado, contrasena_hash FROM usuarios WHERE nombre_usuario = ?",
                    ("camila.soto",),
                ).fetchone()
            assert "camila.soto@ejemplo.cl" not in fila[0]
            assert "12345678-5" not in fila[1]
            assert fila[2].startswith("$argon2id$")
            print("  [OK] Contrasena almacenada con Argon2id:", fila[2][:38] + "...")
            print("  [OK] Correo y RUT cifrados con Fernet (sin texto plano en la BD).")

            print("\n=== 3. CRUD de Destinos (solo Administrador) ===")
            d1 = app.destinos.crear_destino(
                admin, "Torres del Paine", "Chile", "Puerto Natales",
                "Parque nacional patagonico con glaciares y lagos turquesa.",
                "Trekking Base Torres, navegacion Lago Grey", 240_000,
            )
            d2 = app.destinos.crear_destino(
                admin, "San Pedro de Atacama", "Chile", "Antofagasta",
                "Desierto mas arido del mundo con geiseres y salares.",
                "Valle de la Luna, Geiseres del Tatio, observacion astronomica", 190_000,
            )
            d3 = app.destinos.crear_destino(
                admin, "Isla de Chiloe", "Chile", "Castro",
                "Archipielago tradicional con palafitos e iglesias patrimoniales.",
                "Ruta de iglesias, parque nacional, gastronomia local", 130_000,
            )
            d3 = app.destinos.modificar_destino(admin, d3.id, costo_base=140_000)
            print(f"  [OK] {len(app.destinos.listar_destinos(admin))} destinos activos; Chiloe actualizado a {formato_clp(d3.costo_base)}.")

            print("\n=== 4. Paquetes Turisticos y Polimorfismo de Precios ===")
            inicio = date.today() + timedelta(days=20)
            fin = inicio + timedelta(days=6)
            paq_patagonia = app.paquetes.crear_paquete(
                admin,
                nombre="Patagonia y Chiloe Austral",
                descripcion="Circuito combinado por glaciares y archipielago del sur.",
                fecha_inicio=inicio,
                fecha_fin=fin,
                cupos_totales=6,
                destino_ids=[d1.id, d3.id],
                margen_agencia=40_000,
                politica_precio="grupo",
            )
            cot_2 = app.paquetes.cotizar_paquete(cliente, paq_patagonia.id, 2)
            cot_4 = app.paquetes.cotizar_paquete(cliente, paq_patagonia.id, 4)
            print(f"  [OK] Paquete '{paq_patagonia.nombre}' | Unitario: {formato_clp(paq_patagonia.costo_por_persona())}")
            print(f"       2 personas (tarifa base): {formato_clp(int(cot_2['precio_total']))}")
            print(f"       4 personas (descuento grupal -10%): {formato_clp(int(cot_4['precio_total']))}")

            print("\n=== 5. Reservas Atomicas, Historial y Cancelacion ===")
            reserva = app.reservas.crear_reserva(cliente, paq_patagonia.id, 4)
            print(f"  [OK] Reserva confirmada: {reserva.codigo} | Total: {formato_clp(reserva.precio_total)}")
            paq_actualizado = app.paquetes.obtener_paquete(cliente, paq_patagonia.id)
            print(f"  [OK] Cupos restantes en BD: {paq_actualizado.cupos_disponibles}/{paq_actualizado.cupos_totales}")

            try:
                app.reservas.crear_reserva(cliente, paq_patagonia.id, 5)
            except ErrorNegocio as exc:
                print(f"  [OK] Sobreventa bloqueada correctamente: {exc}")

            cancelada = app.reservas.cancelar_reserva(cliente, reserva.id)
            paq_restaurado = app.paquetes.obtener_paquete(cliente, paq_patagonia.id)
            print(f"  [OK] Reserva {cancelada.codigo} cancelada | Cupos restaurados: {paq_restaurado.cupos_disponibles}/{paq_restaurado.cupos_totales}")

            print("\n=== 6. Control de Acceso (RBAC) y Bloqueo por Fuerza Bruta ===")
            try:
                app.destinos.eliminar_destino(cliente, d2.id)
            except ErrorAutorizacion as exc:
                print(f"  [OK] RBAC bloqueo accion administrativa de cliente: {exc}")

            for intento in range(1, 4):
                try:
                    app.auth.iniciar_sesion("camila.soto", f"ClaveIncorrecta#{intento}")
                except ErrorCuentaBloqueada as exc:
                    print(f"  [OK] Bloqueo temporal activado en intento {intento}: {exc}")
                except ErrorAutenticacion:
                    print(f"  [OK] Intento fallido {intento} rechazado sin revelar detalles.")

            eventos = app.auth.consultar_auditoria(admin, limite=5)
            print(f"\n=== 7. Auditoria de Seguridad ({len(eventos)} ultimos eventos) ===")
            for ev in eventos:
                print(f"  [{ev.ocurrido_en}] {ev.evento} | {ev.actor} | {ev.resultado} | {ev.detalle}")
        finally:
            app.cerrar()


if __name__ == "__main__":
    ejecutar_demostracion()
