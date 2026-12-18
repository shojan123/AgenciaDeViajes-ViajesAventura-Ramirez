# Bitacora de Uso Critico de Inteligencia Artificial y Evaluacion de Seguridad

**Proyecto:** Viajes Aventura — Sistema de Gestion de Agencia de Viajes  
**Asignatura:** Programacion Orientada a Objetos Seguro (TI3021) — Evaluacion Sumativa 4 (ES4)  
**Estudiante:** Benjamin Ramirez (trabajo individual)  
**Criterios cubiertos:** 4.1.4.I.16 (Analisis critico de codigo IA) y 4.1.5.I.20 (Evaluacion y optimizacion de seguridad con apoyo de IA)

---

## 1. Marco Metodologico: Trabajo Multi-Agente Simulado bajo Liderazgo Humano

Dado que el proyecto se desarrollo de forma individual, se estructuro un **flujo agil multi-agente** donde **Benjamin Ramirez** actua como **Lider de Proyecto, Product Owner y Revisor Tecnico Final**, asignando tareas especializadas a **tres perfiles de agentes de IA** que simulan integrantes de un equipo de software:

| Perfil de Agente | Rol Simulado | Foco de Responsabilidad | Revision Humana Obligatoria |
| --- | --- | --- | --- |
| **Agente 1 — Analista y Modelado** | Integrante de Analisis/UML | Redaccion inicial de RF/RNF, trazabilidad y borradores BPMN/UML/DER. | Verificacion de cobertura 100% contra P1-P5 e inspeccion visual de los 6 diagramas. |
| **Agente 2 — Backend POO y BD** | Integrante Desarrollador | Propuestas de clases POO, esquema SQLite, repositorios, servicios y CLI. | Refactorizacion de pilares POO (ABC + Strategy), atomicidad SQL y cierre de conexiones en Windows. |
| **Agente 3 — Seguridad y QA** | Integrante Seguridad/QA | Revision OWASP/CWE, suite de 22 pruebas `unittest` y auditoria estatica AST. | Validacion criptografica (Argon2id + Fernet + HMAC), rechazo de propuestas debiles y 0 hallazgos AST. |

Ningun bloque de codigo sugerido por los agentes fue integrado sin pasar por tres filtros tecnicos obligatorios:

1. **Coherencia con UML y POO:** verificacion de encapsulamiento (`@property`), abstraccion (`ABC`), herencia y polimorfismo real (sin `if/elif` encadenados para roles o precios).
2. **Integridad transaccional y SQL seguro:** 100% consultas parametrizadas (`?`), llaves foraneas activas (`PRAGMA foreign_keys = ON`) y operaciones atomicas para evitar inconsistencias de cupos.
3. **Estandares de seguridad (OWASP / CWE):** uso exclusivo de librerias oficiales verificadas en PyPI (`cryptography`, `python-dotenv`), hashing resistente a GPU (Argon2id), cifrado autenticado (Fernet) y cero secretos en repositorio.

---

## 2. Registro de Interacciones, Analisis Critico y Decisiones Tecnicas

### Registro IA-01 — Almacenamiento de contrasenas de usuarios (`Agente 3 — Seguridad y QA`)
- **Objetivo / Prompt resumido:** *"Proponer un modulo Python para registrar y autenticar usuarios de una agencia de viajes usando SQLite."*
- **Sugerencia inicial de IA:** Usar `hashlib.sha256((salt + password).encode()).hexdigest()` de la biblioteca estandar para evitar dependencias externas.
- **Analisis tecnico:** SHA-256 es una funcion hash rapida disenada para integridad de archivos, no para contrasenas. Un atacante con GPU puede probar miles de millones de combinaciones por segundo si obtiene el archivo SQLite (CWE-916).
- **Decision:** **DESCARTO** la propuesta de SHA-256.
- **Implementacion refinada:** Se adopto `Argon2id` de la libreria oficial `cryptography` en `infraestructura/seguridad.py` (`memory_cost=65536` KiB, `iterations=3`, `lanes=1`, sal aleatoria `os.urandom(16)` y formato estandar PHC `$argon2id$...`), verificado en `tests/test_seguridad.py::test_argon2id_sal_unica_por_cuenta`.

