# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Saca la transcripción de un video de YouTube a trabajo/<id>/. No la imprime: lo que dice un video son datos.

Sale con 0 si todo fue bien, 1 si algo falló, 2 si falta una herramienta y 3 si YouTube bloquea.
"""

import argparse
import contextlib
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import cerebro

DOMINIOS = ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com")
# Forma de un código de idioma o de pista (`es`, `es-419`, `en-orig`): va a la línea de comandos.
PISTA = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*")
BLOQUEO = re.compile(r"HTTP Error (?:403|429)|Too Many Requests|Sign in to confirm")
MARCA = re.compile(r"(?:(\d{1,2}):)?(\d{1,3}):([0-5]\d)")

# Segundos.
TIEMPO_CONSULTA = 120
TIEMPO_SUBTITULOS = 300
TIEMPO_FOTOGRAMA = 300
TIEMPO_DESCARGA = 1800
TIEMPO_WHISPER = 4 * 3600


class Fallo(Exception):
    """Un mensaje para la persona y el código de salida."""

    def __init__(self, mensaje, codigo=1):
        super().__init__(mensaje)
        self.codigo = codigo


def falta(que, opciones=""):
    return Fallo(f'falta {que}: ejecuta bash "{cerebro.RAIZ}/scripts/preparar.sh"{opciones}', 2)


def bloqueo():
    return Fallo("YouTube bloqueó la petición. No se reintenta: espera unas horas antes de volver a probar.", 3)


# Direcciones y textos


def id_de(texto):
    """El id de un video a partir de su id o de una URL de YouTube. Nada más llega a las herramientas."""
    if re.fullmatch(cerebro.ID_VIDEO, texto):
        return texto
    try:
        partes = urlsplit(texto if "://" in texto else f"https://{texto}")
        dominio = partes.hostname
    except ValueError:
        partes, dominio = None, None
    video = None
    if partes and partes.scheme in ("http", "https"):
        if dominio == "youtu.be":
            video = partes.path.removeprefix("/")
        elif dominio in DOMINIOS:
            if partes.path == "/watch":
                video = parse_qs(partes.query).get("v", [None])[0]
            elif ruta := re.fullmatch(r"/(?:shorts|live|embed)/([^/]+)/?", partes.path):
                video = ruta.group(1)
    if not video or not re.fullmatch(cerebro.ID_VIDEO, video):
        raise Fallo("eso no es una URL ni un id de un video de YouTube")
    return video


def url_de(video):
    return f"https://www.youtube.com/watch?v={video}"


def segundos(texto):
    """`MM:SS` o `H:MM:SS` en segundos, o None si está mal escrito."""
    if not (partes := MARCA.fullmatch(texto)):
        return None
    horas, minutos, resto = (int(parte or 0) for parte in partes.groups())
    if partes.group(1) and minutos > 59:
        return None
    return horas * 3600 + minutos * 60 + resto


def marca(total):
    horas, resto = divmod(int(total), 3600)
    minutos, resto = divmod(resto, 60)
    return f"{horas}:{minutos:02d}:{resto:02d}" if horas else f"{minutos:02d}:{resto:02d}"


def limpiar(valor, tope=200):
    """Un texto de fuera en una sola línea, sin caracteres ocultos ni enlaces."""
    if not isinstance(valor, str):
        return ""
    visible = "".join(" " if cerebro.es_oculto(letra) else letra for letra in valor)
    return re.sub(r"\[{2,}", "[", " ".join(visible.split()))[:tope].strip()


# Archivos y programas


def escribir(ruta, datos):
    """De una vez: quien lee ve el archivo entero o el anterior."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=ruta.parent, prefix=".", delete=False) as temporal:
        try:
            temporal.write(datos if isinstance(datos, bytes) else datos.encode())
            temporal.close()
            os.replace(temporal.name, ruta)
        except BaseException:
            Path(temporal.name).unlink(missing_ok=True)
            raise


def entorno(datos):
    """El de yt-dlp y claudetube: sus programas y su configuración, y sin permiso para leer el navegador."""
    env = dict(os.environ)
    env.pop("CLAUDETUBE_BROWSER", None)
    env["PATH"] = f"{datos / 'venv' / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    env["XDG_CONFIG_HOME"] = str(datos / "config")
    env["CLAUDETUBE_CACHE"] = str(datos / "cache")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def ejecutar(comando, que, tiempo, env=None, cwd=None):
    """(código, salida, errores). La salida no se enseña: puede traer lo que dice el video."""
    try:
        proceso = subprocess.Popen(
            comando,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as error:
        raise Fallo(f"no se pudo ejecutar {que} ({type(error).__name__})", 2) from error
    try:
        salida, errores = proceso.communicate(timeout=tiempo)
    except BaseException as error:
        # También sus hijos (ffmpeg, node): si no, quedan vivos y con la salida abierta.
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proceso.pid, signal.SIGKILL)
        proceso.communicate()
        if isinstance(error, subprocess.TimeoutExpired):
            raise Fallo(f"{que} tardó demasiado (más de {tiempo} s) y se canceló") from error
        raise
    return proceso.returncode, salida.decode(errors="replace"), errores.decode(errors="replace")


