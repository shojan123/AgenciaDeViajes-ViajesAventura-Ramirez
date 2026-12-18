"""Genera el Informe Tecnico de Viajes Aventura en formatos DOCX y PDF.

Embebe los 5 diagramas PNG en alta resolucion, tablas formateadas y cubre
los 20 criterios de la rubrica integrada de ES4 (TI3021).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DOCS = Path(__file__).resolve().parent
DIAG = DOCS / "diagramas"
SALIDA_DOCX = DOCS / "Informe_Tecnico_Viajes_Aventura_ES4.docx"
SALIDA_PDF = DOCS / "Informe_Tecnico_Viajes_Aventura_ES4.pdf"

# --- Contenido estructurado compartido entre DOCX y PDF ---

TITULO_PROYECTO = 'Sistema de Gestion de Agencia de Viajes "Viajes Aventura"'
SUBTITULO = "Informe Tecnico — Evaluacion Sumativa 4 (ES4 · Unidad 4)"
METADATOS = [
    ("Institucion", "INACAP — Area Academica Tecnologias de Informacion y Ciberseguridad"),
    ("Carrera", "Analista Programador"),
    ("Asignatura", "Programacion Orientada a Objetos Seguro (TI3021)"),
    ("Unidad / Ponderacion", "Unidad 4: Unidad Integradora de la Competencia (30%)"),
    ("Estudiante", "Benjamin Ramirez (modalidad de trabajo individual)"),
    ("Fecha de entrega", "18 de diciembre de 2026"),
]

RESUMEN_EJECUTIVO = (
    'El presente informe tecnico documenta el ciclo completo de ingenieria de software '
    'desarrollado para la empresa emprendedora "Viajes Aventura": levantamiento y '
    'priorizacion de requerimientos funcionales y no funcionales, modelado de procesos '
    '(BPMN 2.0), casos de uso, diagrama de clases UML y modelo relacional, planificacion '
    'agil en cuatro sprints, implementacion orientada a objetos en Python 3 con '
    'persistencia SQLite 3 y controles avanzados de seguridad con librerias oficiales '
    '(cryptography y python-dotenv). La solucion cuenta con 22 pruebas automatizadas '
    'aprobadas, demostracion integral reproducible y auditoria estatica AST con cero '
    'hallazgos de seguridad en 29 archivos analizados.'
)

TABLA_RF = [
    ["ID", "Nombre", "Modulo", "Prio.", "Actor", "Descripcion y Criterio de Aceptacion"],
    ["RF-01", "Registrar destino", "Destinos", "Must", "Admin", "Registrar nombre, pais, ciudad, descripcion, actividades y costo base (>0). Rechaza duplicados."],
    ["RF-02", "Modificar destino", "Destinos", "Must", "Admin", "Actualizar atributos de un destino existente manteniendo validaciones e ID."],
    ["RF-03", "Eliminar destino", "Destinos", "Must", "Admin", "Eliminar destino solo si no esta vinculado a paquetes; informa error controlado en caso contrario."],
    ["RF-04", "Listar y buscar destinos", "Destinos", "Must", "Admin / Cliente", "Listar destinos activos y buscar por texto usando SQL parametrizado."],
    ["RF-05", "Crear paquete multidestino", "Paquetes", "Must", "Admin", "Combinar 1..N destinos activos con fechas (fin >= inicio), cupos, margen y politica de precio."],
    ["RF-06", "Modificar / eliminar paquete", "Paquetes", "Must", "Admin", "Actualizar sin reducir cupos bajo los ya reservados; impedir borrado si posee reservas."],
    ["RF-07", "Consultar disponibilidad", "Paquetes", "Must", "Admin / Cliente", "Filtrar paquetes activos con cupos >= personas y fechas vigentes o rango consultado."],
    ["RF-08", "Calcular costos del paquete", "Paquetes", "Must", "Admin / Cliente", "Sumar costos de destinos + margen y aplicar polimorficamente PoliticaPrecio (estandar, +15% alta, -10% grupo >=4)."],
    ["RF-09", "Registro y autenticacion", "Reservas / Seg.", "Must", "Cliente / Admin", "Permitir alta de clientes y login por usuario o correo con verificacion Argon2id."],
    ["RF-10", "Realizar reserva atomica", "Reservas", "Must", "Cliente", "Confirmar reserva descontando cupos y creando codigo VA-XXXXXXXX en una sola transaccion."],
    ["RF-11", "Consultar historial", "Reservas", "Must", "Cliente / Admin", "Cliente ve solo su historial; Administrador visualiza todas las reservas."],
    ["RF-12", "Cancelar reserva", "Reservas", "Should", "Cliente / Admin", "Cambiar estado a CANCELADA (sin doble cancelacion) y restaurar cupos atomicamente."],
    ["RF-13", "Control de acceso RBAC", "Seguridad", "Must", "Sistema", "Validar permiso en cada servicio mediante Usuario.puede_ejecutar(), bloqueando escalacion e IDOR."],
    ["RF-14", "Usuarios y cambio de clave", "Seguridad", "Should", "Admin / Usuario", "Rotacion segura de contrasena y activar/desactivar cuentas (sin auto-desactivacion del admin)."],
    ["RF-15", "Auditoria de seguridad", "Seguridad", "Should", "Admin / Sistema", "Registrar eventos criticos en log y BD sin exponer contrasenas, claves ni PII."],
    ["RF-16", "Inicializacion segura", "Sistema", "Could", "Admin", "Comandos configurar y alta-admin para crear .env con clave Fernet unica e inicializar BD."],
]

TABLA_RNF = [
    ["ID", "Categoria (ISO 25010)", "Prio.", "Especificacion Tecnica y Metrica Verificable"],
    ["RNF-01", "Seguridad — Contrasenas", "Must", "Hash Argon2id (64 MiB, 3 iter., sal 16 bytes, PHC) y politica de 12-128 chars con 4 clases."],
    ["RNF-02", "Seguridad — PII en reposo", "Must", "Cifrado Fernet (AES-128-CBC + HMAC-SHA256) sobre correo, RUT y telefono + indice ciego HMAC-SHA256."],
    ["RNF-03", "Seguridad — Fuerza bruta", "Must", "Bloqueo temporal tras N=5 intentos fallidos y mensaje generico unificado anti-enumeracion."],
    ["RNF-04", "Seguridad — SQLi y secretos", "Must", "100% SQL parametrizado (?), .env en .gitignore y 0 hallazgos en auditar_seguridad.py."],
    ["RNF-05", "Integridad — Persistencia", "Must", "SQLite 3 con PRAGMA foreign_keys=ON, modo WAL, CHECK/UNIQUE y rollback automatico."],
    ["RNF-06", "Validacion de entradas", "Must", "RUT modulo 11, formato correo, telefono, fechas ISO y rangos enteros validados en dominio."],
    ["RNF-07", "Usabilidad — CLI", "Should", "Menus claros por rol, montos CLP, getpass para claves y manejo limpio de excepciones."],
    ["RNF-08", "Mantenibilidad — POO", "Must", "Arquitectura en 5 capas aplicando encapsulamiento, abstraccion, herencia y polimorfismo."],
    ["RNF-09", "Confiabilidad — Pruebas", "Should", "Suite unittest >= 20 pruebas (22 implementadas) cubriendo dominio, CRUD, seguridad y AST."],
    ["RNF-10", "Portabilidad — PyPI", "Should", "Python >= 3.11 en Windows/Linux usando solo dependencias oficiales (cryptography, python-dotenv)."],
]

TABLA_ALINEACION = [
    ["Problematica de Viajes Aventura", "RF / RNF Asociados", "Solucion Implementada y Verificada"],
    ["P1. Falta de control de destinos disponibles", "RF-01..04, RNF-05, RNF-06", "Catalogo CRUD con unicidad (nombre, pais, ciudad) y proteccion ON DELETE RESTRICT."],
    ["P2. Dificultades en gestion de paquetes", "RF-05..08, RNF-05, RNF-08", "Relacion N:M paquete_destinos, validacion de fechas y calculo polimorfico PoliticaPrecio."],
    ["P3. Problemas en registro/seguimiento de reservas", "RF-09..12, RNF-05, RNF-09", "Transaccion atomica anti-sobreventa, codigo unico VA-*, historial y cancelacion con devolucion de cupos."],
    ["P4. Riesgos en datos sensibles de clientes", "RF-09, RF-13..15, RNF-01..04", "Argon2id + Fernet + indice ciego HMAC + RBAC + bloqueo fuerza bruta + auditoria sanitizada."],
    ["P5. Procesos manuales ineficientes", "RF-04, RF-07..08, RF-16, RNF-07, RNF-10", "CLI estructurada con cotizacion automatica, setup reproducible y SQLite embebido sin servidor."],
]

TABLA_TRAZABILIDAD = [
    ["Prob.", "RF / RNF", "Caso de Uso", "BPMN", "Clases UML", "Tablas BD", "Modulos y Pruebas"],
    ["P1", "RF-01..04, RNF-06", "CU-03, CU-08", "Gestion Paquetes", "Destino, RepositorioBase", "destinos", "destino.py, destino_repo.py, destino_service.py / test_crud_completo_destinos"],
    ["P2", "RF-05..08, RNF-08", "CU-03, CU-04, CU-09, CU-10", "Gestion Paquetes", "PaqueteTuristico, PoliticaPrecio", "paquetes, paquete_destinos", "paquete.py, politica_precio.py, paquete_repo.py / test_crud_paquetes"],
    ["P3", "RF-10..12, RNF-05", "CU-05..07, CU-11, CU-12", "Reserva", "Reserva, Cliente, PaqueteTuristico", "reservas, paquetes", "reserva.py, reserva_repo.py, reserva_service.py / test_reservas_atomicas"],
    ["P4", "RF-09, RF-13..15, RNF-01..04", "CU-01, CU-02, CU-11, CU-13", "Ambos", "Usuario, Cliente, Admin, ProtectorDatos", "usuarios, auditoria_seguridad", "usuario.py, seguridad.py, auth_service.py / test_seguridad.py, test_auditoria.py"],
    ["P5", "RF-16, RNF-07, RNF-10", "Todos", "Ambos", "ContenedorAplicacion, InterfazConsola", "Todas", "main.py, cli/interfaz.py, configuracion.py / demo_viajes_aventura.py"],
]

TABLA_ROLES = [
    ["Rol / Agente", "Quien lo ejerce", "Foco de Trabajo Simulado", "Revision y Aprobacion Humana"],
    ["Lider / PO / Scrum Master", "Benjamin Ramirez (Humano)", "Vision del negocio, priorizacion MoSCoW, sprints, integracion final y defensa.", "Define prompts, valida rubrica y decide Acepto/Modifico/Descarto."],
    ["Agente 1: Analista y Modelado", "Agente IA (simula Integrante 1)", "Levantamiento de 16 RF y 10 RNF, trazabilidad y borradores BPMN/UML/DER.", "Benjamin verifica cobertura de P1-P5 e inspecciona los 6 diagramas."],
    ["Agente 2: Backend POO y BD", "Agente IA (simula Integrante 2)", "Implementacion en 5 capas (dominio, repositorio, servicios, cli) y schema.sql.", "Benjamin impone ABC/Strategy, transacciones atomicas y cierre SQLite."],
    ["Agente 3: Seguridad y QA", "Agente IA (simula Integrante 3)", "Analisis OWASP/CWE, 22 pruebas unittest, demo y auditar_seguridad.py (AST).", "Benjamin descarta SHA-256, exige Argon2id+Fernet+HMAC y 0 hallazgos AST."],
]

TABLA_ARQUITECTURA = [
    ["Capa", "Modulos del Repositorio", "Responsabilidad Principal", "Aislamiento / Regla"],
    ["1. Presentacion (CLI)", "main.py, cli/interfaz.py", "Menus por rol, getpass oculto, formato CLP, errores limpios.", "Invoca solo a servicios/."],
    ["2. Servicios", "auth_service, destino_service, paquete_service, reserva_service", "Reglas de negocio, RBAC (exigir_permiso), bloqueo y auditoria.", "Orquesta dominio/ y repositorio/."],
    ["3. Dominio (POO)", "usuario, politica_precio, destino, paquete, reserva, validaciones", "4 pilares POO, RUT mod-11, politicas Strategy y validaciones.", "Sin dependencia directa de SQLite."],
    ["4. Repositorios", "base (ABC), usuario/destino/paquete/reserva/auditoria_repo", "Patron Repository, SQL 100% parametrizado (?) y reservas atomicas.", "Mapea filas SQL <-> entidades."],
    ["5. Infraestructura", "configuracion, seguridad, conexion, auditoria, db/schema.sql", "Carga .env fail-fast, Argon2id/Fernet/HMAC, SQLite WAL+FK y log.", "Unica capa con I/O y criptografia."],
]

TABLA_BACKLOG = [
    ["ID", "Historia de Usuario", "Prio.", "SP", "RF / RNF", "Criterio de Aceptacion"],
    ["HU-01", "Levantar y priorizar RF/RNF de Viajes Aventura.", "Must", "3", "RF-01..16, RNF-01..10", "16 RF, 10 RNF y matriz de alineacion completa."],
    ["HU-02", "Modelar BPMN, Casos de Uso, Clases UML y DER.", "Must", "5", "RNF-08", "5 diagramas nitidos trazados 1:1 con requerimientos."],
    ["HU-03", "Inicializar .env y esquema SQLite seguro.", "Must", "3", "RF-16, RNF-04, RNF-05", "main.py configurar crea .env unico y 6 tablas con FK."],
    ["HU-04", "Registro y autenticacion con Argon2id y cifrado PII.", "Must", "8", "RF-09, RNF-01, RNF-02", "Hash PHC Argon2id, Fernet en PII e indice HMAC."],
    ["HU-05", "Bloqueo fuerza bruta y RBAC polimorfico.", "Must", "5", "RF-13, RNF-03", "Bloqueo tras N fallos y rechazo ErrorAutorizacion."],
    ["HU-06", "CRUD completo de destinos con integridad referencial.", "Must", "5", "RF-01..04, RNF-06", "CRUD funcional y rechazo al borrar destino en uso."],
    ["HU-07", "CRUD de paquetes combinando multiples destinos.", "Must", "8", "RF-05, RF-06, RNF-05", "Relacion N:M persistida, fechas y cupos validados."],
    ["HU-08", "Disponibilidad y cotizacion polimorfica de paquetes.", "Must", "5", "RF-07, RF-08, RNF-08", "Filtros por fecha/cupo y 3 politicas de precio activas."],
    ["HU-09", "Reserva atomica anti-sobreventa con codigo unico.", "Must", "8", "RF-10, RNF-05", "UPDATE condicional atomico + INSERT reserva VA-*."],
    ["HU-10", "Historial de reservas y cancelacion devolviendo cupos.", "Should", "5", "RF-11, RF-12, RF-13", "Historial por rol y restauracion atomica de cupos."],
    ["HU-11", "Cambio de contrasena y gestion de estado de cuentas.", "Should", "3", "RF-14, RNF-01", "Rotacion Argon2id y proteccion contra auto-bloqueo."],
    ["HU-12", "Auditoria dual de seguridad sanitizada.", "Should", "3", "RF-15, RNF-04", "Eventos en logs/seguridad.log y auditoria_seguridad."],
    ["HU-13", "Interfaz CLI interactiva clara por rol.", "Must", "5", "RNF-07", "Menus separados, getpass y montos CLP formateados."],
    ["HU-14", "Suite de pruebas automatizadas y auditoria AST.", "Must", "5", "RNF-04, RNF-09", "22 pruebas OK y 0 hallazgos en auditar_seguridad.py."],
    ["HU-15", "Bitacora critica de IA y matriz OWASP/CWE.", "Must", "3", "4.1.4.I.16, 4.1.5.I.20", "7 decisiones Acepto/Modifico/Descarto documentadas."],
    ["HU-16", "Informe Tecnico (MD/DOCX/PDF) y guia de defensa.", "Must", "5", "Evidencias ES4", "Documentos finales con diagramas embebidos y guion."],
]

TABLA_SPRINTS = [
    ["Sprint", "Semana", "Objetivo", "Historias (SP)", "Entregable y Definition of Done"],
    ["Sprint 1", "Sem. 15", "Analisis, modelado y base segura", "HU-01..HU-03 (11 SP)", "RF/RNF + 5 diagramas BPMN/UML/DER + schema.sql + .env.example."],
    ["Sprint 2", "Sem. 16", "POO, autenticacion y destinos", "HU-04..HU-06 (18 SP)", "Argon2id + Fernet + HMAC + bloqueo + RBAC + CRUD Destinos probado."],
    ["Sprint 3", "Sem. 17", "Paquetes, reservas y auditoria", "HU-07..HU-12 (32 SP)", "Paquetes N:M, PoliticaPrecio, reservas atomicas, cancelacion y auditoria."],
    ["Sprint 4", "Sem. 18", "CLI, QA, auditoria AST e informe", "HU-13..HU-16 (18 SP)", "CLI completa, 22 pruebas OK, 0 hallazgos AST, DOCX/PDF y defensa."],
]

TABLA_IA = [
    ["ID", "Agente", "Tema", "Sugerencia Inicial IA", "Decision", "Refinamiento Tecnico Implementado"],
    ["IA-01", "Agente 3 (Seg.)", "Hash de contrasenas", "hashlib.sha256 con sal", "Descarto", "Argon2id (64 MiB, 3 iter., sal 16B) via cryptography."],
    ["IA-02", "Agente 3 (Seg.)", "Correo y PII en BD", "Correo en texto plano para SELECT", "Modifico", "Fernet para correo/RUT/fono + indice ciego HMAC-SHA256."],
    ["IA-03", "Agente 2 (BD)", "Control de cupos", "SELECT previo y UPDATE separado", "Modifico", "UPDATE condicional atomico WHERE cupos_disponibles >= ? + CHECK."],
    ["IA-04", "Agente 1/2 (POO)", "Roles y tarifas", "Bloques if/elif procedurales", "Modifico", "Usuario(ABC) y PoliticaPrecio(ABC) con herencia y polimorfismo."],
    ["IA-05", "Agente 3 (Seg.)", "Errores de login", "Indicar si el usuario existe", "Descarto", "Mensaje generico unico + bloqueo temporal en BD."],
    ["IA-06", "Agente 2/3 (QA)", "Cierre SQLite Windows", "with sqlite3.connect() sin close()", "Modifico", "finally: con.close() y contextlib.closing() evitando WinError 32."],
    ["IA-07", "Agente 3 (QA)", "Auditoria seguridad", "Checklist manual en texto", "Modifico", "auditar_seguridad.py basado en AST integrado a unittest."],
]

TABLA_SEGURIDAD = [
    ["Riesgo / Amenaza", "OWASP / CWE", "Control Implementado", "Verificacion"],
    ["Inyeccion SQL", "A03 / CWE-89", "100% SQL parametrizado (?) + auditoria AST", "test_inyeccion_sql + auditar_seguridad.py"],
    ["Robo de credenciales", "A02 / CWE-916", "Argon2id (64 MiB, 3 iter., sal 16B, PHC)", "test_argon2id_sal_unica_por_cuenta"],
    ["Exposicion de PII", "A02 / CWE-312", "Fernet (AES-128-CBC + HMAC) + indice HMAC", "test_pii_cifrada_en_sqlite_sin_texto_plano"],
    ["Fuerza bruta y enumeracion", "A07 / CWE-307/204", "Bloqueo temporal N intentos + mensaje generico", "test_bloqueo_por_fuerza_bruta"],
    ["Escalacion de privilegios / IDOR", "A01 / CWE-639", "RBAC polimorfico + validacion de propiedad", "test_rbac + test_cliente_no_puede_cancelar_ajena"],
    ["Fuga de secretos", "A05 / CWE-798", ".env en .gitignore, .env.example vacio, fallo controlado", "test_fallo_controlado_si_falta_clave_maestra"],
    ["Sobreventa concurrente", "CWE-362", "UPDATE condicional atomico + CHECK en SQLite", "test_reservas_atomicas_historial_sobreventa"],
    ["Falta de trazabilidad", "A09 / CWE-778", "Auditoria dual (archivo log + tabla BD) sin PII", "test_cambio_de_contrasena_y_auditoria"],
]

DIAGRAMAS_INFO = [
    ("Figura 1. Diagrama BPMN 2.0 — Proceso de Autenticacion y Reserva de Paquete Turistico.", DIAG / "bpmn_reserva.png"),
    ("Figura 2. Diagrama BPMN 2.0 — Proceso de Gestion de Destinos y Paquetes Turisticos.", DIAG / "bpmn_gestion_paquetes.png"),
    ("Figura 3. Diagrama de Casos de Uso UML — Sistema Viajes Aventura (CU-01 a CU-13).", DIAG / "casos_de_uso.png"),
    ("Figura 4. Diagrama de Clases UML — Arquitectura Orientada a Objetos (4 Pilares POO).", DIAG / "diagrama_clases.png"),
    ("Figura 5. Modelo Relacional de Tablas en SQLite 3 (6 Tablas Normalizadas).", DIAG / "modelo_tablas.png"),
]

FIGURA_ARQUITECTURA = (
    "Figura 6. Plan de Arquitectura en 5 Capas y Gobierno Agil Multi-Agente — Viajes Aventura.",
    DIAG / "arquitectura_sistema.png",
)

REFERENCIAS = [
    "Cuevas Alvarez, A. (2016). Python 3. RA-MA Editorial.",
    "Jimenez de Parga, C. (2021). UML: arquitectura de aplicaciones en Java, C++ y Python (1st ed.). RA-MA Editorial.",
    "OWASP Foundation. (2024). Password Storage Cheat Sheet & SQL Injection Prevention Cheat Sheet. https://cheatsheetseries.owasp.org/",
    "Python Cryptographic Authority (PyCA). (2025). cryptography Documentation (Argon2id & Fernet). https://cryptography.io/",
    "Sanchez Palacio, A. (2025). ChatGPT y OpenAI: desarrollo y uso de herramientas de inteligencia artificial generativa. RA-MA Editorial.",
]


# --- Generador DOCX ---

def _sombrear_celda(celda, color_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    celda._tc.get_or_add_tcPr().append(shading)


def _agregar_tabla_docx(doc: Document, datos: list[list[str]], anchos_cm: list[float] | None = None) -> None:
    tabla = doc.add_table(rows=len(datos), cols=len(datos[0]))
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabla.style = "Table Grid"
    for r_idx, fila in enumerate(datos):
        tr = tabla.rows[r_idx]
        if r_idx == 0:
            trPr = tr._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:tblHeader"))
        for c_idx, texto in enumerate(fila):
            celda = tr.cells[c_idx]
            if anchos_cm:
                celda.width = Cm(anchos_cm[c_idx])
            p = celda.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(texto)
            run.font.name = "Calibri"
            run.font.size = Pt(8.5 if len(datos[0]) >= 6 else 9.0)
            if r_idx == 0:
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                _sombrear_celda(celda, "1E3A5F")
            elif r_idx % 2 == 0:
                _sombrear_celda(celda, "F1F5F9")
    doc.add_paragraph()


def generar_docx() -> None:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(1.8)
        sec.right_margin = Cm(1.8)
        footer = sec.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run_f = footer.add_run("TI3021 · ES4 — Viajes Aventura (Benjamin Ramirez)")
        run_f.font.size = Pt(8.5)
        run_f.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    # Portada
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_inst = p_inst.add_run("INACAP — ANALISTA PROGRAMADOR\nTI3021 · PROGRAMACION ORIENTADA A OBJETOS SEGURO")
    r_inst.bold = True
    r_inst.font.size = Pt(12)
    r_inst.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

    doc.add_paragraph()
    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_tit = p_tit.add_run(SUBTITULO + "\n" + TITULO_PROYECTO)
    r_tit.bold = True
    r_tit.font.size = Pt(18)
    r_tit.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    doc.add_paragraph()
    _agregar_tabla_docx(doc, [["Campo", "Detalle"]] + [[k, v] for k, v in METADATOS], [4.5, 12.5])

    h = doc.add_heading("Resumen Ejecutivo", level=1)
    h.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
    p_res = doc.add_paragraph(RESUMEN_EJECUTIVO)
    p_res.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    doc.add_page_break()

    # Seccion 1
    doc.add_heading("1. Analisis de la Problematica y Requerimientos (4.1.1)", level=1)
    doc.add_paragraph(
        "Viajes Aventura carece de soporte tecnologico, enfrentando cinco brechas criticas: "
        "(P1) descontrol de destinos disponibles, (P2) armado manual de paquetes y costos, "
        "(P3) sobreventa y falta de seguimiento de reservas, (P4) exposicion de datos sensibles "
        "de clientes y (P5) procesos manuales ineficientes. Los requerimientos se clasificaron por "
        "modulo e ISO/IEC 25010 y se priorizaron mediante MoSCoW (Must, Should, Could) segun "
        "valor de negocio, riesgo de seguridad y dependencias tecnicas."
    )
    doc.add_heading("1.1 Requerimientos Funcionales (RF-01 a RF-16)", level=2)
    _agregar_tabla_docx(doc, TABLA_RF, [1.3, 2.7, 1.9, 1.2, 2.0, 8.3])

    doc.add_heading("1.2 Requerimientos No Funcionales (RNF-01 a RNF-10)", level=2)
    _agregar_tabla_docx(doc, TABLA_RNF, [1.5, 3.6, 1.3, 11.0])

    doc.add_heading("1.3 Matriz de Alineacion Problematica vs. Requerimientos (4.1.1.I.4)", level=2)
    _agregar_tabla_docx(doc, TABLA_ALINEACION, [4.6, 3.8, 9.0])

    # Seccion 2
    doc.add_page_break()
    doc.add_heading("2. Modelado de la Solucion: BPMN 2.0, UML y Base de Datos (4.1.2)", level=1)
    doc.add_paragraph(
        "Cada requerimiento identificado se refleja directamente en los procesos BPMN 2.0, "
        "los 13 casos de uso, la jerarquia de clases UML y el modelo relacional SQLite 3."
    )
    for pie, ruta_img in DIAGRAMAS_INFO:
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(ruta_img), width=Inches(6.6))
        p_cap = doc.add_paragraph(pie)
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.runs[0].italic = True
        p_cap.runs[0].font.size = Pt(9)

    doc.add_heading("2.1 Matriz de Trazabilidad Completa (4.1.2.I.8)", level=2)
    _agregar_tabla_docx(doc, TABLA_TRAZABILIDAD, [1.0, 2.2, 2.1, 1.8, 3.0, 2.3, 5.0])

    # Seccion 3
    doc.add_page_break()
    doc.add_heading("3. Planificacion Agil y Simulacion de Equipo Multi-Agente (4.1.3)", level=1)
    doc.add_paragraph(
        "El desarrollo se organizo en 4 Sprints semanales (Semanas 15 a 18). Al trabajar de forma "
        "individual, Benjamin Ramirez asumio el rol de Lider de Proyecto, Product Owner y Revisor "
        "Tecnico Final, coordinando tres perfiles de agentes IA especializados que simularon a los "
        "integrantes de un equipo Scrum real bajo estrictas puertas de calidad (Definition of Done)."
    )
    doc.add_heading("3.1 Roles Agiles y Agentes Especializados (4.1.3.G.9)", level=2)
    _agregar_tabla_docx(doc, TABLA_ROLES, [3.1, 3.2, 5.6, 5.5])

    doc.add_heading("3.2 Product Backlog Priorizado (4.1.3.G.10)", level=2)
    _agregar_tabla_docx(doc, TABLA_BACKLOG, [1.3, 4.7, 1.3, 0.9, 2.7, 6.5])

    doc.add_heading("3.3 Sprint Backlogs, Cronograma y Entregables (4.1.3.G.11 y 4.1.3.I.12)", level=2)
    _agregar_tabla_docx(doc, TABLA_SPRINTS, [1.8, 1.7, 3.6, 3.0, 7.3])

    # Seccion 4
    doc.add_page_break()
    doc.add_heading("4. Plan de Arquitectura, POO en Python y Persistencia SQLite (4.1.4)", level=1)
    doc.add_paragraph(
        "La solucion se estructuro en una arquitectura limpia de cinco capas desacopladas con "
        "inyeccion de dependencias mediante ContenedorAplicacion (cli/interfaz.py), integrando "
        "SQLite 3 (PRAGMA foreign_keys=ON, modo WAL y transacciones ACID) y una consola CLI "
        "clara por rol."
    )
    p_arq = doc.add_paragraph()
    p_arq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_arq.add_run().add_picture(str(FIGURA_ARQUITECTURA[1]), width=Inches(6.6))
    p_arq_cap = doc.add_paragraph(FIGURA_ARQUITECTURA[0])
    p_arq_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_arq_cap.runs[0].italic = True
    p_arq_cap.runs[0].font.size = Pt(9)

    _agregar_tabla_docx(doc, TABLA_ARQUITECTURA, [3.2, 4.4, 5.9, 3.9])
    for punto in [
        "Encapsulamiento: atributos privados (_costo_base, _rut, _destinos como tuple inmutable) validados mediante @property.",
        "Abstraccion: clases abstractas Usuario(ABC), PoliticaPrecio(ABC) y RepositorioBase(ABC, Generic[T]).",
        "Herencia: Cliente y Administrador heredan de Usuario; PrecioEstandar, PrecioTemporadaAlta (+15%) y PrecioGrupo (-10% desde 4 personas) heredan de PoliticaPrecio.",
        "Polimorfismo: Usuario.puede_ejecutar() delega a obtener_permisos() por subclase; PaqueteTuristico.calcular_precio_total() delega a PoliticaPrecio.calcular_total().",
        "Persistencia y CRUD completo: Destinos (con proteccion ON DELETE RESTRICT), Paquetes (relacion N:M paquete_destinos), Reservas atomicas (UPDATE condicional WHERE cupos_disponibles >= ?), historial y cancelacion devolviendo cupos.",
        "Calidad verificada: 22 pruebas automatizadas aprobadas (tests/test_dominio.py, test_persistencia_crud.py, test_seguridad.py, test_auditoria.py) y demostracion reproducible (demo_viajes_aventura.py).",
    ]:
        p_b = doc.add_paragraph(punto, style="List Bullet")
        p_b.paragraph_format.space_after = Pt(3)

    # Seccion 5
    doc.add_heading("5. Seguridad de Acceso, Proteccion de Datos y Auditoria (4.1.5)", level=1)
    doc.add_paragraph(
        "Se emplean exclusivamente librerias oficiales PyPI (cryptography 51.0.1 y python-dotenv 1.2.4). "
        "Las contrasenas usan Argon2id (64 MiB, 3 iteraciones, sal de 16 bytes, formato PHC), los datos "
        "personales sensibles (correo, RUT y telefono) se cifran en reposo con Fernet y el correo se "
        "indexa con HMAC-SHA256 derivado (indice ciego) para permitir login y unicidad sin texto plano "
        "en SQLite. La auditoria estatica AST (auditar_seguridad.py) analizo 29 archivos con 0 hallazgos."
    )
    _agregar_tabla_docx(doc, TABLA_SEGURIDAD, [3.6, 2.5, 6.2, 5.1])

    # Seccion 6
    doc.add_heading("6. Uso Critico de IA y Trabajo Multi-Agente (4.1.4.I.16 y 4.1.5.I.20)", level=1)
    doc.add_paragraph(
        "Cada recomendacion producida por los tres agentes especializados (Analista/Modelado, "
        "Backend POO/BD y Seguridad/QA) fue auditada por Benjamin Ramirez frente a POO, "
        "atomicidad SQL y OWASP antes de aprobarse. El registro completo figura en "
        "docs/bitacora_ia.md y se resume a continuacion:"
    )
    _agregar_tabla_docx(doc, TABLA_IA, [1.1, 2.3, 2.5, 3.7, 1.6, 6.2])

    # Seccion 7
    doc.add_heading("7. Conclusiones y Referencias Bibliograficas", level=1)
    doc.add_paragraph(
        "Viajes Aventura integra de forma coherente y verificable las cinco etapas exigidas en la "
        "Unidad 4, garantizando trazabilidad total entre problematica, requerimientos, modelos BPMN/UML, "
        "codigo POO, persistencia relacional y seguridad en profundidad."
    )
    for ref in REFERENCIAS:
        doc.add_paragraph(ref, style="List Bullet")

    doc.save(SALIDA_DOCX)
    print("DOCX generado:", SALIDA_DOCX)


# --- Generador PDF ---

def _pie_pagina(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(1.8 * cm, 1.1 * cm, "TI3021 · ES4 — Viajes Aventura (Benjamin Ramirez)")
    canvas.drawRightString(LETTER[0] - 1.8 * cm, 1.1 * cm, f"Pagina {doc.page}")
    canvas.restoreState()


def _tabla_pdf(datos: list[list[str]], anchos_cm: list[float], font_size: float = 7.6) -> Table:
    st_head = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=font_size, leading=font_size + 2, textColor=colors.white)
    st_cell = ParagraphStyle("td", fontName="Helvetica", fontSize=font_size, leading=font_size + 2, textColor=colors.HexColor("#111827"))
    filas = []
    for r_idx, fila in enumerate(datos):
        estilo = st_head if r_idx == 0 else st_cell
        filas.append([Paragraph(str(celda).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), estilo) for celda in fila])

    t = Table(filas, colWidths=[w * cm for w in anchos_cm], repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return t


def generar_pdf() -> None:
    doc = SimpleDocTemplate(
        str(SALIDA_PDF),
        pagesize=LETTER,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="Informe Tecnico ES4 - Viajes Aventura",
        author="Benjamin Ramirez",
    )
    base = getSampleStyleSheet()
    st_inst = ParagraphStyle("inst", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=10.5, alignment=TA_CENTER, textColor=colors.HexColor("#1E3A5F"), spaceAfter=8)
    st_tit = ParagraphStyle("tit", parent=base["Title"], fontName="Helvetica-Bold", fontSize=16.5, leading=21, alignment=TA_CENTER, textColor=colors.HexColor("#0F172A"), spaceAfter=14)
    st_h1 = ParagraphStyle("h1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=colors.HexColor("#1E3A5F"), spaceBefore=10, spaceAfter=5)
    st_h2 = ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=colors.HexColor("#1D4ED8"), spaceBefore=8, spaceAfter=4)
    st_body = ParagraphStyle("body", parent=base["Normal"], fontName="Helvetica", fontSize=9.3, leading=13, alignment=TA_JUSTIFY, spaceAfter=6)
    st_cap = ParagraphStyle("cap", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=8.3, alignment=TA_CENTER, textColor=colors.HexColor("#475569"), spaceAfter=8)

    story = [
        Paragraph("INACAP — ANALISTA PROGRAMADOR<br/>TI3021 · PROGRAMACION ORIENTADA A OBJETOS SEGURO", st_inst),
        Paragraph(f"{SUBTITULO}<br/>{TITULO_PROYECTO}", st_tit),
        _tabla_pdf([["Campo", "Detalle"]] + [[k, v] for k, v in METADATOS], [4.5, 13.5], 8.5),
        Spacer(1, 10),
        Paragraph("Resumen Ejecutivo", st_h1),
        Paragraph(RESUMEN_EJECUTIVO, st_body),
        PageBreak(),

        Paragraph("1. Analisis de la Problematica y Requerimientos (4.1.1)", st_h1),
        Paragraph(
            "Viajes Aventura presenta cinco brechas criticas de negocio: (P1) descontrol de destinos, "
            "(P2) gestion manual de paquetes y costos, (P3) falta de control y trazabilidad en reservas, "
            "(P4) exposicion de datos sensibles de clientes y (P5) ineficiencia operativa. Los "
            "requerimientos se clasificaron por modulo e ISO/IEC 25010 y se priorizaron con MoSCoW.",
            st_body,
        ),
        Paragraph("1.1 Requerimientos Funcionales (RF-01 a RF-16)", st_h2),
        _tabla_pdf(TABLA_RF, [1.2, 2.7, 1.9, 1.1, 2.0, 9.1], 7.3),
        Spacer(1, 6),
        Paragraph("1.2 Requerimientos No Funcionales (RNF-01 a RNF-10)", st_h2),
        _tabla_pdf(TABLA_RNF, [1.4, 3.6, 1.2, 11.8], 7.5),
        Spacer(1, 6),
        Paragraph("1.3 Matriz de Alineacion Problematica vs. Requerimientos (4.1.1.I.4)", st_h2),
        _tabla_pdf(TABLA_ALINEACION, [4.8, 3.7, 9.5], 7.5),

        PageBreak(),
        Paragraph("2. Modelado de la Solucion: BPMN 2.0, UML y Base de Datos (4.1.2)", st_h1),
        Paragraph(
            "Los modelos graficos garantizan trazabilidad directa entre requerimientos, procesos de "
            "negocio, casos de uso, clases POO y tablas relacionales SQLite 3.",
            st_body,
        ),
    ]

    for idx, (pie, ruta_img) in enumerate(DIAGRAMAS_INFO):
        ancho_max = 17.6 * cm
        alto_max = 10.6 * cm if idx in (2, 3) else 8.4 * cm
        img = RLImage(str(ruta_img))
        escala = min(ancho_max / img.imageWidth, alto_max / img.imageHeight)
        img.drawWidth = img.imageWidth * escala
        img.drawHeight = img.imageHeight * escala
        story.append(img)
        story.append(Paragraph(pie, st_cap))
        if idx in (1, 3):
            story.append(PageBreak())

    story.extend([
        Paragraph("2.1 Matriz de Trazabilidad Completa (4.1.2.I.8)", st_h2),
        _tabla_pdf(TABLA_TRAZABILIDAD, [1.0, 2.3, 2.2, 1.8, 3.1, 2.3, 5.3], 7.1),
        PageBreak(),

        Paragraph("3. Planificacion Agil y Simulacion de Equipo Multi-Agente (4.1.3)", st_h1),
        Paragraph(
            "La gestion agil se estructuro en 4 Sprints semanales (Semanas 15 a 18). En modalidad "
            "individual, Benjamin Ramirez lidero el proyecto como Product Owner y Revisor Tecnico "
            "Final, coordinando tres agentes IA especializados que simularon integrantes de equipo "
            "(Analista/Modelado, Backend POO/BD y Seguridad/QA) bajo puertas estrictas de calidad.",
            st_body,
        ),
        Paragraph("3.1 Roles Agiles y Agentes Especializados (4.1.3.G.9)", st_h2),
        _tabla_pdf(TABLA_ROLES, [3.1, 3.3, 5.8, 5.8], 7.4),
        Spacer(1, 6),
        Paragraph("3.2 Product Backlog Priorizado (4.1.3.G.10)", st_h2),
        _tabla_pdf(TABLA_BACKLOG, [1.2, 4.9, 1.2, 0.9, 2.8, 7.0], 7.2),
        Spacer(1, 6),
        Paragraph("3.3 Sprint Backlogs, Cronograma y Entregables (4.1.3.G.11 y 4.1.3.I.12)", st_h2),
        _tabla_pdf(TABLA_SPRINTS, [1.8, 1.7, 3.7, 3.2, 7.6], 7.4),
        PageBreak(),

        Paragraph("4. Plan de Arquitectura, POO en Python y Persistencia SQLite (4.1.4)", st_h1),
        Paragraph(
            "La solucion se organiza en cinco capas desacopladas (Presentacion CLI, Servicios, "
            "Dominio POO, Repositorios e Infraestructura) ensambladas mediante ContenedorAplicacion. "
            "Implementa fielmente el modelo UML aplicando los cuatro pilares de POO: encapsulamiento "
            "(@property con validaciones y tupla inmutable de destinos), abstraccion (Usuario, "
            "PoliticaPrecio y RepositorioBase como ABC), herencia (Cliente/Administrador y 3 politicas "
            "de precio) y polimorfismo (obtener_permisos y calcular_total). La persistencia en SQLite 3 "
            "(WAL + PRAGMA foreign_keys=ON) soporta CRUD completo de destinos, paquetes N:M y reservas "
            "atomicas anti-sobreventa, verificados por 22 pruebas unitarias/integracion aprobadas.",
            st_body,
        ),
    ])

    img_arq = RLImage(str(FIGURA_ARQUITECTURA[1]))
    esc_arq = min((17.6 * cm) / img_arq.imageWidth, (9.4 * cm) / img_arq.imageHeight)
    img_arq.drawWidth = img_arq.imageWidth * esc_arq
    img_arq.drawHeight = img_arq.imageHeight * esc_arq
    story.append(img_arq)
    story.append(Paragraph(FIGURA_ARQUITECTURA[0], st_cap))
    story.append(_tabla_pdf(TABLA_ARQUITECTURA, [3.2, 4.6, 6.2, 4.0], 7.3))
    story.append(PageBreak())

    story.extend([
        Paragraph("5. Seguridad de Acceso, Proteccion de Datos y Evaluacion (4.1.5)", st_h1),
        Paragraph(
            "Autenticacion implementada con librerias oficiales PyPI (cryptography 51.0.1 y "
            "python-dotenv 1.2.4): Argon2id (64 MiB, 3 iteraciones, sal 16B), cifrado autenticado "
            "Fernet para correo/RUT/telefono, indice ciego HMAC-SHA256, bloqueo temporal por fuerza "
            "bruta, RBAC polimorfico, auditoria dual y verificacion AST (auditar_seguridad.py: 29 "
            "archivos auditados, 0 hallazgos, estado APROBADO).",
            st_body,
        ),
        _tabla_pdf(TABLA_SEGURIDAD, [3.6, 2.6, 6.4, 5.4], 7.4),
        Spacer(1, 8),
        Paragraph("6. Uso Critico de IA y Trabajo Multi-Agente (4.1.4.I.16 y 4.1.5.I.20)", st_h1),
        Paragraph(
            "Todas las recomendaciones producidas por los tres agentes especializados fueron "
            "validadas, modificadas o descartadas criticamente por Benjamin Ramirez antes de "
            "integrarse (detalle completo en docs/bitacora_ia.md):",
            st_body,
        ),
        _tabla_pdf(TABLA_IA, [1.1, 2.3, 2.6, 3.8, 1.7, 6.5], 7.1),
        Spacer(1, 8),
        Paragraph("7. Conclusiones y Referencias Bibliograficas", st_h1),
        Paragraph(
            "La solucion Viajes Aventura cumple integramente con los 20 criterios de la rubrica ES4, "
            "combinando diseno formal, codigo limpio y legible, persistencia transaccional y "
            "seguridad verificada automaticamente.",
            st_body,
        ),
    ])
    for ref in REFERENCIAS:
        story.append(Paragraph(f"• {ref}", st_body))

    doc.build(story, onFirstPage=_pie_pagina, onLaterPages=_pie_pagina)
    print("PDF generado:", SALIDA_PDF)


if __name__ == "__main__":
    generar_docx()
    generar_pdf()
