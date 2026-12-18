# Guia de Defensa Argumentativa Individual — ES4 (50% de la Nota)

**Proyecto:** Viajes Aventura (TI3021 — Unidad 4)  
**Estudiante:** Benjamin Ramirez  

Esta guia te prepara para responder con seguridad tecnica las preguntas del docente en los 5 criterios individuales de la rubrica (43 puntos en total sobre 100: **4.1.1.I.4 [10]**, **4.1.2.I.8 [10]**, **4.1.3.I.12 [3]**, **4.1.4.I.16 [10]**, **4.1.5.I.19 [8]**, **4.1.5.I.20 [10]** -> en total **51 pts individuales**).

---

## 1. Demostracion en Vivo Recomendada (3 minutos)

Ejecuta estos tres comandos frente al docente desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe auditar_seguridad.py
.\.venv\Scripts\python.exe demo_viajes_aventura.py
```

Que demuestra cada uno:
1. **22 pruebas unitarias e integracion aprobadas** (POO, CRUD, seguridad, SQLi, bloqueo, RBAC, auditoria).
2. **Auditoria AST con 0 hallazgos** en los 29 archivos del proyecto.
3. **Flujo completo de Viajes Aventura** desde registro cifrado hasta reserva atomica, prevencion de sobreventa, cancelacion con restauracion de cupos, bloqueo de fuerza bruta y eventos en auditoria.

---

## 2. Respuestas Clave por Criterio Individual

### A. Alineacion Requerimientos ↔ Problematica (4.1.1.I.4 — 10 pts)
- **Pregunta tipica:** *"¿Como garantizas que tus requerimientos resuelven los 5 problemas de Viajes Aventura?"*
- **Respuesta estructurada:**
  1. *Falta de control de destinos* → **RF-01 a RF-04** (CRUD completo + proteccion referencial impidiendo borrar destinos en uso).
  2. *Dificultad en gestion de paquetes* → **RF-05 a RF-08** (relacion N:M `paquete_destinos`, fechas validadas, calculo automatico de costo por destinos + margen + politica de precio, consulta de disponibilidad).
  3. *Problemas en registro y seguimiento de reservas* → **RF-09 a RF-12** (autenticacion obligatoria, transaccion atomica de cupos, historial por cliente y cancelacion con restauracion de cupos).
  4. *Riesgos con datos sensibles* → **RF-13 a RF-15 y RNF-01 a RNF-04** (Argon2id, Fernet para correo/RUT/telefono, indice ciego HMAC, bloqueo de fuerza bruta, auditoria).
  5. *Procesos manuales ineficientes* → **RNF-05 a RNF-08** (persistencia SQLite WAL, CLI estructurada, calculo automatico sin planillas manuales).

### B. Coherencia y Trazabilidad Requerimientos ↔ BPMN ↔ UML ↔ Codigo (4.1.2.I.8 — 10 pts)
- **Pregunta tipica:** *"Muestrame un requerimiento y sigue su rastro desde el diagrama hasta el codigo."*
- **Ejemplo ganador (Reserva con calculo de costos):**
  - **Requerimiento:** `RF-08` (calculo de costos) + `RF-10` (realizar reserva persistente).
  - **Caso de Uso:** `CU-04` (Cotizar paquete) `<<include>>` `CU-10` (Calcular costo y politica) y `CU-05` (Realizar reserva) `<<include>>` `CU-11` (Validar acceso y cupos).
  - **BPMN:** `bpmn_reserva.png` — carril Cliente confirma reserva → carril Sistema calcula con `PoliticaPrecio` y evalua compuerta XOR `¿Cupos disponibles?` → carril BD ejecuta transaccion atomica.
  - **UML Clases:** `Cliente (1) -> (0..*) Reserva (0..*) -> (1) PaqueteTuristico <>- (1..*) Destino` y `PaqueteTuristico -> (1) PoliticaPrecio`.
  - **Tabla BD:** `reservas` + `paquetes` + `paquete_destinos` + `destinos`.
  - **Codigo Python:** `dominio/paquete.py`, `dominio/politica_precio.py`, `servicios/reserva_service.py`, `repositorio/reserva_repo.py::crear_atomica`.
  - **Prueba:** `tests/test_persistencia_crud.py::test_reservas_atomicas_historial_sobreventa_y_cancelacion`.

### C. Planificacion Agil, Arquitectura y Equipo Multi-Agente (4.1.3.I.12 — 3 pts)
- **Pregunta tipica:** *"¿Como aplicaste metodologia agil y organizaste la arquitectura trabajando solo?"*
- **Respuesta:** Asumi el rol humano de **Lider de Proyecto, Product Owner y Revisor Tecnico**, coordinando **3 perfiles de agentes IA especializados** que simularon los integrantes de un equipo real:
  1. **Agente 1 (Analista/Modelado):** borradores de RF/RNF, BPMN 2.0, Casos de Uso, UML y DER.
  2. **Agente 2 (Backend POO/BD):** capas `dominio/`, `repositorio/`, `servicios/`, `cli/` y `db/schema.sql`.
  3. **Agente 3 (Seguridad/QA):** analisis OWASP/CWE, 22 pruebas `unittest` y auditoria AST (`auditar_seguridad.py`).
  El trabajo se ejecuto en **4 Sprints semanales** (Semanas 15–18) sobre una **arquitectura limpia en 5 capas** (`docs/diagramas/arquitectura_sistema.png`), aplicando puertas de calidad (DoD) donde yo revise, modifique o descarte cada salida antes de integrarla.

### D. Pilares de POO en el Codigo (4.1.4.G.13)
- **Encapsulamiento:** atributos privados `_costo_base`, `_rut`, `_destinos` (expuesto como `tuple` inmutable) con `@property` que validan antes de asignar.
- **Abstraccion:** `Usuario(ABC)`, `PoliticaPrecio(ABC)` y `RepositorioBase(ABC, Generic[T])` con metodos `@abstractmethod`.
- **Herencia:** `Cliente(Usuario)`, `Administrador(Usuario)` y las tres politicas `PrecioEstandar`, `PrecioTemporadaAlta`, `PrecioGrupo`.
- **Polimorfismo:** `usuario.puede_ejecutar(permiso)` delega a `obtener_permisos()` segun el rol concreto; `paquete.calcular_precio_total(n)` delega a `politica_precio.calcular_total(...)` sin condicionales `if/elif`.

### E. Uso Critico de IA (4.1.4.I.16 — 10 pts)
- **Pregunta tipica:** *"Dame un ejemplo real donde descartaste o modificaste lo que sugirio la IA."*
- **Tres ejemplos concretos de `docs/bitacora_ia.md`:**
  1. **Descarte SHA-256** para contrasenas → reemplace por **Argon2id** (`cryptography`).
  2. **Modifique el registro de reservas** de `SELECT + UPDATE` separado a un **`UPDATE` condicional atomico** (`WHERE cupos_disponibles >= ?`) para eliminar la condicion de carrera TOCTOU.
  3. **Modifique el almacenamiento de correo** de texto plano a **Fernet + indice ciego HMAC-SHA256** para mantener login y unicidad sin guardar correos en claro en SQLite.

### F. Proteccion de Datos Sensibles y Evaluacion de Seguridad (4.1.5.I.19 [8] & 4.1.5.I.20 [10])
- **Por que Argon2id para claves y Fernet para PII:** Las contrasenas nunca necesitan recuperarse (hash unidireccional lento con memoria de 64 MiB y sal de 16 bytes), mientras que el correo, RUT y telefono si deben mostrarse al administrador o usuario autorizado, por lo que requieren cifrado autenticado reversible (**Fernet**: AES-128-CBC + HMAC-SHA256) cuya clave vive solo en `.env` (excluido en `.gitignore`).
- **Por que indice ciego HMAC-SHA256:** Permite buscar `WHERE correo_indice = ?` y garantizar unicidad sin exponer correos en texto plano en SQLite.
- **Como auditas que no haya regresiones:** `auditar_seguridad.py` analiza el AST de los 29 archivos `.py` verificando cero SQL dinamico, cero `eval/exec`, cero `except: pass`, cero secretos literales y verificacion de dependencias oficiales (`cryptography`, `python-dotenv`).
