# Informe Tecnico — Evaluacion Sumativa 4 (ES4)
## Sistema de Gestion de Agencia de Viajes "Viajes Aventura"

- **Institucion:** INACAP — Area Academica Tecnologias de Informacion y Ciberseguridad
- **Carrera:** Analista Programador
- **Asignatura:** Programacion Orientada a Objetos Seguro (TI3021)
- **Unidad:** Unidad 4 — Unidad Integradora de la Competencia (30%)
- **Estudiante:** Benjamin Ramirez (desarrollo individual)
- **Fecha:** 18 de diciembre de 2026

---

## Resumen Ejecutivo

El presente informe documenta el analisis, modelado, planificacion agil, implementacion orientada a objetos, persistencia relacional y controles de seguridad desarrollados para la agencia de viajes **"Viajes Aventura"**. La solucion fue construida en **Python 3** con interfaz de **consola CLI**, base de datos **SQLite 3** normalizada (6 tablas, llaves foraneas activas, modo WAL y transacciones atomicas) y librerias oficiales de seguridad (`cryptography` y `python-dotenv`).

El sistema cumple con el 100% de los criterios de la rubrica integrada: 16 requerimientos funcionales y 10 no funcionales trazados hasta el codigo y las pruebas, 2 diagramas BPMN 2.0, diagrama de Casos de Uso, diagrama de Clases UML aplicando los cuatro pilares de POO (encapsulamiento, abstraccion, herencia y polimorfismo), modelo relacional, planificacion agil de 4 sprints, 22 pruebas automatizadas aprobadas y auditoria estatica AST con **0 hallazgos de seguridad** en 29 archivos.

---

## 1. Analisis de la Problematica y Requerimientos (Criterio 4.1.1)

### 1.1 Contexto y Problematicas Identificadas

La agencia emprendedora **Viajes Aventura** opera sin un sistema informatizado, originando cinco problemas criticos de negocio:

- **P1 — Falta de control de destinos:** no existe un catalogo centralizado de destinos, actividades ni costos base vigentes.
- **P2 — Dificultades en gestion de paquetes turisticos:** armar paquetes combinando multiples destinos, fechas, cupos y costos se realiza de forma manual y propensa a errores de calculo.
- **P3 — Problemas en registro y seguimiento de reservas:** ausencia de control atomico de disponibilidad, riesgo de sobreventa e inexistencia de historial confiable por cliente.
- **P4 — Riesgos en datos sensibles de clientes:** credenciales, correos, RUT y telefonos expuestos sin cifrado ni control de acceso.
- **P5 — Procesos manuales ineficientes:** alta carga operativa, falta de trazabilidad de cambios y demoras al cotizar o confirmar reservas.

### 1.2 Criterios de Clasificacion y Priorizacion (4.1.1.G.2)

Los requerimientos se clasifican en **Funcionales (RF)** por modulo de negocio (*Destinos, Paquetes, Reservas, Seguridad*) y **No Funcionales (RNF)** segun **ISO/IEC 25010** (*Seguridad, Integridad, Usabilidad, Mantenibilidad, Rendimiento, Portabilidad*). Se priorizan con **MoSCoW** considerando riesgo de negocio, dependencia tecnica y valor operativo:
- **Must (M):** indispensable para operar de forma segura y cumplir el alcance minimo viable.
- **Should (S):** alto valor operativo y de calidad, incorporado dentro del ciclo de 4 semanas.
- **Could (C):** mejora complementaria que potencia la experiencia sin bloquear el nucleo.

### 1.3 Requerimientos Funcionales (4.1.1.G.1 y 4.1.1.G.3)