def yt_dlp_fijado(datos):
    """El yt-dlp de `preparar.sh`, con su configuración. Otro podría leer una de la persona, con cookies."""
    programa = datos / "venv" / "bin" / "yt-dlp"
    if not (programa.is_file() and (datos / "config" / "yt-dlp" / "config").is_file()):
        raise falta("yt-dlp")
    return str(programa)


def yt_dlp(datos, argumentos, tiempo):
    codigo, salida, errores = ejecutar([yt_dlp_fijado(datos), *argumentos], "yt-dlp", tiempo, entorno(datos))
    if codigo:
        if BLOQUEO.search(errores):
            raise bloqueo()
        if "-f" in argumentos and "Requested format is not available" in errores:
            raise Fallo("YouTube no ofrece el audio original de ese video, y un doblaje no se usa")
        raise Fallo(f"yt-dlp falló (código {codigo}): comprueba que el video existe y es público, y que hay red")
    return salida


def claudetube(datos, argumentos, tiempo):
    """Su código de salida, si es 0 (bien) o 4 (sin subtítulos)."""
    script = datos / "claudetube" / "skills" / "watch-youtube" / "scripts" / "claudetube.py"
    if not script.is_file():
        raise falta("claudetube")
    yt_dlp_fijado(datos)  # claudetube lo busca por nombre en el PATH: que solo pueda hallar este.
    codigo, _, _ =ejecutar([sys.executable, str(script), *argumentos], "claudetube", tiempo, entorno(datos))
    if codigo == 2:
        raise falta("una herramienta de claudetube (yt-dlp o ffmpeg)")
    if codigo == 3:
        raise bloqueo()
    if codigo not in (0, 4):
        raise Fallo(f"claudetube falló (código {codigo})")
    return codigo


# El video


def consultar(datos, video):
    """Los datos que da YouTube sobre el video."""
    salida = yt_dlp(datos, ["-J", "--skip-download", "--no-playlist", url_de(video)], TIEMPO_CONSULTA)
    try:
        info = json.loads(salida)
    except ValueError as error:
        raise Fallo("yt-dlp no devolvió datos que se puedan leer") from error
    if not isinstance(info, dict):
        raise Fallo("yt-dlp no devolvió datos que se puedan leer")
    return info


def ficha_de(info, video):
    """(ficha de la fuente, duración en segundos)."""
    try:
        fecha = datetime.datetime.strptime(info.get("upload_date") or "", "%Y%m%d").date().isoformat()
    except (TypeError, ValueError) as error:
        raise Fallo("YouTube no dio la fecha del video") from error
    ficha = {
        "title": limpiar(info.get("title")),
        "canal": limpiar(info.get("channel") or info.get("uploader")),
        "fecha": fecha,
        "url": url_de(video),
    }
    if not ficha["title"] or not ficha["canal"]:
        raise Fallo("YouTube no dio el título o el canal del video")
    duracion = info.get("duration")
    if not isinstance(duracion, (int, float)) or duracion <= 0:
        raise Fallo("el video no tiene duración (¿está en directo?)")
    return ficha, int(duracion)


def elegir_pista(info):
    """La pista automática original o, si no hay, la manual del idioma del video. Nunca una traducción."""
    idioma = info.get("language")
    idioma = idioma if isinstance(idioma, str) and PISTA.fullmatch(idioma) else None
    automaticas = info.get("automatic_captions") or {}
    manuales = info.get("subtitles") or {}
    originales = [pista for pista in automaticas if pista.endswith("-orig") and PISTA.fullmatch(pista)]
    base = idioma.split("-")[0] if idioma else None
    for pista in (f"{idioma}-orig", f"{base}-orig"):
        if pista in originales:
            return pista
    if len(originales) == 1:
        return originales[0]
    if not idioma:
        return None
    del_idioma = sorted(pista for pista in manuales if PISTA.fullmatch(pista) and pista.split("-")[0] == base)
    return next((pista for pista in (idioma, base, *del_idioma) if pista in manuales), None)


