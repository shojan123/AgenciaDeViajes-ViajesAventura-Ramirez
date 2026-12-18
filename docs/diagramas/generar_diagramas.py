"""Generador reproducible de diagramas BPMN 2.0, UML y Modelo Relacional.

Produce PNG (300 DPI) y SVG nitidos respetando la notacion oficial de TI3021.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

SALIDA = Path(__file__).resolve().parent

# Paleta sobria consistente con la notacion de referencia de TI3021
COLOR_AZUL_CLARO = "#E8F0FE"
COLOR_AZUL_BORDE = "#2C3E50"
COLOR_VERDE_INICIO = "#D5F0D5"
COLOR_ROJO_FIN = "#F7C6C6"
COLOR_AMARILLO_GW = "#FDE6A8"
COLOR_GRIS_LANE = "#F8FAFC"
COLOR_TEXTO = "#111827"
COLOR_ACENTO = "#1D4ED8"


def _guardar(fig: plt.Figure, nombre: str) -> None:
    fig.savefig(SALIDA / f"{nombre}.png", dpi=240, bbox_inches="tight", facecolor="white")
    fig.savefig(SALIDA / f"{nombre}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _caja_bpmn(ax: plt.Axes, x: float, y: float, w: float, h: float, texto: str, fontsize: float = 9.2) -> None:
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w,
        h,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor=COLOR_AZUL_CLARO,
        edgecolor=COLOR_AZUL_BORDE,
        linewidth=1.3,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(x, y, texto, ha="center", va="center", fontsize=fontsize, color=COLOR_TEXTO, zorder=4)


def _evento_inicio(ax: plt.Axes, x: float, y: float, etiqueta: str = "Inicio") -> None:
    c = Circle((x, y), 0.30, facecolor=COLOR_VERDE_INICIO, edgecolor="#1F5F2B", linewidth=1.6, zorder=3)
    ax.add_patch(c)
    ax.text(x, y - 0.52, etiqueta, ha="center", va="top", fontsize=8.5, color=COLOR_TEXTO, zorder=4)


def _evento_fin(ax: plt.Axes, x: float, y: float, etiqueta: str = "Fin") -> None:
    c = Circle((x, y), 0.30, facecolor=COLOR_ROJO_FIN, edgecolor="#8B1E1E", linewidth=3.0, zorder=3)
    ax.add_patch(c)
    ax.text(x, y - 0.52, etiqueta, ha="center", va="top", fontsize=8.5, color=COLOR_TEXTO, zorder=4)


def _rombo_xor(ax: plt.Axes, x: float, y: float, pregunta: str, radio: float = 0.44, pos_texto: str = "top") -> None:
    pts = [(x, y + radio), (x + radio, y), (x, y - radio), (x - radio, y)]
    poly = Polygon(pts, closed=True, facecolor=COLOR_AMARILLO_GW, edgecolor=COLOR_AZUL_BORDE, linewidth=1.4, zorder=3)
    ax.add_patch(poly)
    ax.text(x, y, "X", ha="center", va="center", fontsize=11, fontweight="bold", color=COLOR_AZUL_BORDE, zorder=4)
    if pos_texto == "top":
        ax.text(x, y + radio + 0.14, pregunta, ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=COLOR_TEXTO, zorder=4)
    else:
        ax.text(x, y - radio - 0.14, pregunta, ha="center", va="top", fontsize=8.4, fontweight="bold", color=COLOR_TEXTO, zorder=4)


def _flecha(ax: plt.Axes, puntos: list[tuple[float, float]], etiqueta: str = "", pos_etiqueta: tuple[float, float] | None = None) -> None:
    for i in range(len(puntos) - 2):
        ax.plot([puntos[i][0], puntos[i + 1][0]], [puntos[i][1], puntos[i + 1][1]], color=COLOR_AZUL_BORDE, linewidth=1.3, zorder=2)
    x0, y0 = puntos[-2]
    x1, y1 = puntos[-1]
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>", color=COLOR_AZUL_BORDE, lw=1.3, mutation_scale=13),
        zorder=2,
    )
    if etiqueta and pos_etiqueta:
        ax.text(pos_etiqueta[0], pos_etiqueta[1], etiqueta, fontsize=8.5, fontweight="bold", color=COLOR_TEXTO, ha="center", va="center", zorder=5,
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85))


def generar_bpmn_reserva() -> None:
    fig, ax = plt.subplots(figsize=(16.5, 7.2))
    ax.set_xlim(0, 17.6)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    ax.text(8.8, 7.35, "Diagrama BPMN 2.0: Proceso de Autenticacion y Reserva de Paquete Turistico",
            ha="center", va="center", fontsize=13, fontweight="bold", color=COLOR_TEXTO)

    # Pool y Swimlanes (3 carriles horizontales)
    lanes = [
        (4.8, 2.2, "Cliente"),
        (2.1, 2.7, "Sistema\nViajes Aventura"),
        (0.2, 1.9, "Base de Datos\nSQLite"),
    ]
    for y0, h, titulo in lanes:
        ax.add_patch(Rectangle((0.2, y0), 17.2, h, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.4, zorder=1))
        ax.add_patch(Rectangle((0.2, y0), 1.35, h, facecolor=COLOR_GRIS_LANE, edgecolor=COLOR_AZUL_BORDE, linewidth=1.4, zorder=1))
        ax.text(0.87, y0 + h / 2, titulo, ha="center", va="center", rotation=90, fontsize=9.8, fontweight="bold", color=COLOR_TEXTO, zorder=2)

    # Carril Cliente (y = 5.9)
    _evento_inicio(ax, 2.2, 5.9, "Inicio")
    _caja_bpmn(ax, 4.15, 5.9, 2.3, 0.95, "Ingresar credenciales\n(o registrarse)")
    _caja_bpmn(ax, 8.75, 5.9, 2.4, 0.95, "Consultar paquetes\ndisponibles y cotizar")
    _caja_bpmn(ax, 11.75, 5.9, 2.2, 0.95, "Confirmar reserva\n(paquete y personas)")
    _caja_bpmn(ax, 14.75, 5.9, 2.0, 0.95, "Recibir codigo\nde reserva")
    _evento_fin(ax, 16.65, 5.9, "Fin OK")

    # Carril Sistema (y = 3.65 y ramas rechazo y = 2.68)
    _caja_bpmn(ax, 4.15, 3.65, 2.4, 0.95, "Validar usuario y\nverificar Argon2id\n(+ control bloqueo)")
    _rombo_xor(ax, 6.45, 3.65, "¿Acceso\nvalido?", radio=0.44, pos_texto="top")
    _caja_bpmn(ax, 6.45, 2.62, 2.35, 0.72, "Registrar intento fallido\ne informar rechazo", fontsize=8.3)
    _evento_fin(ax, 8.50, 2.62, "Fin Rechazo")

    _caja_bpmn(ax, 10.60, 3.65, 2.3, 0.95, "Calcular costo total\n(PoliticaPrecio) y\nverificar cupos")
    _rombo_xor(ax, 12.85, 3.65, "¿Cupos\ndisponibles?", radio=0.44, pos_texto="top")
    _caja_bpmn(ax, 15.10, 3.65, 2.05, 0.85, "Informar falta de cupos\nsin modificar BD", fontsize=8.3)
    _evento_fin(ax, 16.75, 3.65, "Fin")

    # Carril Base de Datos (y = 1.15)
    _caja_bpmn(ax, 4.15, 1.15, 2.55, 0.9, "Consultar usuario\n(indice ciego HMAC)\ny registrar auditoria")
    _caja_bpmn(ax, 12.85, 1.15, 3.4, 0.95, "Transaccion atomica SQL:\nDescontar cupos + INSERT reserva\n+ registrar auditoria")

    # Flujos
    _flecha(ax, [(2.50, 5.9), (3.00, 5.9)])
    _flecha(ax, [(4.15, 5.42), (4.15, 4.13)])
    _flecha(ax, [(3.75, 3.17), (3.75, 1.60)])
    _flecha(ax, [(4.55, 1.60), (4.55, 3.17)])
    _flecha(ax, [(5.35, 3.65), (6.01, 3.65)])

    # Acceso valido -> Si / No
    _flecha(ax, [(6.45, 3.21), (6.45, 2.98)], "No", (6.72, 3.10))
    _flecha(ax, [(7.63, 2.62), (8.20, 2.62)])
    _flecha(ax, [(6.89, 3.65), (7.30, 3.65), (7.30, 5.9), (7.55, 5.9)], "Si", (7.12, 4.55))

    # Consulta -> Reserva -> Verificacion
    _flecha(ax, [(9.95, 5.9), (10.65, 5.9)])
    _flecha(ax, [(11.75, 5.42), (11.75, 4.60), (10.60, 4.60), (10.60, 4.13)])
    _flecha(ax, [(11.75, 3.65), (12.41, 3.65)])

    # Cupos disponibles -> Si / No (sin cruces)
    _flecha(ax, [(13.29, 3.65), (14.07, 3.65)], "No", (13.68, 3.88))
    _flecha(ax, [(16.13, 3.65), (16.45, 3.65)])
    _flecha(ax, [(12.85, 3.21), (12.85, 1.63)], "Si", (13.10, 2.45))

    # BD -> Confirmacion Cliente (ruta limpia sin cruzar cajas) -> Fin OK
    _flecha(ax, [(14.55, 1.15), (15.10, 1.15), (15.10, 2.55), (13.75, 2.55), (13.75, 5.15), (14.75, 5.15), (14.75, 5.42)])
    _flecha(ax, [(15.75, 5.9), (16.35, 5.9)])

    _guardar(fig, "bpmn_reserva")


def generar_bpmn_gestion_paquetes() -> None:
    fig, ax = plt.subplots(figsize=(16.5, 6.9))
    ax.set_xlim(0, 17.4)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    ax.text(8.7, 6.95, "Diagrama BPMN 2.0: Proceso de Gestion de Destinos y Paquetes Turisticos",
            ha="center", va="center", fontsize=13, fontweight="bold", color=COLOR_TEXTO)

    lanes = [
        (4.55, 2.05, "Administrador"),
        (2.00, 2.55, "Sistema\nViajes Aventura"),
        (0.20, 1.80, "Base de Datos\nSQLite"),
    ]
    for y0, h, titulo in lanes:
        ax.add_patch(Rectangle((0.2, y0), 17.0, h, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.4, zorder=1))
        ax.add_patch(Rectangle((0.2, y0), 1.35, h, facecolor=COLOR_GRIS_LANE, edgecolor=COLOR_AZUL_BORDE, linewidth=1.4, zorder=1))
        ax.text(0.87, y0 + h / 2, titulo, ha="center", va="center", rotation=90, fontsize=9.8, fontweight="bold", color=COLOR_TEXTO, zorder=2)

    # Carril Administrador (y = 5.55)
    _evento_inicio(ax, 2.2, 5.55, "Inicio")
    _caja_bpmn(ax, 4.15, 5.55, 2.25, 0.9, "Autenticarse y abrir\npanel de gestion")
    _caja_bpmn(ax, 7.65, 5.55, 2.35, 0.9, "Registrar / actualizar\ndestinos disponibles")
    _caja_bpmn(ax, 10.65, 5.55, 2.5, 0.95, "Definir paquete:\ndestinos, fechas, cupos\ny politica de precio")
    _caja_bpmn(ax, 14.65, 5.55, 2.0, 0.85, "Publicar paquete\nen catalogo")
    _evento_fin(ax, 16.55, 5.55, "Fin")

    # Carril Sistema (y = 3.45)
    _caja_bpmn(ax, 4.15, 3.45, 2.25, 0.9, "Verificar sesion y\npermiso RBAC\n(paquetes.gestionar)")
    _rombo_xor(ax, 6.20, 3.45, "¿Permiso\nvalido?", radio=0.42, pos_texto="top")
    _caja_bpmn(ax, 6.20, 2.42, 2.05, 0.65, "Denegar acceso\ny auditar evento", fontsize=8.3)
    _evento_fin(ax, 8.00, 2.42, "Fin")

    _caja_bpmn(ax, 10.65, 3.45, 2.55, 0.95, "Validar fechas, cupos,\ndestinos y calcular\ncosto base unitario")
    _rombo_xor(ax, 12.90, 3.45, "¿Datos\nvalidos?", radio=0.42, pos_texto="top")
    _caja_bpmn(ax, 15.05, 3.45, 1.95, 0.80, "Informar error\nde validacion", fontsize=8.3)
    _evento_fin(ax, 16.65, 3.45, "Fin")

    # Carril BD (y = 1.10)
    _caja_bpmn(ax, 8.40, 1.10, 2.5, 0.85, "Persistir destinos\n(SQL parametrizado)")
    _caja_bpmn(ax, 12.90, 1.10, 3.3, 0.9, "Guardar paquete +\npaquete_destinos (N:M)\n+ auditoria_seguridad")

    # Flujos
    _flecha(ax, [(2.50, 5.55), (3.02, 5.55)])
    _flecha(ax, [(4.15, 5.10), (4.15, 3.90)])
    _flecha(ax, [(5.28, 3.45), (5.78, 3.45)])
    _flecha(ax, [(6.20, 3.03), (6.20, 2.75)], "No", (6.45, 2.90))
    _flecha(ax, [(7.23, 2.42), (7.70, 2.42)])
    _flecha(ax, [(6.62, 3.45), (6.95, 3.45), (6.95, 4.70), (7.65, 4.70), (7.65, 5.10)], "Si", (6.82, 4.20))

    # Destino -> BD -> Paquete
    _flecha(ax, [(8.40, 5.10), (8.40, 1.53)])
    _flecha(ax, [(8.83, 5.55), (9.40, 5.55)])
    _flecha(ax, [(10.65, 5.07), (10.65, 3.93)])
    _flecha(ax, [(11.93, 3.45), (12.48, 3.45)])

    # Datos validos -> Si / No (sin cruces)
    _flecha(ax, [(13.32, 3.45), (14.07, 3.45)], "No", (13.68, 3.68))
    _flecha(ax, [(16.03, 3.45), (16.35, 3.45)])
    _flecha(ax, [(12.90, 3.03), (12.90, 1.55)], "Si", (13.15, 2.28))

    # BD -> Publicar -> Fin (ruta limpia sin cruzar cajas)
    _flecha(ax, [(14.55, 1.10), (15.10, 1.10), (15.10, 2.40), (13.78, 2.40), (13.78, 4.88), (14.65, 4.88), (14.65, 5.12)])
    _flecha(ax, [(15.65, 5.55), (16.25, 5.55)])

    _guardar(fig, "bpmn_gestion_paquetes")


def _dibujar_actor(ax: plt.Axes, x: float, y: float, nombre: str) -> None:
    ax.add_patch(Circle((x, y + 0.55), 0.22, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.6, zorder=3))
    ax.plot([x, x], [y + 0.33, y - 0.18], color=COLOR_AZUL_BORDE, linewidth=1.6, zorder=3)
    ax.plot([x - 0.32, x + 0.32], [y + 0.14, y + 0.14], color=COLOR_AZUL_BORDE, linewidth=1.6, zorder=3)
    ax.plot([x, x - 0.26], [y - 0.18, y - 0.62], color=COLOR_AZUL_BORDE, linewidth=1.6, zorder=3)
    ax.plot([x, x + 0.26], [y - 0.18, y - 0.62], color=COLOR_AZUL_BORDE, linewidth=1.6, zorder=3)
    ax.text(x, y - 0.85, nombre, ha="center", va="top", fontsize=10.5, fontweight="bold", color=COLOR_TEXTO)


def _caso_uso(ax: plt.Axes, x: float, y: float, w: float, h: float, texto: str) -> None:
    el = Ellipse((x, y), w, h, facecolor=COLOR_AZUL_CLARO, edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3)
    ax.add_patch(el)
    ax.text(x, y, texto, ha="center", va="center", fontsize=8.8, color=COLOR_TEXTO, zorder=4)


def generar_casos_de_uso() -> None:
    fig, ax = plt.subplots(figsize=(14.0, 9.2))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 10.2)
    ax.axis("off")

    ax.text(7.25, 9.85, "Diagrama de Casos de Uso UML: Sistema Viajes Aventura",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=COLOR_TEXTO)

    # Limite del sistema
    ax.add_patch(Rectangle((2.8, 0.4), 8.9, 9.0, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.6, zorder=1))
    ax.text(7.25, 9.10, "Sistema Viajes Aventura", ha="center", va="center", fontsize=11.5, fontweight="bold", color=COLOR_TEXTO)

    # Actores
    _dibujar_actor(ax, 1.15, 5.2, "Cliente")
    _dibujar_actor(ax, 13.35, 5.2, "Administrador")

    # Caso de uso compartido arriba centrado (evita cruces de lineas)
    uc_compartido = (7.25, 8.35, 4.1, 0.78, "CU-02: Iniciar sesion / Cambiar clave")
    _caso_uso(ax, *uc_compartido)

    # Casos de uso (columna Cliente izquierda y Administrador/soporte derecha)
    ucs_izq = [
        (5.25, 7.25, 3.6, 0.76, "CU-01: Registrarse como cliente"),
        (5.25, 6.15, 3.6, 0.76, "CU-03: Consultar destinos y paquetes"),
        (5.25, 5.05, 3.6, 0.76, "CU-04: Cotizar paquete turistico"),
        (5.25, 3.95, 3.6, 0.76, "CU-05: Realizar reserva de paquete"),
        (5.25, 2.85, 3.6, 0.76, "CU-06: Consultar historial de reservas"),
        (5.25, 1.75, 3.6, 0.76, "CU-07: Cancelar reserva propia"),
    ]
    ucs_der = [
        (9.55, 7.10, 3.4, 0.76, "CU-08: Gestionar destinos (CRUD)"),
        (9.55, 5.90, 3.4, 0.76, "CU-09: Gestionar paquetes (CRUD)"),
        (9.55, 4.70, 3.4, 0.76, "CU-10: Calcular costo y politica"),
        (9.55, 3.50, 3.4, 0.76, "CU-11: Validar acceso y cupos"),
        (9.55, 2.30, 3.4, 0.76, "CU-12: Ver/cancelar reservas globales"),
        (9.55, 1.15, 3.4, 0.76, "CU-13: Gestionar usuarios y auditoria"),
    ]
    for x, y, w, h, txt in ucs_izq + ucs_der:
        _caso_uso(ax, x, y, w, h, txt)

    # Asociaciones Cliente (incluyendo CU-02 compartido arriba)
    ax.plot([1.48, 7.25 - 2.05], [5.34, 8.35], color=COLOR_AZUL_BORDE, linewidth=1.2, zorder=2)
    for x, y, w, _, _ in ucs_izq:
        ax.plot([1.48, x - w / 2], [5.34, y], color=COLOR_AZUL_BORDE, linewidth=1.2, zorder=2)

    # Asociaciones Administrador (incluyendo CU-02 compartido arriba sin cruces)
    ax.plot([13.02, 7.25 + 2.05], [5.34, 8.35], color=COLOR_AZUL_BORDE, linewidth=1.2, zorder=2)
    for x, y, w, _, txt in ucs_der:
        if "CU-10" in txt or "CU-11" in txt:
            continue
        ax.plot([13.02, x + w / 2], [5.34, y], color=COLOR_AZUL_BORDE, linewidth=1.2, zorder=2)

    # Relaciones <<include>>
    includes = [
        ((7.05, 5.05), (7.85, 4.75), "<<include>>", (7.45, 5.18)),
        ((7.05, 3.95), (7.85, 3.55), "<<include>>", (7.45, 4.02)),
        ((9.55, 5.52), (9.55, 5.08), "<<include>>", (10.22, 5.30)),
    ]
    for p0, p1, lbl, lp in includes:
        ax.annotate(
            "",
            xy=p1,
            xytext=p0,
            arrowprops=dict(arrowstyle="->", linestyle="--", color=COLOR_ACENTO, lw=1.2, mutation_scale=12),
            zorder=4,
        )
        ax.text(lp[0], lp[1], lbl, fontsize=7.8, color=COLOR_ACENTO, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.08", facecolor="white", edgecolor="none", alpha=0.85))

    _guardar(fig, "casos_de_uso")


def _caja_clase(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    titulo: str,
    atributos: list[str],
    metodos: list[str],
    estereotipo: str = "",
) -> dict[str, tuple[float, float]]:
    h_head = 0.68 if estereotipo else 0.46
    h_attr = max(0.35, 0.25 * len(atributos) + 0.16)
    h_meth = max(0.35, 0.25 * len(metodos) + 0.16)
    h_tot = h_head + h_attr + h_meth

    # Header
    ax.add_patch(Rectangle((x, y - h_head), w, h_head, facecolor=COLOR_AZUL_CLARO, edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3))
    if estereotipo:
        ax.text(x + w / 2, y - 0.20, f"<<{estereotipo}>>", ha="center", va="center", fontsize=8.0, style="italic", color=COLOR_AZUL_BORDE, zorder=4)
        ax.text(x + w / 2, y - 0.47, titulo, ha="center", va="center", fontsize=9.8, fontweight="bold", color=COLOR_TEXTO, zorder=4)
    else:
        ax.text(x + w / 2, y - h_head / 2, titulo, ha="center", va="center", fontsize=9.8, fontweight="bold", color=COLOR_TEXTO, zorder=4)

    # Atributos
    y_attr = y - h_head - h_attr
    ax.add_patch(Rectangle((x, y_attr), w, h_attr, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3))
    for i, attr in enumerate(atributos):
        ax.text(x + 0.10, y - h_head - 0.18 - i * 0.25, attr, ha="left", va="center", fontsize=8.0, color=COLOR_TEXTO, zorder=4, family="monospace")

    # Metodos
    y_meth = y_attr - h_meth
    ax.add_patch(Rectangle((x, y_meth), w, h_meth, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3))
    for i, met in enumerate(metodos):
        ax.text(x + 0.10, y_attr - 0.18 - i * 0.25, met, ha="left", va="center", fontsize=8.0, color=COLOR_TEXTO, zorder=4, family="monospace")

    return {
        "top": (x + w / 2, y),
        "bottom": (x + w / 2, y_meth),
        "left": (x, y - h_tot / 2),
        "right": (x + w, y - h_tot / 2),
        "y_bottom": (x, y_meth),
    }


def _herencia(ax: plt.Axes, origen: tuple[float, float], destino: tuple[float, float], etiqueta: str = "") -> None:
    ax.annotate(
        "",
        xy=destino,
        xytext=origen,
        arrowprops=dict(arrowstyle="-|>,head_length=0.75,head_width=0.45", facecolor="white", edgecolor=COLOR_AZUL_BORDE, lw=1.3),
        zorder=2,
    )
    if etiqueta:
        mx, my = (origen[0] + destino[0]) / 2, (origen[1] + destino[1]) / 2
        ax.text(mx + 0.12, my, etiqueta, fontsize=8.0, style="italic", color=COLOR_AZUL_BORDE, ha="left", va="center")


def generar_diagrama_clases() -> None:
    fig, ax = plt.subplots(figsize=(16.5, 11.2))
    ax.set_xlim(0, 17.2)
    ax.set_ylim(0, 11.8)
    ax.axis("off")

    ax.text(8.6, 11.45, "Diagrama de Clases UML: Sistema Viajes Aventura (Arquitectura POO)",
            ha="center", va="center", fontsize=14, fontweight="bold", color=COLOR_TEXTO)

    # 1. Jerarquia Usuario (izquierda)
    c_usuario = _caja_clase(
        ax, 0.4, 10.9, 4.3, "Usuario",
        [
            "- id: int | None",
            "- nombre_usuario: str",
            "- nombre_completo: str",
            "- correo: str",
            "- rut: str",
            "- telefono: str",
            "- activo: bool",
        ],
        [
            "+ puede_ejecutar(permiso): bool",
            "+ obtener_permisos(): frozenset*",
            "+ mostrar_resumen(): str*",
        ],
        estereotipo="abstract",
    )

    c_admin = _caja_clase(
        ax, 0.3, 6.45, 2.35, "Administrador",
        ["- area_gestion: str"],
        ["+ obtener_permisos()", "+ mostrar_resumen()"],
    )

    c_cliente = _caja_clase(
        ax, 2.95, 6.45, 2.55, "Cliente",
        ["- categoria_viajero: str"],
        ["+ obtener_permisos()", "+ mostrar_resumen()"],
    )

    # 2. Reserva (centro inferior-medio)
    c_reserva = _caja_clase(
        ax, 6.25, 6.95, 3.65, "Reserva",
        [
            "- id: int | None",
            "- codigo: str",
            "- cliente_id: int",
            "- paquete_id: int",
            "- cantidad_personas: int",
            "- precio_unitario: int",
            "- precio_total: int",
            "- estado: str",
        ],
        [
            "+ esta_activa(): bool",
            "+ cancelar(): None",
        ],
    )

    # 3. PaqueteTuristico (derecha superior)
    c_paquete = _caja_clase(
        ax, 10.75, 10.9, 4.25, "PaqueteTuristico",
        [
            "- id: int | None",
            "- nombre: str",
            "- fecha_inicio: date",
            "- fecha_fin: date",
            "- cupos_totales: int",
            "- cupos_disponibles: int",
            "- margen_agencia: int",
            "- destinos: tuple[Destino]",
        ],
        [
            "+ duracion_dias(): int",
            "+ costo_destinos(): int",
            "+ costo_por_persona(): int",
            "+ calcular_precio_total(n): int",
            "+ tiene_disponibilidad(n): bool",
        ],
    )

    # 4. Destino (centro superior)
    c_destino = _caja_clase(
        ax, 5.75, 10.9, 3.85, "Destino",
        [
            "- id: int | None",
            "- nombre: str",
            "- pais: str",
            "- ciudad: str",
            "- actividades: str",
            "- costo_base: int",
            "- activo: bool",
        ],
        [
            "+ costo_base (property)",
        ],
    )

    # 5. Jerarquia PoliticaPrecio (derecha inferior)
    c_politica = _caja_clase(
        ax, 11.05, 5.35, 3.85, "PoliticaPrecio",
        [],
        [
            "+ codigo: str*",
            "+ descripcion: str*",
            "+ calcular_total(c, n): int*",
        ],
        estereotipo="abstract",
    )

    c_estandar = _caja_clase(
        ax, 9.55, 2.25, 2.25, "PrecioEstandar",
        [],
        ["+ calcular_total()"],
    )
    c_alta = _caja_clase(
        ax, 12.05, 2.25, 2.55, "PrecioTemporadaAlta",
        ["+ RECARGO = 15%"],
        ["+ calcular_total()"],
    )
    c_grupo = _caja_clase(
        ax, 14.80, 2.25, 2.20, "PrecioGrupo",
        ["+ DESC = 10% (>=4)"],
        ["+ calcular_total()"],
    )

    # 6. Infraestructura y Persistencia (inferior izquierda)
    c_seg = _caja_clase(
        ax, 0.3, 3.25, 3.85, "ProtectorDatos",
        ["- _fernet: Fernet", "- _clave_indice: bytes"],
        [
            "+ generar_hash_contrasena()",
            "+ verificar_contrasena()",
            "+ cifrar() / descifrar()",
            "+ indice_ciego(): str",
        ],
    )
    c_repo = _caja_clase(
        ax, 5.25, 2.85, 3.75, "RepositorioBase<T>",
        ["# _gestor: GestorConexion"],
        [
            "+ obtener_por_id(id)*",
            "+ listar_todos()*",
            "+ eliminar(id)*",
        ],
        estereotipo="abstract",
    )

    # Relaciones de herencia Usuario
    ax.plot([c_admin["top"][0], c_admin["top"][0], 2.55], [c_admin["top"][1], 7.05, 7.05], color=COLOR_AZUL_BORDE, lw=1.3)
    ax.plot([c_cliente["top"][0], c_cliente["top"][0], 2.55], [c_cliente["top"][1], 7.05, 7.05], color=COLOR_AZUL_BORDE, lw=1.3)
    _herencia(ax, (2.55, 7.05), c_usuario["bottom"], "herencia")

    # Asociacion Cliente 1 --> 0..* Reserva
    ax.annotate(
        "",
        xy=(c_reserva["left"][0], 5.65),
        xytext=(c_cliente["right"][0], 5.65),
        arrowprops=dict(arrowstyle="->", color=COLOR_AZUL_BORDE, lw=1.3, mutation_scale=13),
    )
    ax.text(5.60, 5.83, "1", fontsize=8.3, fontweight="bold")
    ax.text(5.90, 5.83, "0..*", fontsize=8.3, fontweight="bold")
    ax.text(5.88, 5.42, "realiza", fontsize=8.0, style="italic", ha="center", color=COLOR_AZUL_BORDE)

    # Asociacion Reserva 0..* --> 1 PaqueteTuristico
    ax.plot([c_reserva["right"][0], 10.30, 10.30], [5.85, 5.85, 8.20], color=COLOR_AZUL_BORDE, lw=1.3)
    ax.annotate(
        "",
        xy=(c_paquete["left"][0], 8.20),
        xytext=(10.30, 8.20),
        arrowprops=dict(arrowstyle="->", color=COLOR_AZUL_BORDE, lw=1.3, mutation_scale=13),
    )
    ax.text(9.96, 6.03, "0..*", fontsize=8.3, fontweight="bold")
    ax.text(10.48, 8.38, "1", fontsize=8.3, fontweight="bold")

    # Agregacion PaqueteTuristico <>--- 1..* Destino
    dx, dy = c_paquete["left"][0], 9.45
    diamante = Polygon([(dx, dy), (dx - 0.22, dy + 0.13), (dx - 0.44, dy), (dx - 0.22, dy - 0.13)],
                       closed=True, facecolor="white", edgecolor=COLOR_AZUL_BORDE, lw=1.3, zorder=4)
    ax.add_patch(diamante)
    ax.plot([dx - 0.44, c_destino["right"][0]], [dy, dy], color=COLOR_AZUL_BORDE, lw=1.3)
    ax.text(9.68, 9.65, "1..*", fontsize=8.3, fontweight="bold")
    ax.text(10.22, 9.65, "0..*", fontsize=8.3, fontweight="bold")
    ax.text(10.12, 9.18, "agregacion", fontsize=8.0, style="italic", ha="center", color=COLOR_AZUL_BORDE)

    # Asociacion PaqueteTuristico --> 1 PoliticaPrecio (Strategy)
    ax.annotate(
        "",
        xy=(12.97, c_politica["top"][1]),
        xytext=(12.97, c_paquete["bottom"][1]),
        arrowprops=dict(arrowstyle="->", color=COLOR_AZUL_BORDE, lw=1.3, mutation_scale=13),
    )
    ax.text(13.10, 6.0, "estrategia\n(polimorfismo)", fontsize=8.0, style="italic", color=COLOR_AZUL_BORDE)
    ax.text(12.75, 5.55, "1", fontsize=8.5, fontweight="bold")

    # Herencia PoliticaPrecio
    ax.plot([c_estandar["top"][0], c_estandar["top"][0], 15.90, c_grupo["top"][0]],
            [c_estandar["top"][1], 2.85, 2.85, c_grupo["top"][1]], color=COLOR_AZUL_BORDE, lw=1.3)
    ax.plot([c_alta["top"][0], c_alta["top"][0]], [c_alta["top"][1], 2.85], color=COLOR_AZUL_BORDE, lw=1.3)
    _herencia(ax, (12.97, 2.85), c_politica["bottom"], "herencia")

    # Dependencia Seguridad -> Repositorio
    ax.annotate(
        "",
        xy=(c_seg["right"][0], 2.05),
        xytext=(c_repo["left"][0], 2.05),
        arrowprops=dict(arrowstyle="->", linestyle="--", color=COLOR_ACENTO, lw=1.2, mutation_scale=12),
    )
    ax.text(4.70, 2.28, "<<use>>", fontsize=8.0, color=COLOR_ACENTO, ha="center")

    _guardar(fig, "diagrama_clases")


def _tabla_er(ax: plt.Axes, x: float, y: float, w: float, titulo: str, columnas: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    h_head = 0.48
    h_body = 0.27 * len(columnas) + 0.18
    h_tot = h_head + h_body

    ax.add_patch(Rectangle((x, y - h_head), w, h_head, facecolor=COLOR_AZUL_CLARO, edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3))
    ax.text(x + w / 2, y - h_head / 2, titulo, ha="center", va="center", fontsize=9.8, fontweight="bold", color=COLOR_TEXTO, zorder=4)

    y_bot = y - h_tot
    ax.add_patch(Rectangle((x, y_bot), w, h_body, facecolor="white", edgecolor=COLOR_AZUL_BORDE, linewidth=1.3, zorder=3))
    for i, (col, tag) in enumerate(columnas):
        yc = y - h_head - 0.20 - i * 0.27
        ax.text(x + 0.12, yc, col, ha="left", va="center", fontsize=8.3, color=COLOR_TEXTO, zorder=4, family="monospace")
        if tag:
            ax.text(x + w - 0.12, yc, tag, ha="right", va="center", fontsize=8.0, fontweight="bold", color=COLOR_ACENTO, zorder=4)

    return {
        "top": (x + w / 2, y),
        "bottom": (x + w / 2, y_bot),
        "left": (x, y - h_tot / 2),
        "right": (x + w, y - h_tot / 2),
    }


def generar_modelo_tablas() -> None:
    fig, ax = plt.subplots(figsize=(15.5, 8.8))
    ax.set_xlim(0, 16.0)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    ax.text(8.0, 8.85, "Modelo Relacional de Base de Datos (SQLite 3): Viajes Aventura",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=COLOR_TEXTO)

    t_usr = _tabla_er(
        ax, 0.4, 8.3, 3.85, "usuarios",
        [
            ("id", "PK"),
            ("nombre_usuario", "UQ"),
            ("nombre_completo", "NN"),
            ("rol", "CK"),
            ("correo_indice", "UQ"),
            ("correo_cifrado", "NN"),
            ("rut_cifrado", "NN"),
            ("telefono_cifrado", "NN"),
            ("contrasena_hash", "NN"),
            ("intentos_fallidos", "NN"),
            ("bloqueado_hasta", ""),
            ("activo / creado_en", "NN"),
        ],
    )

    t_res = _tabla_er(
        ax, 5.5, 8.3, 3.7, "reservas",
        [
            ("id", "PK"),
            ("codigo", "UQ"),
            ("cliente_id", "FK"),
            ("paquete_id", "FK"),
            ("cantidad_personas", "CK"),
            ("precio_unitario", "CK"),
            ("precio_total", "CK"),
            ("estado", "CK"),
            ("creada_en", "NN"),
            ("cancelada_en", ""),
        ],
    )

    t_paq = _tabla_er(
        ax, 10.6, 8.3, 4.1, "paquetes",
        [
            ("id", "PK"),
            ("nombre", "UQ"),
            ("descripcion", "NN"),
            ("fecha_inicio", "NN"),
            ("fecha_fin", "CK"),
            ("cupos_totales", "CK"),
            ("cupos_disponibles", "CK"),
            ("margen_agencia", "CK"),
            ("politica_precio", "CK"),
            ("activo / creado_en", "NN"),
        ],
    )

    t_pd = _tabla_er(
        ax, 5.8, 3.3, 3.4, "paquete_destinos",
        [
            ("paquete_id", "PK, FK"),
            ("destino_id", "PK, FK"),
            ("orden", "CK"),
        ],
    )

    t_dest = _tabla_er(
        ax, 10.9, 3.6, 3.8, "destinos",
        [
            ("id", "PK"),
            ("nombre", "UQ"),
            ("pais", "UQ"),
            ("ciudad", "UQ"),
            ("descripcion", "NN"),
            ("actividades", "NN"),
            ("costo_base", "CK"),
            ("activo / creado_en", "NN"),
        ],
    )

    t_aud = _tabla_er(
        ax, 0.4, 3.3, 4.1, "auditoria_seguridad",
        [
            ("id", "PK"),
            ("ocurrido_en", "NN"),
            ("evento", "NN"),
            ("actor", "NN"),
            ("resultado", "CK"),
            ("detalle", "NN"),
        ],
    )

    # usuarios 1 --- N reservas
    ax.plot([t_usr["right"][0], t_res["left"][0]], [6.75, 6.75], color=COLOR_AZUL_BORDE, lw=1.4)
    ax.text(4.42, 6.95, "1", fontsize=9.0, fontweight="bold")
    ax.text(5.28, 6.95, "N", fontsize=9.0, fontweight="bold")

    # reservas N --- 1 paquetes
    ax.plot([t_res["right"][0], t_paq["left"][0]], [6.75, 6.75], color=COLOR_AZUL_BORDE, lw=1.4)
    ax.text(9.38, 6.95, "N", fontsize=9.0, fontweight="bold")
    ax.text(10.38, 6.95, "1", fontsize=9.0, fontweight="bold")

    # paquetes 1 --- N paquete_destinos
    ax.plot([12.65, 12.65, 7.50, 7.50], [t_paq["bottom"][1], 4.25, 4.25, t_pd["top"][1]], color=COLOR_AZUL_BORDE, lw=1.4)
    ax.text(12.82, 4.70, "1", fontsize=9.0, fontweight="bold")
    ax.text(7.68, 3.55, "N", fontsize=9.0, fontweight="bold")

    # paquete_destinos N --- 1 destinos
    ax.plot([t_pd["right"][0], t_dest["left"][0]], [2.60, 2.60], color=COLOR_AZUL_BORDE, lw=1.4)
    ax.text(9.38, 2.80, "N", fontsize=9.0, fontweight="bold")
    ax.text(10.68, 2.80, "1", fontsize=9.0, fontweight="bold")

    # Nota auditoria
    ax.plot([2.35, 2.35], [t_usr["bottom"][1], t_aud["top"][1]], color=COLOR_ACENTO, lw=1.2, linestyle="--")
    ax.text(2.50, 3.95, "traza eventos\n(sin PII)", fontsize=8.0, style="italic", color=COLOR_ACENTO)

    _guardar(fig, "modelo_tablas")


def generar_arquitectura_sistema() -> None:
    fig, ax = plt.subplots(figsize=(15.5, 8.6))
    ax.set_xlim(0, 16.0)
    ax.set_ylim(0, 9.0)
    ax.axis("off")

    ax.text(
        8.0,
        8.65,
        "Arquitectura en 5 Capas y Flujo de Seguridad — Sistema Viajes Aventura",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color=COLOR_TEXTO,
    )

    # 5 capas apiladas a la izquierda (x: 0.4 .. 10.6)
    capas = [
        (
            7.05,
            1.15,
            "#DBEAFE",
            "1. Capa de Presentacion (CLI)",
            "main.py  |  cli/interfaz.py (InterfazConsola, ContenedorAplicacion)",
            "Menus por rol (Admin/Cliente), getpass oculto, formato CLP, errores limpios",
        ),
        (
            5.55,
            1.15,
            "#E0E7FF",
            "2. Capa de Servicios de Aplicacion",
            "auth_service.py  |  destino_service.py  |  paquete_service.py  |  reserva_service.py",
            "Reglas de negocio, RBAC (exigir_permiso), bloqueo fuerza bruta, cotizacion",
        ),
        (
            4.05,
            1.15,
            "#ECFDF5",
            "3. Capa de Dominio (POO)",
            "usuario.py (ABC) | politica_precio.py (ABC) | destino.py | paquete.py | reserva.py | validaciones.py",
            "Encapsulamiento (@property), abstraccion, herencia, polimorfismo y RUT mod-11",
        ),
        (
            2.55,
            1.15,
            "#FEF3C7",
            "4. Capa de Repositorios (Persistencia)",
            "base.py (ABC) | usuario_repo.py | destino_repo.py | paquete_repo.py | reserva_repo.py | auditoria_repo.py",
            "Patron Repository, SQL 100% parametrizado (?), reservas atomicas anti-sobreventa",
        ),
        (
            0.95,
            1.25,
            "#F1F5F9",
            "5. Capa de Infraestructura y Datos",
            "configuracion.py (.env) | seguridad.py (Argon2id+Fernet+HMAC) | conexion.py (WAL+FK) | auditoria.py",
            "SQLite 3 (6 tablas normalizadas: db/schema.sql)  +  logs/seguridad.log  +  .env (fuera de Git)",
        ),
    ]

    for y0, h, bg, titulo, modulos, detalle in capas:
        box = FancyBboxPatch(
            (0.4, y0),
            10.2,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.14",
            facecolor=bg,
            edgecolor=COLOR_AZUL_BORDE,
            linewidth=1.4,
            zorder=2,
        )
        ax.add_patch(box)
        ax.text(0.65, y0 + h - 0.24, titulo, ha="left", va="center", fontsize=10.0, fontweight="bold", color=COLOR_TEXTO, zorder=3)
        ax.text(0.65, y0 + h / 2 - 0.04, modulos, ha="left", va="center", fontsize=7.4, family="monospace", color="#1E3A5F", zorder=3)
        ax.text(0.65, y0 + 0.22, detalle, ha="left", va="center", fontsize=8.3, color="#334155", zorder=3)

    # Flechas verticales entre capas
    for y_top, y_bot in [(7.05, 6.70), (5.55, 5.20), (4.05, 3.70), (2.55, 2.20)]:
        ax.annotate(
            "",
            xy=(5.5, y_bot),
            xytext=(5.5, y_top),
            arrowprops=dict(arrowstyle="-|>", color=COLOR_AZUL_BORDE, lw=1.5, mutation_scale=13),
            zorder=4,
        )

    # Panel derecho: Gobierno Multi-Agente + QA/Seguridad (x: 11.2 .. 15.6)
    ax.add_patch(
        FancyBboxPatch(
            (11.15, 0.95),
            4.55,
            7.25,
            boxstyle="round,pad=0.04,rounding_size=0.16",
            facecolor="#F8FAFC",
            edgecolor=COLOR_ACENTO,
            linewidth=1.5,
            linestyle="--",
            zorder=1,
        )
    )
    ax.text(
        13.42,
        7.90,
        "Gobierno Agil Multi-Agente\n(Liderado por Benjamin Ramirez)",
        ha="center",
        va="center",
        fontsize=9.6,
        fontweight="bold",
        color=COLOR_ACENTO,
        zorder=3,
    )

    bloques_der = [
        (6.45, 0.95, "#DBEAFE", "Lider / Product Owner (Humano)", "Prioriza MoSCoW, valida criterios,\naprueba o descarta cada entregable"),
        (5.15, 0.95, "#E8F0FE", "Agente 1: Analista y Modelado", "RF/RNF, BPMN 2.0, UML, DER\ny matriz de trazabilidad"),
        (3.85, 0.95, "#ECFDF5", "Agente 2: Backend POO y BD", "Entidades POO, SQLite, CRUD,\nservicios atomicos y CLI"),
        (2.55, 0.95, "#FEF3C7", "Agente 3: Seguridad y QA", "Argon2id/Fernet/HMAC, OWASP,\n22 pruebas y auditar_seguridad.py"),
        (1.20, 1.00, "#DCFCE7", "Puerta de Calidad (DoD)", "22/22 unittest OK + 0 hallazgos AST\n+ demo reproducible + bitacora_ia.md"),
    ]
    for y0, h, bg, tit, desc in bloques_der:
        ax.add_patch(
            FancyBboxPatch(
                (11.4, y0),
                4.05,
                h,
                boxstyle="round,pad=0.03,rounding_size=0.12",
                facecolor=bg,
                edgecolor=COLOR_AZUL_BORDE,
                linewidth=1.2,
                zorder=2,
            )
        )
        ax.text(13.42, y0 + h - 0.25, tit, ha="center", va="center", fontsize=8.6, fontweight="bold", color=COLOR_TEXTO, zorder=3)
        ax.text(13.42, y0 + 0.32, desc, ha="center", va="center", fontsize=7.8, color="#334155", zorder=3)

    # Conectores entre paneles
    for y_con in (6.12, 4.62, 3.12, 1.65):
        ax.annotate(
            "",
            xy=(10.65, y_con),
            xytext=(11.35, y_con),
            arrowprops=dict(arrowstyle="<->", linestyle=":", color=COLOR_ACENTO, lw=1.2, mutation_scale=11),
            zorder=4,
        )

    _guardar(fig, "arquitectura_sistema")


def main() -> None:
    generar_bpmn_reserva()
    generar_bpmn_gestion_paquetes()
    generar_casos_de_uso()
    generar_diagrama_clases()
    generar_modelo_tablas()
    generar_arquitectura_sistema()
    print("Diagramas generados exitosamente en:", SALIDA)


if __name__ == "__main__":
    main()