| ID | Nombre | Modulo | Prio. | Actor | Descripcion y Criterio de Aceptacion |
| --- | --- | --- | --- | --- | --- |
| RF-01 | Registrar destino | Destinos | Must | Admin | Registrar nombre, pais, ciudad, descripcion, actividades y costo base (>0). Rechaza duplicados `(nombre, pais, ciudad)`. |
| RF-02 | Modificar destino | Destinos | Must | Admin | Actualizar atributos de un destino existente preservando validaciones e integridad de ID. |
| RF-03 | Eliminar destino | Destinos | Must | Admin | Eliminar un destino solo si no esta vinculado a paquetes activos; en caso contrario informa rechazo controlado. |
| RF-04 | Listar y buscar destinos | Destinos | Must | Admin / Cliente | Listar destinos disponibles y filtrar por texto (nombre, pais, ciudad o actividad) con SQL parametrizado. |
| RF-05 | Crear paquete multidestino | Paquetes | Must | Admin | Combinar 1..N destinos activos con fecha inicio/fin (`fin >= inicio`), cupos totales, margen y politica de precio. |
| RF-06 | Modificar y eliminar paquete | Paquetes | Must | Admin | Actualizar atributos/destinos sin reducir cupos por debajo de los ya reservados; impedir borrado si posee reservas. |
| RF-07 | Consultar disponibilidad | Paquetes | Must | Admin / Cliente | Filtrar paquetes activos con `cupos_disponibles >= personas` y fechas vigentes o rango solicitado. |
| RF-08 | Calcular costos del paquete | Paquetes | Must | Admin / Cliente | Calcular automaticamente `costo_destinos + margen_agencia` y aplicar polimorficamente `PoliticaPrecio` (estandar, temporada alta +15%, grupo -10% desde 4 personas). |
| RF-09 | Registro y autenticacion | Reservas / Seg. | Must | Cliente / Admin | Permitir registro de clientes y login por usuario o correo con verificacion Argon2id y sesion por rol. |
| RF-10 | Realizar reserva atomica | Reservas | Must | Cliente | Confirmar reserva descontando cupos y registrando codigo unico `VA-XXXXXXXX` en una unica transaccion atomica. |
| RF-11 | Consultar historial de reservas | Reservas | Must | Cliente / Admin | Cliente visualiza solo su historial; Administrador consulta todas las reservas del sistema. |
| RF-12 | Cancelar reserva con devolucion | Reservas | Should | Cliente / Admin | Cambiar estado a `CANCELADA` (evitando doble cancelacion) y restaurar cupos atomicamente al paquete. |
| RF-13 | Control de acceso por rol (RBAC) | Seguridad | Must | Sistema | Verificar permiso especifico en cada servicio (`Usuario.puede_ejecutar`) rechazando escalacion de privilegios e IDOR. |
| RF-14 | Gestion de usuarios y cambio de clave | Seguridad | Should | Admin / Usuario | Permitir rotacion segura de contrasena y activacion/desactivacion de cuentas (impidiendo auto-desactivacion del admin). |
| RF-15 | Registro y consulta de auditoria | Seguridad | Should | Admin / Sistema | Registrar eventos criticos (login, bloqueos, CRUD, reservas) en log y BD sin exponer claves ni PII. |
| RF-16 | Inicializacion segura del entorno | Sistema | Could | Admin | Subcomandos `configurar` y `alta-admin` para generar `.env` con clave Fernet unica e inicializar el esquema SQLite. |

### 1.4 Requerimientos No Funcionales (4.1.1.G.1 y 4.1.1.G.3)

| ID | Categoria (ISO 25010) | Prio. | Especificacion y Metrica Verificable |
| --- | --- | --- | --- |
| RNF-01 | Seguridad — Contrasenas | Must | Hashing irreversible **Argon2id** (`cryptography`, 64 MiB, 3 iter., sal 16 bytes, formato PHC) y politica de 12-128 caracteres con 4 clases. |
| RNF-02 | Seguridad — PII en reposo | Must | Cifrado autenticado **Fernet** (AES-128-CBC + HMAC-SHA256) sobre `correo`, `rut` y `telefono`, mas indice ciego **HMAC-SHA256** para busqueda sin texto plano. |
| RNF-03 | Seguridad — Fuerza bruta y enumeracion | Must | Bloqueo temporal tras `N=5` intentos fallidos consecutivos y mensaje generico unificado `"Credenciales invalidas."`. |
| RNF-04 | Seguridad — Inyeccion SQL y secretos | Must | 100% consultas parametrizadas (`?`), `.env` excluido en `.gitignore`, 0 hallazgos en `auditar_seguridad.py` (AST). |
| RNF-05 | Integridad — Persistencia | Must | SQLite 3 con `PRAGMA foreign_keys = ON`, modo WAL, restricciones `CHECK`/`UNIQUE` y rollback automatico ante errores. |
| RNF-06 | Validacion de entradas | Must | Validacion estricta en dominio: RUT chileno modulo 11, formato de correo, telefono, fechas ISO y rangos enteros positivos. |
| RNF-07 | Usabilidad — Interfaz CLI | Should | Menus claros por rol, montos formateados en CLP, entrada de contrasena oculta (`getpass`) y mensajes de error comprensibles sin trazas crudas. |
| RNF-08 | Mantenibilidad — POO y arquitectura | Must | Separacion en capas (`dominio`, `infraestructura`, `repositorio`, `servicios`, `cli`) aplicando los 4 pilares POO y tipado estatico. |
| RNF-09 | Confiabilidad — Pruebas | Should | Suite automatizada `unittest` con >= 20 pruebas cubriendo dominio, CRUD, seguridad y auditoria, 100% aprobadas. |
| RNF-10 | Portabilidad — Dependencias | Should | Ejecutable en Windows y Linux con Python >= 3.11 usando unicamente librerias oficiales verificadas en PyPI (`cryptography`, `python-dotenv`). |

### 1.5 Matriz de Alineacion Problematica ↔ Requerimientos (4.1.1.I.4)

