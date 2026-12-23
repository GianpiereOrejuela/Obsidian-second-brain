"""La única consulta a `claude`: un modelo encerrado en una carpeta, sin ajustes ni nada del repo a la vista."""

import json
import os
import shutil
import tempfile
from pathlib import Path

import extraer
from extraer import Fallo

TIEMPO_MAXIMO = 600  # segundos


def consultar(peticion, reglas, esquema, herramientas, carpeta):
    """El `structured_output` de la respuesta. Su forma la comprueba quien la pide."""
    if not (claude := shutil.which("claude")):
        raise extraer.falta("claude")
    orden = [claude, "-p", "--model", "sonnet", "--system-prompt", reglas, "--tools", herramientas, "--restricted"]
    orden += ["--permission-mode", "dontAsk", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands"]
    orden += ["--no-session-persistence", "--max-budget-usd", "1", "--output-format", "json"]
    orden += ["--json-schema", json.dumps(esquema)]
    codigo, salida, _ = ejecutar(orden, peticion, carpeta)
    if codigo:
        raise Fallo(f"claude terminó con error (código {codigo})")
    try:
        respuesta = json.loads(salida)
    except ValueError as error:
        raise Fallo("claude no devolvió una respuesta que se pueda leer") from error
    if not isinstance(respuesta, dict) or respuesta.get("is_error"):
        raise Fallo("claude avisó de un error (¿sesión sin iniciar o presupuesto agotado?)")
    return respuesta.get("structured_output")


def ejecutar(orden, peticion, carpeta):
    """Corre la consulta en `carpeta`, con la petición por la entrada estándar."""
    env = {clave: valor for clave, valor in os.environ.items() if clave not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
    # La petición no cabe en un argumento y en `carpeta` no se escribe nada: va en un archivo aparte.
    with tempfile.TemporaryDirectory() as aparte:
        entrada = Path(aparte) / "peticion.txt"
        entrada.write_text(peticion, encoding="utf-8")
        # `extraer.ejecutar` cierra la entrada estándar: el archivo entra redirigido.
        redirigida = ["bash", "-c", 'entrada=$1; shift; exec "$@" < "$entrada"', "bash", str(entrada), *orden]
        return extraer.ejecutar(redirigida, "claude", TIEMPO_MAXIMO, env=env, cwd=carpeta)