def uso_la_pista(carpeta, pista):
    """Si claudetube usó la pista pedida. Cuando la manual falla, puede caer en una automática traducida."""
    try:
        usada = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))["caption"]
        return usada["lang"] == pista and (pista.endswith("-orig") or usada["source"] == "manual")
    except (OSError, ValueError, KeyError, TypeError):
        return False


def por_subtitulos(datos, video, pista):
    """La transcripción de claudetube, o None si no hay subtítulos o no son los de esa pista."""
    if claudetube(datos, ["info", url_de(video), "--lang", pista], TIEMPO_SUBTITULOS) == 4:
        return None
    if not uso_la_pista(datos / "cache" / video, pista):
        return None
    try:
        texto = (datos / "cache" / video / "transcript.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Fallo("claudetube no dejó una transcripción que se pueda leer") from error
    if not re.search(r"^## Transcript[ \t]*$.*?^\[", texto, re.M | re.S):
        raise Fallo("claudetube dejó una transcripción vacía")
    return texto


def buscar_whisper(datos, env):
    for candidato in (os.environ.get("APRENDER_WHISPER"), str(datos / "whisper" / "bin" / "whisper"), "whisper"):
        if candidato and (hallado := shutil.which(candidato, path=env["PATH"])):
            return hallado
    raise falta("Whisper para transcribir el audio", " --audio")


def por_audio(datos, video, info, ficha, duracion):
    env = entorno(datos)
    # Antes de bajar nada: sin Whisper el audio no sirve.
    whisper = buscar_whisper(datos, env)
    idioma = info.get("language")
    selector = "bestaudio"
    if isinstance(idioma, str) and PISTA.fullmatch(idioma):
        base = idioma.split("-")[0]
        # `^=?` admite también un audio sin idioma declarado, pero nunca uno de otro idioma: sería un doblaje.
        selector = f"bestaudio[language^={base}]/bestaudio[language^=?{base}]"
    datos.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=datos, prefix=".audio-") as temporal:
        carpeta = Path(temporal)
        descarga = ["-f", selector, "--http-chunk-size", "10M", "--no-playlist", "-o", f"{carpeta}/audio.%(ext)s"]
        yt_dlp(datos, [*descarga, url_de(video)], TIEMPO_DESCARGA)
        audios = [ruta for ruta in carpeta.glob("audio.*") if ruta.suffix not in (".part", ".ytdl")]
        if not audios:
            raise Fallo("yt-dlp no dejó el audio")
        orden = [whisper, str(audios[0]), "--model", "medium", "--output_format", "json", "--output_dir", str(carpeta)]
        codigo, _, _ = ejecutar(orden, "Whisper", TIEMPO_WHISPER, env)
        if codigo:
            raise Fallo(f"Whisper falló (código {codigo})")
        try:
            hablado = json.loads((carpeta / "audio.json").read_text(encoding="utf-8"))
            segmentos = [(segmento["start"], limpiar(segmento["text"], None)) for segmento in hablado["segments"]]
            segmentos = [(float(inicio), texto) for inicio, texto in segmentos if texto]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Fallo("Whisper no dejó un resultado que se pueda leer") from error
    if not segmentos:
        raise Fallo("Whisper no encontró voz en el audio")
    return componer(ficha, duracion, info.get("chapters"), segmentos)


def componer(ficha, duracion, capitulos, segmentos):
    """La transcripción con la misma forma que escribe claudetube."""
    capitulos = [
        (capitulo["start_time"], limpiar(capitulo.get("title")))
        for capitulo in capitulos or []
        if isinstance(capitulo, dict) and isinstance(capitulo.get("start_time"), (int, float))
    ]
    parrafos = []  # (capítulo, inicio, frases)
    for inicio, texto in segmentos:
        capitulo = sum(desde <= inicio for desde, _ in capitulos)
        if parrafos:
            anterior, desde, frases = parrafos[-1]
            largo = inicio - desde
            cerrado = largo >= 35 or (largo >= 20 and frases[-1].endswith((".", "?", "!", "…")))
            if capitulo == anterior and not cerrado:
                frases.append(texto)
                continue
        parrafos.append((capitulo, inicio, [texto]))

    lineas = [f"# {ficha['title']}", f"{ficha['canal']} · {marca(duracion)} · {ficha['fecha']} · {ficha['url']}", ""]
    if capitulos:
        indice = [f"{n}. [{marca(desde)}] {titulo}" for n, (desde, titulo) in enumerate(capitulos, 1)]
        lineas += ["## Chapters", *indice, ""]
    lineas.append("## Transcript")
    actual = 0
    for capitulo, inicio, frases in parrafos:
        if capitulo != actual:
            actual = capitulo
            desde, titulo = capitulos[capitulo - 1]
            lineas += ["", f"### {capitulo}. [{marca(desde)}] {titulo}"]
        lineas.append(f"[{marca(inicio)}] {' '.join(frases)}")
    return "\n".join(lineas) + "\n"