| Problematica del Cliente (Viajes Aventura) | Requerimientos Funcionales | Requerimientos No Funcionales | Solucion Verificada |
| --- | --- | --- | --- |
| P1. Falta de control de destinos disponibles | RF-01, RF-02, RF-03, RF-04 | RNF-05, RNF-06, RNF-08 | Catalogo CRUD con unicidad `(nombre, pais, ciudad)` y proteccion referencial `ON DELETE RESTRICT`. |
| P2. Dificultades en gestion de paquetes | RF-05, RF-06, RF-07, RF-08 | RNF-05, RNF-06, RNF-08 | Relacion N:M `paquete_destinos`, fechas validadas y calculo polimorfico via `PoliticaPrecio`. |
| P3. Problemas en registro y seguimiento de reservas | RF-09, RF-10, RF-11, RF-12 | RNF-05, RNF-07, RNF-09 | Transaccion atomica anti-sobreventa, codigo unico `VA-*`, historial y cancelacion con restauracion de cupos. |
| P4. Riesgos en datos sensibles de clientes | RF-09, RF-13, RF-14, RF-15 | RNF-01, RNF-02, RNF-03, RNF-04 | Argon2id + Fernet + indice ciego HMAC-SHA256 + RBAC + bloqueo + auditoria sanitizada. |
| P5. Procesos manuales ineficientes | RF-04, RF-07, RF-08, RF-16 | RNF-07, RNF-09, RNF-10 | CLI automatizada con cotizacion inmediata, setup reproducible y BD local sin servidor externo. |

---

## 2. Modelado de la Solucion: BPMN, UML y Datos (Criterio 4.1.2)

### 2.1 Diagramas de Procesos de Negocio — BPMN 2.0 (4.1.2.G.5)

1. **Proceso de Autenticacion y Reserva de Paquete Turistico** (`docs/diagramas/bpmn_reserva.png`): modela los tres carriles (*Cliente*, *Sistema Viajes Aventura*, *Base de Datos SQLite*), incluyendo verificacion Argon2id con indice ciego HMAC, compuerta exclusiva de acceso, calculo de costos con `PoliticaPrecio`, compuerta exclusiva de disponibilidad de cupos y transaccion atomica de reserva con auditoria.
2. **Proceso de Gestion de Destinos y Paquetes Turisticos** (`docs/diagramas/bpmn_gestion_paquetes.png`): modela el flujo administrativo protegido por RBAC (`paquetes.gestionar`), registro/actualizacion de destinos, validacion de fechas/cupos y persistencia relacional N:M en `paquetes` y `paquete_destinos`.

### 2.2 Diagrama de Casos de Uso UML (4.1.2.G.6)

El diagrama `docs/diagramas/casos_de_uso.png` representa a los actores **Cliente** y **Administrador** interactuando con el limite del **Sistema Viajes Aventura** a traves de 13 casos de uso (`CU-01` a `CU-13`), destacando relaciones `<<include>>` hacia `CU-10: Calcular costo y politica` y `CU-11: Validar acceso y cupos`.

### 2.3 Diagrama de Clases UML y Modelo Relacional (4.1.2.G.7)

- **Diagrama de Clases UML** (`docs/diagramas/diagrama_clases.png`): modela fielmente las clases de produccion aplicando **abstraccion** (`Usuario`, `PoliticaPrecio`, `RepositorioBase<T>`), **herencia** (`Cliente`/`Administrador`, `PrecioEstandar`/`PrecioTemporadaAlta`/`PrecioGrupo`), **polimorfismo** (`obtener_permisos()`, `mostrar_resumen()`, `calcular_total()`), **encapsulamiento** (atributos privados con `@property`) y **agregacion** (`PaqueteTuristico` 0..* <>--- 1..* `Destino`).
- **Modelo Relacional SQLite 3** (`docs/diagramas/modelo_tablas.png`): traduce el diseno orientado a objetos en 6 tablas normalizadas (`usuarios`, `destinos`, `paquetes`, `paquete_destinos`, `reservas`, `auditoria_seguridad`) con llaves primarias, foraneas, restricciones `CHECK` e indices.

### 2.4 Matriz de Trazabilidad Completa (4.1.2.I.8)