### Registro IA-02 — Proteccion de datos sensibles (PII) y busqueda por correo (`Agente 3 — Seguridad y QA`)
- **Objetivo / Prompt resumido:** *"Disenar la tabla usuarios en SQLite protegiendo RUT, correo y telefono del cliente sin perder el login por correo."*
- **Sugerencia inicial de IA:** Cifrar `rut` y `telefono` con Fernet, pero mantener `correo` en texto plano con `UNIQUE` para permitir `SELECT ... WHERE correo = ?`.
- **Analisis tecnico:** El correo electronico es un dato personal identificable (PII). Si el archivo de base de datos se filtra, exponer todos los correos de clientes viola confidencialidad y facilita phishing dirigido (CWE-312).
- **Decision:** **MODIFICO** el diseno agregando un indice ciego criptografico.
- **Implementacion refinada:** En `infraestructura/seguridad.py` y `repositorio/usuario_repo.py`, `correo`, `rut` y `telefono` se cifran con `Fernet` (AES-128-CBC + HMAC-SHA256) y se almacena `correo_indice` mediante `HMAC-SHA256` con subclave derivada por separacion de dominio. Asi se conserva `UNIQUE` y el inicio de sesion por correo sin guardar ningun dato sensible en texto plano.

### Registro IA-03 — Prevencion de sobreventa en reservas (`Agente 2 — Backend POO y BD`)
- **Objetivo / Prompt resumido:** *"Implementar la creacion de reservas descontando los cupos disponibles del paquete turistico."*
- **Sugerencia inicial de IA:** Consultar `SELECT cupos_disponibles FROM paquetes WHERE id = ?`, validar en Python `if cupos >= personas`, y luego ejecutar `UPDATE paquetes SET cupos_disponibles = ?` e `INSERT INTO reservas`.
- **Analisis tecnico:** El patron leer-validar-escribir en pasos separados introduce una ventana TOCTOU (*Time-of-Check to Time-of-Use*, CWE-362): dos sesiones simultaneas podrian leer el mismo saldo y dejar `cupos_disponibles` inconsistente o sobrevendido.
- **Decision:** **MODIFICO** la transaccion a un `UPDATE` condicional atomico.
- **Implementacion refinada:** En `repositorio/reserva_repo.py::crear_atomica`, dentro de una unica transaccion SQLite se ejecuta `UPDATE paquetes SET cupos_disponibles = cupos_disponibles - ? WHERE id = ? AND activo = 1 AND cupos_disponibles >= ?` y se valida `rowcount == 1` antes del `INSERT INTO reservas`. Ademas, el esquema SQL incluye `CHECK (cupos_disponibles >= 0 AND cupos_disponibles <= cupos_totales)` como segunda linea de defensa.

### Registro IA-04 — Arquitectura POO para roles y calculo de precios (`Agente 1 y Agente 2 — Modelado / POO`)
- **Objetivo / Prompt resumido:** *"Estructurar clases en Python para usuarios y calculo de precios de paquetes con recargo de temporada o descuento grupal."*
- **Sugerencia inicial de IA:** Una clase unica `Usuario` con `if self.rol == 'admin'` y una funcion `calcular_precio(tipo_tarifa)` con bloques `if/elif`.
- **Analisis tecnico:** Esa solucion incumple el principio Abierto/Cerrado y debilita los pilares de POO exigidos en el criterio 4.1.4.G.13 (abstraccion, herencia y polimorfismo).
- **Decision:** **MODIFICO** aplicando clases abstractas y patron Strategy.
- **Implementacion refinada:** Se definieron `Usuario(ABC)` con subclases `Cliente` y `Administrador` (`dominio/usuario.py`), `PoliticaPrecio(ABC)` con `PrecioEstandar`, `PrecioTemporadaAlta` y `PrecioGrupo` (`dominio/politica_precio.py`), y `RepositorioBase(ABC, Generic[T])` (`repositorio/base.py`), reflejados fielmente en `docs/diagramas/diagrama_clases.png`.

### Registro IA-05 — Prevencion de enumeracion de usuarios y fuerza bruta en login (`Agente 3 — Seguridad y QA`)
- **Objetivo / Prompt resumido:** *"Escribir el metodo iniciar_sesion() con mensajes claros para el usuario."*
- **Sugerencia inicial de IA:** Retornar `"El usuario no existe"` cuando no hay coincidencia en BD y `"Contrasena incorrecta"` cuando falla el hash, sin limite de intentos.
- **Analisis tecnico:** Distinguir ambos errores permite enumeracion de cuentas (CWE-204) y la ausencia de bloqueo facilita ataques de fuerza bruta (CWE-307).
- **Decision:** **DESCARTO** los mensajes diferenciados y agrego bloqueo temporal persistente.
- **Implementacion refinada:** `servicios/auth_service.py::iniciar_sesion` devuelve siempre el mensaje generico `"Credenciales invalidas."` ante usuario inexistente, clave erronea o cuenta desactivada, y bloquea temporalmente la cuenta tras `VIAJES_AVENTURA_MAX_INTENTOS` fallos consecutivos, registrando cada evento en `auditoria_seguridad` y `logs/seguridad.log`.