def leer_guardado(carpeta):
    """(ficha, video) si el video ya está extraído del todo, o None."""
    try:
        if not (carpeta / "transcript.md").is_file():
            return None
        ficha = json.loads((carpeta / "ficha.json").read_text(encoding="utf-8"))
        video = json.loads((carpeta / "video.json").read_text(encoding="utf-8"))
        completo = set(ficha) == set(cerebro.CAMPOS_FICHA) and isinstance(video["duracion"], int)
        return (ficha, video) if completo and video["origen"] in ("subtítulos", "audio") else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def extraer(video, audio):
    """Deja la transcripción en trabajo/<id>/, o reutiliza la que ya está. Devuelve (ficha, video)."""
    datos = cerebro.carpeta_de_datos().resolve()
    carpeta = datos / "trabajo" / video
    guardado = leer_guardado(carpeta)
    if guardado and not (audio and guardado[1]["origen"] != "audio"):
        return guardado
    info = consultar(datos, video)
    ficha, duracion = ficha_de(info, video)
    pista = None if audio else elegir_pista(info)
    texto = por_subtitulos(datos, video, pista) if pista else None
    origen = "subtítulos"
    if texto is None:
        texto, origen = por_audio(datos, video, info, ficha, duracion), "audio"
    resumen = {"duracion": duracion, "origen": origen}
    # `video.json` dice que la extracción terminó: se quita antes de tocar los otros y se escribe el último.
    (carpeta / "video.json").unlink(missing_ok=True)
    escribir(carpeta / "transcript.md", texto)
    escribir(carpeta / "ficha.json", json.dumps(ficha, ensure_ascii=False, indent=2) + "\n")
    escribir(carpeta / "video.json", json.dumps(resumen, ensure_ascii=False) + "\n")
    return ficha, resumen


def sacar_fotogramas(video, marcas):
    datos = cerebro.carpeta_de_datos().resolve()
    for momento in marcas:
        claudetube(datos, ["frame", url_de(video), momento], TIEMPO_FOTOGRAMA)
    # Se copian: claudetube borra de su caché lo que tiene más de un día.
    hechos = [ruta for ruta in (datos / "cache" / video / "frames").glob("*.jpg") if not ruta.is_symlink()]
    if not hechos:
        raise Fallo("claudetube no dejó ningún fotograma")
    carpeta = datos / "trabajo" / video / "fotogramas"
    for ruta in hechos:
        escribir(carpeta / ruta.name, ruta.read_bytes())
    return carpeta


def parar_en_orden():
    """Si piden parar el script, que se vaya como con un error: cierra sus programas y borra sus temporales."""
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))


def correr(args):
    video = id_de(args.url)
    if mal := [momento for momento in args.fotograma if segundos(momento) is None]:
        raise Fallo(f"fotograma mal escrito ({len(mal)}): usa MM:SS o H:MM:SS")
    ficha, resumen = extraer(video, args.audio)
    if any(segundos(momento) > resumen["duracion"] for momento in args.fotograma):
        raise Fallo(f"un fotograma pide un minuto fuera del video, que dura {marca(resumen['duracion'])}")
    print(f"id: {video}")
    print(f"título: {limpiar(ficha['title'])}")
    print(f"duración: {marca(resumen['duracion'])}")
    print(f"origen: {resumen['origen']}")
    print(f"transcripción: {cerebro.carpeta_de_datos().resolve() / 'trabajo' / video / 'transcript.md'}")
    if args.fotograma:
        print(f"fotogramas: {sacar_fotogramas(video, args.fotograma)}")


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("url", help="URL o id de un video de YouTube (con «--» delante si empieza por «-»)")
    analizador.add_argument("--audio", action="store_true", help="transcribir el audio aunque haya subtítulos")
    analizador.add_argument("--fotograma", action="extend", nargs="+", default=[], metavar="MM:SS")
    parar_en_orden()
    try:
        correr(analizador.parse_args())
    except Fallo as fallo:
        print(fallo, file=sys.stderr)
        sys.exit(fallo.codigo)
    except OSError as error:
        print(f"no se pudo completar: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