| Prob. | RF / RNF | Caso de Uso | BPMN | Clases UML | Tablas BD | Modulos Python | Pruebas |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | RF-01..04, RNF-06 | CU-03, CU-08 | Gestion Paquetes | `Destino`, `RepositorioBase` | `destinos` | `dominio/destino.py`, `repositorio/destino_repo.py`, `servicios/destino_service.py` | `test_crud_completo_destinos_y_proteccion_referencial` |
| P2 | RF-05..08, RNF-08 | CU-03, CU-04, CU-09, CU-10 | Gestion Paquetes | `PaqueteTuristico`, `PoliticaPrecio` + subclases | `paquetes`, `paquete_destinos` | `dominio/paquete.py`, `dominio/politica_precio.py`, `repositorio/paquete_repo.py`, `servicios/paquete_service.py` | `test_encapsulamiento_y_polimorfismo_precios_paquete`, `test_crud_paquetes_disponibilidad_y_calculo_costos` |
| P3 | RF-10..12, RNF-05 | CU-05, CU-06, CU-07, CU-11, CU-12 | Autenticacion y Reserva | `Reserva`, `Cliente`, `PaqueteTuristico` | `reservas`, `paquetes` | `dominio/reserva.py`, `repositorio/reserva_repo.py`, `servicios/reserva_service.py` | `test_reservas_atomicas_historial_sobreventa_y_cancelacion`, `test_cliente_no_puede_cancelar_reserva_ajena` |
| P4 | RF-09, RF-13..15, RNF-01..04 | CU-01, CU-02, CU-11, CU-13 | Ambos BPMN | `Usuario`, `Cliente`, `Administrador`, `ProtectorDatos` | `usuarios`, `auditoria_seguridad` | `dominio/usuario.py`, `infraestructura/seguridad.py`, `infraestructura/auditoria.py`, `servicios/auth_service.py` | `tests/test_seguridad.py` (9 pruebas), `tests/test_auditoria.py` |
| P5 | RF-16, RNF-07, RNF-10 | Todos | Ambos BPMN | `ContenedorAplicacion`, `InterfazConsola` | Todas | `main.py`, `cli/interfaz.py`, `infraestructura/configuracion.py`, `demo_viajes_aventura.py` | `test_fallo_controlado_si_falta_clave_maestra` + ejecucion demo |

---

## 3. Planificacion Agil del Proyecto (Criterio 4.1.3)

### 3.1 Roles Agiles y Simulacion de Equipo con Agentes Especializados (4.1.3.G.9)

Dado que el proyecto fue ejecutado en modalidad individual por **Benjamin Ramirez**, se aplico un modelo agil de **gobierno humano multi-agente** en el que el estudiante ejerce como **Lider de Proyecto, Product Owner y Revisor Tecnico Final**, coordinando **tres perfiles de agentes de IA especializados** que simulan los roles de un equipo de 3 integrantes. Ningun artefacto propuesto por un agente se integra al repositorio sin revision critica, validacion de pruebas y aprobacion explicita del estudiante:

| Rol / Agente | Quien lo ejerce | Foco de Trabajo Simulado | Control de Calidad y Aprobacion Humana |
| --- | --- | --- | --- |
| **Lider de Proyecto / Product Owner / Scrum Master** | **Benjamin Ramirez (Humano)** | Vision de negocio, priorizacion MoSCoW, planificacion de sprints, comunicacion docente, validacion final y defensa individual. | Define prompts acotados, revisa coherencia contra la rubrica y decide *Acepto / Modifico / Descarto* en cada entrega. |
| **Agente 1 — Analista de Requerimientos y Modelado** | Agente IA (simula Integrante 1) | Levantamiento formal de 16 RF y 10 RNF, trazabilidad y borradores de diagramas BPMN 2.0, Casos de Uso, Clases UML y DER. | Benjamin verifica cobertura total de las 5 problematicas, inspecciona visualmente los 6 diagramas y corrige cruces o inconsistencias. |
| **Agente 2 — Desarrollador Backend POO y Persistencia** | Agente IA (simula Integrante 2) | Propuestas de implementacion en 5 capas (`dominio`, `repositorio`, `servicios`, `cli`) y esquema SQLite (`db/schema.sql`). | Benjamin refina la arquitectura POO (ABC + Strategy), impone transacciones atomicas anti-sobreventa y corrige cierre de SQLite en Windows. |
| **Agente 3 — Especialista en Seguridad, QA y Auditoria** | Agente IA (simula Integrante 3) | Analisis de amenazas OWASP/CWE, suite de 22 pruebas `unittest`, demostracion integral y auditoria estatica AST (`auditar_seguridad.py`). | Benjamin rechaza hashing debil (SHA-256), adopta Argon2id + Fernet + indice ciego HMAC-SHA256 y exige 0 hallazgos AST antes de cerrar cada sprint. |

Este esquema conserva la separacion de responsabilidades de un equipo Scrum real de 2 a 3 personas y garantiza trazabilidad completa entre cada sprint, el agente consultado y el refinamiento tecnico propio (ver `docs/bitacora_ia.md`).

### 3.2 Product Backlog Priorizado (4.1.3.G.10)

