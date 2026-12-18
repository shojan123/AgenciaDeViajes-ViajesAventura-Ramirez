# Viajes Aventura — Sistema de Gestion de Agencia de Viajes (ES4 · TI3021)

Solucion integral en Python con Programacion Orientada a Objetos (POO), persistencia relacional en SQLite 3 y controles de seguridad con librerias oficiales, desarrollada para la **Evaluacion Sumativa 4 (Unidad 4)** de **TI3021 — Programacion Orientada a Objetos Seguro** (INACAP).

- **Autor:** Benjamin Ramirez (desarrollo individual bajo liderazgo humano con 3 agentes especializados simulando integrantes: Analisis/Modelado, Backend POO/BD y Seguridad/QA)
- **Arquitectura:** 5 capas desacopladas (`cli` → `servicios` → `dominio` → `repositorio` → `infraestructura`), documentada en `docs/diagramas/arquitectura_sistema.png`
- **Interfaz:** Consola CLI interactiva por rol (`Administrador` y `Cliente`)
- **Base de datos:** SQLite 3 normalizada (`PRAGMA foreign_keys = ON`, modo WAL, transacciones atomicas y SQL 100% parametrizado)
- **Seguridad:** `cryptography` (**Argon2id** + **Fernet** + indice ciego **HMAC-SHA256**), `python-dotenv`, bloqueo contra fuerza bruta, RBAC polimorfico y auditoria dual (archivo + BD)

---

## Estructura del Proyecto

```text
.
├── .env.example                    # Plantilla de variables sin secretos
├── .gitignore                      # Excluye .env, bases SQLite y logs
├── requirements.txt                # Dependencias oficiales PyPI (cryptography, python-dotenv)
├── main.py                         # Punto de entrada CLI (configurar | alta-admin | menu)
├── demo_viajes_aventura.py         # Demostracion automatizada de extremo a extremo
├── auditar_seguridad.py            # Auditoria estatica AST + higiene de secretos
├── db/
│   └── schema.sql                  # Esquema relacional normalizado (6 tablas + indices)
├── dominio/                        # Entidades POO, ABC, herencia, polimorfismo y validaciones
├── infraestructura/                # Configuracion .env, Argon2id/Fernet, conexion SQLite y auditoria
├── repositorio/                    # Patron Repository (SQL 100% parametrizado)
├── servicios/                      # Reglas de negocio, autenticacion, RBAC y transacciones
├── cli/                            # Menus de consola claros por rol
├── tests/                          # 22 pruebas unitarias, integracion, seguridad y auditoria
└── docs/
    ├── diagramas/                  # BPMN 2.0, Casos de Uso, Clases UML, DER y Arquitectura 5 capas (PNG + SVG)
    ├── bitacora_ia.md              # Analisis critico de uso de IA y matriz OWASP/CWE
    ├── guia_defensa_individual.md  # Guia de preparacion para defensa argumentativa (50%)
    ├── Informe_Tecnico_Viajes_Aventura_ES4.md
    ├── Informe_Tecnico_Viajes_Aventura_ES4.docx
    └── Informe_Tecnico_Viajes_Aventura_ES4.pdf
```

---

## Instalacion y Ejecucion (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 1. Ejecutar pruebas automatizadas (22 pruebas)
python -m unittest discover -s tests -v

# 2. Ejecutar auditoria estatica de seguridad (0 hallazgos)
python auditar_seguridad.py

# 3. Ejecutar demostracion integral (usa BD temporal, no altera datos locales)
python demo_viajes_aventura.py

# 4. Configurar entorno real (.env + BD SQLite), crear administrador e iniciar CLI
python main.py configurar
python main.py alta-admin
python main.py
```

En Linux/macOS active el entorno con `source .venv/bin/activate`.

---

## Resumen de Seguridad Implementada

| Control | Implementacion |
| --- | --- |
| Hashing de contrasenas | **Argon2id** (`cryptography`, 64 MiB, 3 iteraciones, sal aleatoria de 16 bytes, formato PHC) |
| Cifrado de PII en reposo | **Fernet** (AES-128-CBC + HMAC-SHA256) sobre `correo`, `rut` y `telefono` |
| Busqueda segura por correo | Indice ciego **HMAC-SHA256** con subclave derivada (cero correos en texto plano en BD) |
| Inyeccion SQL | 100% consultas parametrizadas `?` verificadas automaticamente via AST |
| Control de acceso | RBAC polimorfico (`Usuario.puede_ejecutar`) + validacion de propiedad de reservas |
| Fuerza bruta y enumeracion | Bloqueo temporal tras N intentos fallidos + mensaje de error generico unificado |
| Secretos | Clave maestra solo en `.env` (ignorado por Git) y fallo controlado si falta |
| Auditoria | Registro en `logs/seguridad.log` y tabla `auditoria_seguridad` sin exponer claves ni PII |
