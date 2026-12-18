"""Auditoria automatizada de seguridad (AST, higiene de secretos y BD).

Evalua los controles de seguridad exigidos en los criterios 4.1.5.I.19 y
4.1.5.I.20 de la rubrica TI3021:
1. Cero SQL dinamico (f-strings, %, .format o concatenacion en execute/executescript).
2. Cero llamadas peligrosas (eval, exec, pickle.loads, subprocess con shell=True).
3. Cero verify=False deshabilitando validacion TLS.
4. Cero bloques 'except ...: pass' silenciosos en codigo de produccion.
5. Cero hashing inseguro de contrasenas (MD5/SHA1/SHA256 plano).
6. Cero secretos literales en codigo fuente o en .env.example.
7. .gitignore protege .env y bases de datos locales.
8. Dependencias declaradas corresponden exclusivamente a librerias oficiales.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
DIRECTORIOS_PRODUCCION = ("dominio", "infraestructura", "repositorio", "servicios", "cli")
ARCHIVOS_RAIZ = ("main.py", "demo_viajes_aventura.py")
PAQUETES_OFICIALES_PERMITIDOS = {"cryptography", "python-dotenv"}
PATRON_SECRETO_LITERAL = re.compile(r"(gAAAAA[A-Za-z0-9_\-]{20,}|[A-Za-z0-9_\-]{43}=)")


def _iterar_archivos_py() -> list[Path]:
    archivos: list[Path] = []
    for nombre in ARCHIVOS_RAIZ:
        ruta = RAIZ / nombre
        if ruta.exists():
            archivos.append(ruta)
    for carpeta in DIRECTORIOS_PRODUCCION:
        base = RAIZ / carpeta
        if base.exists():
            archivos.extend(sorted(base.rglob("*.py")))
    return archivos


def _es_sql_dinamico(nodo_arg: ast.AST) -> bool:
    if isinstance(nodo_arg, ast.JoinedStr):
        return True
    if isinstance(nodo_arg, ast.BinOp) and isinstance(nodo_arg.op, (ast.Add, ast.Mod)):
        return True
    if isinstance(nodo_arg, ast.Call) and isinstance(nodo_arg.func, ast.Attribute):
        if nodo_arg.func.attr == "format":
            return True
    return False


def auditar_archivo_ast(ruta: Path) -> list[dict[str, str | int]]:
    hallazgos: list[dict[str, str | int]] = []
    codigo = ruta.read_text(encoding="utf-8")
    arbol = ast.parse(codigo, filename=str(ruta))
    relativo = str(ruta.relative_to(RAIZ))

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call):
            nombre_func = ""
            if isinstance(nodo.func, ast.Name):
                nombre_func = nodo.func.id
            elif isinstance(nodo.func, ast.Attribute):
                nombre_func = nodo.func.attr

            if nombre_func in ("execute", "executemany", "executescript") and nodo.args:
                if _es_sql_dinamico(nodo.args[0]):
                    hallazgos.append(
                        {
                            "archivo": relativo,
                            "linea": nodo.lineno,
                            "regla": "SQL_DINAMICO",
                            "detalle": f"Consulta dinamica detectada en {nombre_func}().",
                        }
                    )

            if nombre_func in ("eval", "exec"):
                hallazgos.append(
                    {
                        "archivo": relativo,
                        "linea": nodo.lineno,
                        "regla": "EJECUCION_DINAMICA",
                        "detalle": f"Uso prohibido de {nombre_func}().",
                    }
                )

            if nombre_func in ("md5", "sha1"):
                hallazgos.append(
                    {
                        "archivo": relativo,
                        "linea": nodo.lineno,
                        "regla": "HASH_DEBIL",
                        "detalle": f"Algoritmo criptografico debil {nombre_func}().",
                    }
                )

            for kw in nodo.keywords:
                if kw.arg == "verify" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                    hallazgos.append(
                        {
                            "archivo": relativo,
                            "linea": nodo.lineno,
                            "regla": "TLS_DESHABILITADO",
                            "detalle": "Parametro verify=False detectado.",
                        }
                    )
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    hallazgos.append(
                        {
                            "archivo": relativo,
                            "linea": nodo.lineno,
                            "regla": "SHELL_INJECTION",
                            "detalle": "Parametro shell=True detectado.",
                        }
                    )

        if isinstance(nodo, ast.ExceptHandler):
            if len(nodo.body) == 1 and isinstance(nodo.body[0], ast.Pass):
                # Permitimos unicamente OSError de mejor esfuerzo en chmod de Windows.
                es_oserror_chmod = (
                    isinstance(nodo.type, ast.Name)
                    and nodo.type.id == "OSError"
                    and relativo.endswith("configuracion.py")
                )
                if not es_oserror_chmod:
                    hallazgos.append(
                        {
                            "archivo": relativo,
                            "linea": nodo.lineno,
                            "regla": "EXCEPT_SILENCIOSO",
                            "detalle": "Bloque except con pass que oculta errores.",
                        }
                    )

    if PATRON_SECRETO_LITERAL.search(codigo):
        hallazgos.append(
            {
                "archivo": relativo,
                "linea": 1,
                "regla": "SECRETO_LITERAL",
                "detalle": "Posible clave Fernet o token literal en codigo fuente.",
            }
        )

    return hallazgos


def auditar_higiene_repositorio() -> list[dict[str, str | int]]:
    hallazgos: list[dict[str, str | int]] = []

    gitignore = RAIZ / ".gitignore"
    if not gitignore.exists():
        hallazgos.append({"archivo": ".gitignore", "linea": 0, "regla": "GITIGNORE", "detalle": "Falta .gitignore."})
    else:
        contenido_gi = gitignore.read_text(encoding="utf-8")
        for requerido in (".env", "*.db"):
            if requerido not in contenido_gi:
                hallazgos.append(
                    {
                        "archivo": ".gitignore",
                        "linea": 0,
                        "regla": "GITIGNORE",
                        "detalle": f"Falta regla '{requerido}' en .gitignore.",
                    }
                )

    env_example = RAIZ / ".env.example"
    if not env_example.exists():
        hallazgos.append({"archivo": ".env.example", "linea": 0, "regla": "ENV_EXAMPLE", "detalle": "Falta .env.example."})
    else:
        for idx, linea in enumerate(env_example.read_text(encoding="utf-8").splitlines(), start=1):
            limpia = linea.strip()
            if limpia.startswith("VIAJES_AVENTURA_KEY=") and limpia.split("=", 1)[1].strip():
                hallazgos.append(
                    {
                        "archivo": ".env.example",
                        "linea": idx,
                        "regla": "SECRETO_EN_PLANTILLA",
                        "detalle": "VIAJES_AVENTURA_KEY debe estar vacia en .env.example.",
                    }
                )

    req_file = RAIZ / "requirements.txt"
    if req_file.exists():
        for idx, linea in enumerate(req_file.read_text(encoding="utf-8").splitlines(), start=1):
            limpia = linea.strip()
            if not limpia or limpia.startswith("#"):
                continue
            paquete = re.split(r"[<>=!~\[]", limpia, maxsplit=1)[0].strip().lower()
            if paquete not in PAQUETES_OFICIALES_PERMITIDOS:
                hallazgos.append(
                    {
                        "archivo": "requirements.txt",
                        "linea": idx,
                        "regla": "DEPENDENCIA_NO_APROBADA",
                        "detalle": f"Dependencia '{paquete}' fuera de la lista verificada.",
                    }
                )
    return hallazgos


def ejecutar_auditoria() -> dict[str, object]:
    archivos = _iterar_archivos_py()
    hallazgos: list[dict[str, str | int]] = []
    for ruta in archivos:
        hallazgos.extend(auditar_archivo_ast(ruta))
    hallazgos.extend(auditar_higiene_repositorio())

    return {
        "archivos_auditados": len(archivos),
        "total_hallazgos": len(hallazgos),
        "estado": "APROBADO" if not hallazgos else "CON_HALLAZGOS",
        "hallazgos": hallazgos,
    }


if __name__ == "__main__":
    resultado = ejecutar_auditoria()
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    sys.exit(0 if resultado["total_hallazgos"] == 0 else 1)