| ID | Historia de Usuario | Prio. | SP | RF / RNF | Criterio de Aceptacion Verificable |
| --- | --- | --- | --- | --- | --- |
| HU-01 | Como PO quiero levantar RF y RNF priorizados para alinear el alcance con Viajes Aventura. | Must | 3 | RF-01..16, RNF-01..10 | Documento con 16 RF, 10 RNF y matriz de alineacion. |
| HU-02 | Como arquitecto quiero modelar BPMN, Casos de Uso, Clases UML y DER para guiar el codigo. | Must | 5 | RNF-08 | 5 diagramas nitidos con trazabilidad completa. |
| HU-03 | Como admin quiero inicializar `.env` y el esquema SQLite sin claves embebidas. | Must | 3 | RF-16, RNF-04, RNF-05 | `python main.py configurar` crea `.env` unico y 6 tablas con FK. |
| HU-04 | Como usuario quiero registrarme y autenticarme con Argon2id y proteccion PII. | Must | 8 | RF-09, RNF-01, RNF-02 | Contrasena `$argon2id$`, PII cifrada con Fernet e indice ciego HMAC. |
| HU-05 | Como oficial de seguridad quiero bloqueo por fuerza bruta y RBAC polimorfico. | Must | 5 | RF-13, RNF-03 | Bloqueo tras N intentos y rechazo `ErrorAutorizacion` en accesos indebidos. |
| HU-06 | Como admin quiero crear, modificar, listar y eliminar destinos con integridad referencial. | Must | 5 | RF-01..04, RNF-06 | CRUD completo + rechazo al borrar destino usado en paquete. |
| HU-07 | Como admin quiero crear y mantener paquetes combinando multiples destinos y fechas. | Must | 8 | RF-05, RF-06, RNF-05 | Relacion N:M persistida, validacion `fecha_fin >= fecha_inicio` y cupos. |
| HU-08 | Como cliente/admin quiero consultar disponibilidad y cotizar paquetes segun politica de precio. | Must | 5 | RF-07, RF-08, RNF-08 | Filtrado por cupos/fechas y calculo polimorfico (`estandar`, `temporada_alta`, `grupo`). |
| HU-09 | Como cliente quiero reservar un paquete descontando cupos atomicamente. | Must | 8 | RF-10, RNF-05 | Transaccion atomica genera codigo `VA-*` e impide sobreventa. |
| HU-10 | Como cliente/admin quiero ver historial de reservas y cancelar devolviendo cupos. | Should | 5 | RF-11, RF-12, RF-13 | Historial filtrado por rol, cancelacion propia/admin y restauracion de cupos. |
| HU-11 | Como usuario quiero cambiar mi contrasena y como admin activar/desactivar cuentas. | Should | 3 | RF-14, RNF-01 | Rotacion Argon2id validando clave actual; admin no puede auto-desactivarse. |
| HU-12 | Como admin quiero consultar un registro sanitizado de auditoria de seguridad. | Should | 3 | RF-15, RNF-04 | Eventos registrados en `logs/seguridad.log` y `auditoria_seguridad` sin PII. |
| HU-13 | Como usuario final quiero operar todo el sistema desde una CLI clara y segura. | Must | 5 | RNF-07 | Menus diferenciados por rol, claves ocultas con `getpass` y formato CLP. |
| HU-14 | Como QA quiero una suite de pruebas automatizadas y auditoria estatica AST. | Must | 5 | RNF-04, RNF-09 | 22 pruebas aprobadas y 0 hallazgos en `auditar_seguridad.py`. |
| HU-15 | Como desarrollador quiero documentar criticamente las decisiones tomadas con apoyo de IA. | Must | 3 | Criterio 4.1.4.I.16 | `docs/bitacora_ia.md` con 7 registros Acepto/Modifico/Descarto y matriz OWASP. |
| HU-16 | Como estudiante quiero consolidar el Informe Tecnico (MD/DOCX/PDF) y guia de defensa. | Must | 5 | Evidencias ES4 | Informe completo embebiendo diagramas + guia de defensa individual. |

### 3.3 Sprint Backlogs (4.1.3.G.11)