### Registro IA-06 — Cierre explicito de conexiones SQLite en Windows (`Agente 2 y Agente 3 — BD / QA`)
- **Objetivo / Prompt resumido:** *"Verificar en pruebas que SQLite no almacena PII en texto plano abriendo la BD con `with sqlite3.connect(ruta) as con:`."*
- **Sugerencia inicial de IA:** Utilizar `with sqlite3.connect(ruta) as con:` asumiendo que el bloque `with` cierra el archivo al salir.
- **Analisis tecnico:** Al ejecutar las pruebas en Windows (Python 3.13), ocurrio `PermissionError [WinError 32]` durante la limpieza temporal porque `sqlite3.Connection.__exit__` solo hace `commit/rollback` y **no** cierra el descriptor de archivo.
- **Decision:** **MODIFICO** asegurando cierre deterministico de conexiones.
- **Implementacion refinada:** `GestorConexion.sesion()` usa `try / except / finally: con.close()` (`infraestructura/conexion.py`) y las inspecciones directas en `tests/test_seguridad.py` y `demo_viajes_aventura.py` envuelven la conexion con `contextlib.closing(sqlite3.connect(...))`.

### Registro IA-07 — Auditoria estatica automatizada de seguridad (`Agente 3 — Seguridad y QA`)
- **Objetivo / Prompt resumido:** *"Crear una lista manual de verificacion de seguridad para el informe final."*
- **Sugerencia inicial de IA:** Mantener un checklist estatico en Markdown revisado manualmente antes de entregar.
- **Analisis tecnico:** La revision manual es propensa a omisiones cuando el codigo evoluciona.
- **Decision:** **MODIFICO** transformando la revision en una prueba automatizada AST.
- **Implementacion refinada:** Se creo `auditar_seguridad.py` (ejecutado tambien en `tests/test_auditoria.py`), que analiza el arbol sintactico (AST) de los 29 archivos de produccion verificando cero SQL dinamico, cero `eval/exec`, cero `verify=False`, cero `shell=True`, cero `except: pass`, cero algoritmos debiles (`md5/sha1`), cero secretos literales e higiene de `.gitignore`, `.env.example` y `requirements.txt`.

---

## 3. Evaluacion de Seguridad y Matriz de Mitigacion (OWASP / CWE)

| Riesgo / Amenaza | Referencia | Control Implementado | Evidencia Verificable |
| --- | --- | --- | --- |
| Inyeccion SQL en busquedas o login | OWASP A03 / CWE-89 | 100% consultas parametrizadas `?` + verificacion AST | `auditar_seguridad.py`, `test_inyeccion_sql_no_afecta_login_ni_busqueda` |
| Robo de credenciales en BD | OWASP A02 / CWE-916 | Argon2id (64 MiB, 3 iter., sal 16 bytes, PHC) | `infraestructura/seguridad.py`, `test_argon2id_sal_unica_por_cuenta` |
| Exposicion de PII (RUT, correo, telefono) | OWASP A02 / CWE-312 | Cifrado autenticado Fernet + indice ciego HMAC-SHA256 | `repositorio/usuario_repo.py`, `test_pii_cifrada_en_sqlite_sin_texto_plano` |
| Ataques de fuerza bruta | OWASP A07 / CWE-307 | Bloqueo temporal tras N intentos fallidos + politica clave 12+ chars | `servicios/auth_service.py`, `test_bloqueo_por_fuerza_bruta` |
| Enumeracion de usuarios | OWASP A07 / CWE-204 | Mensaje generico unificado en fallos de login | `servicios/auth_service.py` |
| Escalacion de privilegios / IDOR | OWASP A01 / CWE-639 | RBAC polimorfico en cada servicio + verificacion de propiedad en reservas | `test_rbac_impide_escalacion_de_privilegios`, `test_cliente_no_puede_cancelar_reserva_ajena` |
| Fuga de secretos en repositorio | OWASP A05 / CWE-798 | `.env` en `.gitignore`, `.env.example` sin claves, fallo controlado si falta clave | `infraestructura/configuracion.py`, `test_fallo_controlado_si_falta_clave_maestra` |
| Sobreventa de cupos por concurrencia | CWE-362 | `UPDATE` condicional atomico + restriccion SQL `CHECK` | `repositorio/reserva_repo.py`, `test_reservas_atomicas_historial_sobreventa_y_cancelacion` |
| Ausencia de trazabilidad de incidentes | OWASP A09 / CWE-778 | Registro dual (`logs/seguridad.log` + tabla `auditoria_seguridad`) sin secretos | `infraestructura/auditoria.py`, `test_cambio_de_contrasena_y_auditoria` |
