"""La única consulta a `claude`: un modelo encerrado en una carpeta, sin ajustes ni nada del repo a la vista.

Antes dice lo que prevé gastar, después apunta lo gastado, y no empieza una consulta que pase del tope de un video.
"""

import argparse
import datetime
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

import cerebro
import extraer
from extraer import Fallo

TIEMPO_MAXIMO = 600  # segundos
TOPE = 500_000  # tokens por video en la ventana
VENTANA = datetime.timedelta(hours=24)
SALIDA_TOPE = 4
# La previsión, contrastada con consultas de verdad, queda algo por encima de lo gastado.
CARACTERES_POR_TOKEN = 2.5
TOKENS_FIJOS = 4_000
TOKENS_POR_FOTOGRAMA = 1_600
# Lo que se relee de la caché no cuenta.
CUENTAN = ("input_tokens", "cache_creation_input_tokens", "output_tokens")


def consultar(
    orden, peticion, reglas, esquema, herramientas, carpeta, videos, tope, leidos=0, fotogramas=0, escritos=0, despues=0
):
    """El `structured_output` de la respuesta. Su forma la comprueba quien la pide.

    `orden` es quien pregunta, `videos` los que cargan con el gasto, `leidos` (caracteres) y `fotogramas` lo que
    el modelo va a leer en `carpeta`, y `escritos` los tokens que se prevé que escriba, si pesan en la cuenta.
    `despues` son los de otra consulta que irá detrás: tienen que caber en el tope, pero los apunta ella.
    """
    if not (claude := shutil.which("claude")):
        raise extraer.falta("claude")
    esquema = json.dumps(esquema)
    previsto = prever(len(peticion) + len(reglas) + len(esquema) + leidos, fotogramas) + escritos
    revisar_tope(videos, previsto + despues, tope)
    comando = [claude, "-p", "--model", "sonnet", "--system-prompt", reglas, "--tools", herramientas, "--restricted"]
    comando += ["--permission-mode", "dontAsk", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands"]
    comando += ["--no-session-persistence", "--max-budget-usd", "1", "--output-format", "json"]
    comando += ["--json-schema", esquema]
    respuesta = None
    try:
        codigo, salida, _ = ejecutar(comando, peticion, carpeta)
        respuesta = leer_respuesta(salida)
    finally:
        # También si se canceló o falló: la consulta pudo gastar.
        apuntar(orden, videos, previsto, respuesta)
    if codigo:
        raise Fallo(f"claude terminó con error (código {codigo})")
    if respuesta is None:
        raise Fallo("claude no devolvió una respuesta que se pueda leer")
    if respuesta.get("is_error"):
        raise Fallo("claude avisó de un error (¿sesión sin iniciar o presupuesto agotado?)")
    return respuesta.get("structured_output")


def ejecutar(comando, peticion, carpeta):
    """Corre la consulta en `carpeta`, con la petición por la entrada estándar."""
    env = {clave: valor for clave, valor in os.environ.items() if clave not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
    # La petición no cabe en un argumento y en `carpeta` no se escribe nada: va en un archivo aparte.
    with tempfile.TemporaryDirectory() as aparte:
        entrada = Path(aparte) / "peticion.txt"
        entrada.write_text(peticion, encoding="utf-8")
        # `extraer.ejecutar` cierra la entrada estándar: el archivo entra redirigido.
        redirigida = ["bash", "-c", 'entrada=$1; shift; exec "$@" < "$entrada"', "bash", str(entrada), *comando]
        return extraer.ejecutar(redirigida, "claude", TIEMPO_MAXIMO, env=env, cwd=carpeta)


def leer_respuesta(salida):
    """La respuesta de `claude`, o None si no se puede leer."""
    try:
        respuesta = json.loads(salida)
    except ValueError:
        return None
    return respuesta if isinstance(respuesta, dict) else None


# El gasto


def entero_positivo(texto):
    """El valor de `--tope`."""
    if texto.isdecimal() and (valor := int(texto)):
        return valor
    raise argparse.ArgumentTypeError("tiene que ser un número entero mayor que cero")


def miles(numero):
    return f"{numero:,}".replace(",", ".")


def prever(caracteres, fotogramas):
    return math.ceil(caracteres / CARACTERES_POR_TOKEN) + TOKENS_FIJOS + TOKENS_POR_FOTOGRAMA * fotogramas


def medidos(respuesta):
    """Los tokens de la consulta entera según `usage`, o None si no se sabe."""
    uso = (respuesta or {}).get("usage")
    if not isinstance(uso, dict):
        return None
    cifras = [uso.get(clave) for clave in CUENTAN]
    if not all(type(cifra) is int and cifra >= 0 for cifra in cifras):
        return None
    # Una consulta hecha nunca cuesta cero: un total así es que no se sabe.
    return sum(cifras) or None


def registro(video):
    return cerebro.carpeta_de_datos() / "gastos" / f"{video}.jsonl"


def gastado(video):
    """Los tokens que lleva ese video en la ventana. Un registro ilegible no se da por cero."""
    ruta = registro(video)
    desde = datetime.datetime.now().astimezone() - VENTANA
    total = 0
    try:
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            apunte = json.loads(linea)
            tokens = apunte["tokens"]
            if type(tokens) is not int or tokens <= 0:
                raise ValueError("tokens")
            if datetime.datetime.fromisoformat(apunte["fecha"]) > desde:
                total += tokens
    except FileNotFoundError:
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Fallo(f"no se puede leer el registro de gasto: mira {ruta} antes de gastar más") from error
    return total


def lo_que_llevan(llevados):
    return ", ".join(f"{video} lleva {miles(tokens)}" for video, tokens in llevados.items())


def revisar_tope(videos, previsto, tope):
    """Dice lo previsto, o falla si algún video pasa del tope o no se va a poder apuntar lo que gaste."""
    llevados = {video: gastado(video) for video in videos}
    for video, lleva in llevados.items():
        if lleva + previsto > tope:
            raise Fallo(
                f"no se consulta: el {cerebro.clase_de(video).que} {video} lleva {miles(lleva)} tokens en 24 horas y esta"
                f" consulta prevé {miles(previsto)}: pasa del tope de {miles(tope)}. Para hacerla, repite la orden con"
                f" --tope {max(llevados.values()) + previsto} o más",
                SALIDA_TOPE,
            )
    for video in videos:
        ruta = registro(video)
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.open("ab").close()
        except OSError as error:
            raise Fallo(f"no se consulta: no se puede escribir el registro de gasto {ruta}") from error
    print(
        f"gasto: previstos {miles(previsto)} tokens · en 24 horas, {lo_que_llevan(llevados)} · tope {miles(tope)}",
        file=sys.stderr,
    )


def apuntar(orden, videos, previsto, respuesta):
    """Una línea por consulta en el registro de cada video: lo medido o, si no se sabe, lo previsto."""
    tokens = medidos(respuesta)
    apunte = {
        "fecha": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "orden": orden,
        "tokens": tokens or previsto,
        "medido": tokens is not None,
    }
    if type(usd := (respuesta or {}).get("total_cost_usd")) in (int, float):
        apunte["usd"] = usd
    linea = f"{json.dumps(apunte)}\n".encode()
    for video in videos:
        # De una sola escritura: puede haber varias comprobaciones a la vez.
        with registro(video).open("ab", buffering=0) as archivo:
            archivo.write(linea)
    origen = "medidos" if tokens else "previstos: no se sabe lo real"
    llevados = {video: gastado(video) for video in videos}
    print(
        f"gasto: {miles(apunte['tokens'])} tokens ({origen}) · en 24 horas, {lo_que_llevan(llevados)}",
        file=sys.stderr,
    )