| Sprint | Semana | Objetivo del Sprint | Historias (SP) | Tareas Tecnicas Clave | Definition of Done (DoD) |
| --- | --- | --- | --- | --- | --- |
| Sprint 1 | Semana 15 | Analisis, modelado y base segura | HU-01, HU-02, HU-03 (11 SP) | Levantamiento RF/RNF, diagramas BPMN/UML/DER, `db/schema.sql`, `.env.example`, `.gitignore`, `configuracion.py`. | Diagramas trazados 1:1 con RF/RNF; BD inicializa sin errores. |
| Sprint 2 | Semana 16 | Dominio POO, autenticacion y seguridad | HU-04, HU-05, HU-06 (18 SP) | `dominio/` (Usuario ABC, PoliticaPrecio ABC, validaciones RUT/clave), `seguridad.py` (Argon2id+Fernet+HMAC), `usuario_repo.py`, `destino_repo.py`, `auth_service.py`, `destino_service.py`. | Login seguro, bloqueo activo, PII cifrada verificada en SQLite, CRUD destinos operativo. |
| Sprint 3 | Semana 17 | Nucleo de paquetes, reservas y auditoria | HU-07, HU-08, HU-09, HU-10, HU-11, HU-12 (32 SP) | `paquete_repo.py` (N:M), `reserva_repo.py` (atomico), `paquete_service.py`, `reserva_service.py`, `auditoria.py`, politicas de precio. | Cero sobreventa comprobada, historial y cancelacion operativos, auditoria dual activa. |
| Sprint 4 | Semana 18 | CLI final, QA, auditoria AST, IA e informe | HU-13, HU-14, HU-15, HU-16 (18 SP) | `cli/interfaz.py`, `main.py`, `demo_viajes_aventura.py`, 22 pruebas `unittest`, `auditar_seguridad.py`, `bitacora_ia.md`, informe DOCX/PDF y guia de defensa. | 22/22 pruebas OK, 0 hallazgos AST, informe y defensa listos antes del plazo AAI. |

### 3.4 Cronograma, Entregables y Gestion de Riesgos (4.1.3.I.12)

| Semana | Hito / Entregable Principal | Riesgo Identificado | Mitigacion Aplicada |
| --- | --- | --- | --- |
| Semana 15 | Especificacion RF/RNF + 5 diagramas BPMN/UML/DER + `schema.sql` | Desalineacion entre diagramas y codigo final | Revisar trazabilidad al cierre de cada sprint y generar diagramas desde script versionado. |
| Semana 16 | Modulo de autenticacion segura + CRUD Destinos + pruebas de seguridad | Almacenamiento debil de credenciales o fuga de `.env` | Adopcion temprana de `cryptography` (Argon2id/Fernet) y `.gitignore` desde el dia 1. |
| Semana 17 | CRUD Paquetes N:M + Reservas atomicas + Auditoria | Sobreventa de cupos o bloqueo de archivo SQLite en Windows | `UPDATE` condicional atomico + `finally: con.close()` / `contextlib.closing()`. |
| Semana 18 | CLI completa + 22 pruebas + Auditoria AST (0 hallazgos) + Informe DOCX/PDF + Defensa | Falla de ultimo minuto al subir a AAI (cierre 23:00 hrs) | Congelar codigo 24h antes, ejecutar demo reproducible y validar archivos finales. |

---

## 4. Implementacion en Python, POO y Persistencia (Criterio 4.1.4)

### 4.1 Plan de Arquitectura en 5 Capas y Decisiones Tecnicas

El diseno arquitectonico del sistema se documenta en `docs/diagramas/arquitectura_sistema.png` (**Figura 6**). Se adopto una **arquitectura limpia en cinco capas desacopladas** con inyeccion de dependencias centralizada en `ContenedorAplicacion` (`cli/interfaz.py`), separando estrictamente la presentacion, las reglas de negocio, el modelo POO, la persistencia y la seguridad:

| Capa | Modulos del Repositorio | Responsabilidad Principal | Regla de Dependencia |
| --- | --- | --- | --- |
| 1. Presentacion (CLI) | `main.py`, `cli/interfaz.py` | Menus por rol (`Administrador` / `Cliente`), captura segura de claves (`getpass`), formato CLP y captura limpia de errores. | Invoca solo a `servicios/`. |
| 2. Servicios | `servicios/auth_service.py`, `destino_service.py`, `paquete_service.py`, `reserva_service.py` | Orquestacion de casos de uso, validacion RBAC (`exigir_permiso`), bloqueo por fuerza bruta y registro de auditoria. | Usa `dominio/`, `repositorio/` e `infraestructura/`. |
| 3. Dominio (POO) | `dominio/usuario.py`, `politica_precio.py`, `destino.py`, `paquete.py`, `reserva.py`, `validaciones.py`, `excepciones.py` | Entidades del negocio, 4 pilares de POO, validacion RUT modulo 11, politicas de precio y reglas puras. | Independiente de SQLite y CLI (cero acoplamiento a BD). |
| 4. Repositorios | `repositorio/base.py`, `usuario_repo.py`, `destino_repo.py`, `paquete_repo.py`, `reserva_repo.py`, `auditoria_repo.py` | Patron Repository sobre SQLite con SQL 100% parametrizado (`?`), relacion N:M y reservas atomicas. | Traduce filas SQL ↔ entidades de `dominio/`. |
| 5. Infraestructura | `infraestructura/configuracion.py`, `seguridad.py`, `conexion.py`, `auditoria.py`, `db/schema.sql` | Carga fail-fast de `.env`, Argon2id/Fernet/HMAC, sesiones transaccionales SQLite (WAL + FK) y log dual. | Unica capa que toca sistema de archivos, `.env` y criptografia. |

- **SQLite 3** como motor relacional: ofrece integridad referencial (`PRAGMA foreign_keys = ON`), transacciones ACID con modo WAL, restricciones `CHECK`/`UNIQUE` y despliegue inmediato sin dependencias de servidor externo para la evaluacion.
- **Interfaz de Consola CLI:** facilita un codigo limpio, legible y auditado, con entrada oculta de contrasenas (`getpass`), menus especificos por rol y cero superficie de ataque web innecesaria (XSS/CSRF).

### 4.2 Aplicacion Explicita de los 4 Pilares de POO (4.1.4.G.13)

1. **Encapsulamiento:** todas las entidades (`Usuario`, `Destino`, `PaqueteTuristico`, `Reserva`) protegen su estado interno (`_costo_base`, `_rut`, `_destinos`) mediante `@property` que validan reglas de dominio antes de mutar el estado; `PaqueteTuristico.destinos` retorna una `tuple` inmutable.
2. **Abstraccion:** tres clases base abstractas (`abc.ABC` + `@abstractmethod`): `Usuario` (`dominio/usuario.py`), `PoliticaPrecio` (`dominio/politica_precio.py`) y `RepositorioBase[T]` (`repositorio/base.py`).
3. **Herencia:** `Cliente(Usuario)` y `Administrador(Usuario)` especializan atributos y permisos; `PrecioEstandar`, `PrecioTemporadaAlta` y `PrecioGrupo` heredan de `PoliticaPrecio`.
4. **Polimorfismo:** `Usuario.puede_ejecutar(permiso)` delega a `obtener_permisos()` de cada subclase; `PaqueteTuristico.calcular_precio_total(n)` delega a `PoliticaPrecio.calcular_total(...)` sin estructuras condicionales rigidas.

### 4.3 Persistencia y CRUD Operativo (4.1.4.G.14 y 4.1.4.G.15)

- **Destinos (`ServicioDestinos` + `DestinoRepositorio`):** crear, listar/buscar, modificar y eliminar (con `ON DELETE RESTRICT` protegiendo destinos asociados a paquetes).
- **Paquetes Turisticos (`ServicioPaquetes` + `PaqueteRepositorio`):** crear combinando 1..N destinos en `paquete_destinos`, consultar disponibilidad por cupos y fechas, cotizar dinamicamente, modificar (impidiendo reducir cupos bajo los reservados) y eliminar (si no posee reservas).
- **Reservas (`ServicioReservas` + `ReservaRepositorio`):** creacion atomica (`UPDATE paquetes ... WHERE cupos_disponibles >= ?` + `INSERT INTO reservas`), historial filtrado por cliente o vista global de administrador, y cancelacion atomica con devolucion de cupos (`MIN(cupos_totales, cupos_disponibles + ?)`).
- **Verificacion automatizada:** `python -m unittest discover -s tests -v` ejecuta **22 pruebas** (8 de dominio POO, 4 de integracion CRUD, 9 de seguridad y 1 de auditoria estatica) con resultado **22 OK / 0 fallos**, complementadas por `demo_viajes_aventura.py`.

---

## 5. Seguridad de Acceso, Proteccion de Datos y Evaluacion (Criterio 4.1.5)

### 5.1 Autenticacion con Librerias Oficiales y Validacion Rigurosa (4.1.5.G.17 y 4.1.5.G.18)

- **Dependencias oficiales PyPI:** unicamente `cryptography` (51.0.1) y `python-dotenv` (1.2.4), verificadas en `requirements.txt`.
- **Argon2id:** deriva hashes en formato estandar PHC (`$argon2id$v=19$m=65536,t=3,p=1$...`) con sal aleatoria de 16 bytes (`os.urandom(16)`). Dos cuentas con la misma contrasena producen hashes completamente distintos.
- **Validacion estricta:** politica de contrasenas de 12 a 128 caracteres con mayuscula, minuscula, digito, simbolo y sin espacios; validacion de RUT chileno (modulo 11), correo electronico y telefono; rechazo de cuentas inactivas; bloqueo temporal por fuerza bruta (`intentos_fallidos` + `bloqueado_hasta` en BD); y mensajes genericos que previenen la enumeracion de usuarios.

### 5.2 Proteccion Avanzada de Datos Sensibles (4.1.5.I.19)

- **Cifrado autenticado en reposo (Fernet):** `correo_cifrado`, `rut_cifrado` y `telefono_cifrado` se cifran con AES-128-CBC + HMAC-SHA256 antes de persistir en SQLite. Cualquier alteracion del archivo o uso de una clave distinta invalida el descifrado (`InvalidToken`).
- **Indice ciego HMAC-SHA256:** permite unicidad (`UNIQUE`) y login por correo (`WHERE correo_indice = ?`) usando una subclave derivada por separacion de dominio, sin almacenar jamas correos en texto plano en SQLite.
- **Gestion de secretos y auditoria:** `VIAJES_AVENTURA_KEY` vive exclusivamente en `.env` (ignorado en `.gitignore`, permisos `0600` en POSIX); `.env.example` no contiene secretos; la aplicacion falla de forma controlada (`ErrorConfiguracion`) si falta la clave; los logs de seguridad no registran contrasenas, claves ni PII.

### 5.3 Evaluacion y Optimizacion de Seguridad con Apoyo de IA (4.1.5.I.20)

Se implemento el auditor automatizado `auditar_seguridad.py` (ejecutado tambien dentro de la suite de pruebas en `tests/test_auditoria.py`), obteniendo:
- **Archivos auditados:** 29 archivos `.py` de produccion + `.gitignore`, `.env.example` y `requirements.txt`.
- **Hallazgos:** **0** (`"estado": "APROBADO"`): cero SQL dinamico, cero `eval/exec`, cero `verify=False`, cero `shell=True`, cero `except: pass` silencioso, cero `md5/sha1` y cero secretos literales.

---

## 6. Uso Critico de Inteligencia Artificial y Trabajo Multi-Agente (Criterio 4.1.4.I.16)

Para suplir la dinamica de un equipo de 2 a 3 integrantes en modalidad individual sin perder revision cruzada, se organizo el trabajo en **tres agentes especializados supervisados por Benjamin Ramirez** (*Agente 1: Analista/Modelado*, *Agente 2: Backend POO/BD* y *Agente 3: Seguridad/QA*). Cada entrega paso por inspeccion de codigo, ejecucion de `unittest` y auditoria AST antes de ser aceptada. El detalle completo figura en `docs/bitacora_ia.md`:

| ID | Agente Consultado | Tema | Sugerencia Inicial IA | Decision | Mejora Tecnica Implementada |
| --- | --- | --- | --- | --- | --- |
| IA-01 | Agente 3 (Seguridad) | Hashing de contrasenas | `hashlib.sha256` con sal | **Descarto** | `Argon2id` (64 MiB, 3 iter., sal 16 bytes) via `cryptography`. |
| IA-02 | Agente 3 (Seguridad) | Correo y PII en SQLite | Cifrar RUT/fono y dejar correo en texto plano | **Modifico** | Cifrar tambien `correo` con Fernet + agregar `correo_indice` HMAC-SHA256. |
| IA-03 | Agente 2 (Backend BD) | Descuento de cupos en reserva | `SELECT` previo y luego `UPDATE` separado | **Modifico** | `UPDATE` condicional atomico (`WHERE cupos_disponibles >= ?`) + `CHECK` SQL. |
| IA-04 | Agente 1 y 2 (UML/POO) | Roles y calculo de precios | Condicionales `if/elif` procedurales | **Modifico** | `Usuario(ABC)` + `PoliticaPrecio(ABC)` (Strategy) con herencia y polimorfismo real. |
| IA-05 | Agente 3 (Seguridad) | Mensajes de error en login | Distinguir usuario inexistente vs clave mala | **Descarto** | Mensaje generico `"Credenciales invalidas."` + bloqueo temporal persistente. |
| IA-06 | Agente 2 y 3 (BD/QA) | Cierre de SQLite en Windows | `with sqlite3.connect(...)` sin `.close()` | **Modifico** | `finally: con.close()` en `GestorConexion` y `contextlib.closing()` en pruebas/demo. |
| IA-07 | Agente 3 (QA/Auditoria) | Revision de seguridad | Checklist manual en texto | **Modifico** | Auditoria automatizada AST (`auditar_seguridad.py`) integrada a `unittest`. |

---

## 7. Conclusiones y Referencias

El sistema **Viajes Aventura** resuelve integralmente las cinco problematicas operativas y de seguridad planteadas para la agencia, demostrando coherencia total entre requerimientos, modelos BPMN/UML, planificacion agil, implementacion POO con persistencia SQLite y defensa en profundidad mediante librerias oficiales. Todos los artefactos son reproducibles, auditables y verificados automaticamente.

### Referencias Bibliograficas

- Cuevas Alvarez, A. (2016). *Python 3*. RA-MA Editorial.
- Jimenez de Parga, C. (2021). *UML: arquitectura de aplicaciones en Java, C++ y Python* (1st ed.). RA-MA Editorial.
- OWASP Foundation. (2024). *Password Storage Cheat Sheet & SQL Injection Prevention Cheat Sheet*. https://cheatsheetseries.owasp.org/
- Python Cryptographic Authority (PyCA). (2025). *cryptography Documentation — Argon2id & Fernet*. https://cryptography.io/
- Sanchez Palacio, A. (2025). *ChatGPT y OpenAI: desarrollo y uso de herramientas de inteligencia artificial generativa*. RA-MA Editorial.
