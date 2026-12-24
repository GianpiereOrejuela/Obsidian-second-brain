"""Las dos raíces de notas, la pública (este repo) y la privada (en la carpeta de datos), y el git de cada una.

La privada tiene la forma del repo y su propio git sin remoto (FORMATO.md). Ante la duda no vale: una fuga no tiene arreglo.
"""

import functools
import json
import os
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

PREPARAR = "ejecuta bash scripts/preparar.sh"
ID_VIDEO = r"[A-Za-z0-9_-]{11}"
# El de un documento o una página, como lo compone `leer.py`. Siempre pasa de 11 caracteres: no se confunde con el de un video.
ID_DOCUMENTO = r"(?:doc|web)-(?:[a-z0-9]+-)+[0-9a-f]{6}"
# Adónde pueden ir las notas que salen de una fuente.
PUBLICO, PRIVADO = "publico", "privado"


class Rechazo(Exception):
    """Lo que impide seguir: una línea por fallo."""


class Raiz(NamedTuple):
    carpeta: Path  # donde están `conocimientos/`, `fuentes/`, `borradores/` e `INDICE.md`
    privada: bool
    repo: Path  # el repo público: en la pública, la propia carpeta

    @property
    def prefijo(self):
        """Lo que va delante de sus rutas en los mensajes."""
        return "privado/" if self.privada else ""


def carpeta_de_datos():
    return Path(os.environ.get("APRENDER_DIR") or "~/.local/share/aprender").expanduser()


def ruta_de_destino(fuente):
    """Fuera de `trabajo/<id>`: borrar lo extraído no puede convertir en público algo privado."""
    return carpeta_de_datos() / "destinos" / fuente


def destino_de(fuente, repo=None):
    """Lo que dice `destinos/<id>`, que manda siempre que esté.

    Sin ese archivo, un video es público; un documento o una página, solo si la ficha que tiene en `repo`, el público, ya
    se publicó: quien lo clona no trae la carpeta de datos. Cualquier otra fuente es privada.
    """
    ruta = ruta_de_destino(fuente)
    try:
        texto = ruta.read_bytes().decode("utf-8-sig")
    except FileNotFoundError:
        # Un enlace roto, del archivo o de la carpeta, no es «sin archivo»: alguien quiso decir algo y no se sabe qué.
        roto = ruta.is_symlink() or (ruta.parent.is_symlink() and not ruta.parent.is_dir())
        publica = re.fullmatch(ID_VIDEO, fuente) or (re.fullmatch(ID_DOCUMENTO, fuente) and ficha_publicada(repo, fuente))
        return PUBLICO if publica and not roto else PRIVADO
    except (OSError, UnicodeDecodeError):
        return PRIVADO
    return PUBLICO if texto.strip() == PUBLICO else PRIVADO


def ficha_publicada(repo, fuente):
    """Si la ficha de esa fuente está en algún commit de una rama remota conocida. Si no se puede comprobar, no.

    Uno que todavía no se ha subido no prueba nada: podría ser justo el que la deja salir.
    """
    if repo is None:
        return False
    try:
        # Sin `--full-history`, git omite lo que se añadió y se quitó dentro de una rama ya fusionada.
        opciones = ("--max-count=1", "--full-history", "--remotes")
        return bool(git(raiz_publica(repo), "rev-list", *opciones, "--", f"fuentes/{fuente}.md"))
    except Rechazo:
        return False


@functools.cache
def variables_de_repositorio():
    """Las variables con las que git cambia de repositorio. Un hook las hereda y `-C` no las anula."""
    salida = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True)
    return frozenset(salida.stdout.split())


def git(raiz, *args, entrada=None):
    """La salida de git en esa raíz. Las rutas se toman al pie de la letra y van siempre detrás de `--`."""
    entorno = None
    if raiz.privada:
        entorno = {clave: valor for clave, valor in os.environ.items() if clave not in variables_de_repositorio()}
    resultado = subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", "-C", str(raiz.carpeta), *args],
        capture_output=True,
        input=entrada,
        env=entorno,
    )
    if resultado.returncode != 0:
        detalle = (resultado.stderr or resultado.stdout).decode(errors="replace").strip()
        raise Rechazo(f"git {args[0]} falló: {detalle}")
    return resultado.stdout


def objetos(raiz, nombres):
    """(tipo, bytes) de cada objeto de git, con un solo proceso."""
    if not nombres:
        return
    salida = git(raiz, "cat-file", "--batch", entrada="".join(f"{nombre}\n" for nombre in nombres).encode())
    inicio = 0
    while inicio < len(salida):
        fin = salida.index(b"\n", inicio)
        cabecera = salida[inicio:fin].split()
        if len(cabecera) != 3:
            raise Rechazo("falta un objeto de git: no se puede comprobar")
        tamano = int(cabecera[2])
        yield cabecera[1].decode(), salida[fin + 1 : fin + 1 + tamano]
        inicio = fin + tamano + 2  # cada objeto acaba con un salto de línea de más


def cambios(raiz, commits):
    """(modo, sha, acción, ruta) de cada archivo que cada commit cambia respecto de sus padres."""
    entrada = "".join(f"{commit}\n" for commit in commits).encode()
    opciones = ("--stdin", "-r", "-m", "-z", "--root", "--no-renames", "--no-commit-id")
    salida = git(raiz, "diff-tree", *opciones, entrada=entrada).split(b"\0")
    for datos, ruta in zip(salida[::2], salida[1::2]):
        _, modo, _, sha, accion = datos.decode().split()
        yield modo, sha, accion, ruta.decode()


# Lo que no puede salir de la raíz privada


class Material(NamedTuple):
    nombres: frozenset  # de notas, borradores y fuentes privadas, también los que ya no están
    textos: list  # notas y borradores, de hoy y de todo su historial, y el texto y las ideas de las fuentes privadas


def material_privado(privada):
    """Si algo no se puede leer, Rechazo sin decir qué: el aviso puede verse fuera del equipo."""
    try:
        if any(ruta.is_symlink() for ruta in privada.carpeta.rglob("*") if not _es_de_git(privada, ruta)):
            raise Rechazo("hay un enlace simbólico en privado/: lo privado no se puede comprobar")
        return _reunir(privada)
    except (OSError, ValueError) as error:  # ValueError: ni UTF-8, ni JSON, ni la forma esperada
        raise Rechazo(f"lo privado no se puede comprobar ({type(error).__name__}): no se sigue") from error


def valores(dato):
    """Los textos de un YAML o un JSON ya interpretado, cada uno por separado: un escape no debe esconder nada."""
    if isinstance(dato, dict):
        dato = [*dato.keys(), *dato.values()]
    if isinstance(dato, list):
        return [texto for elemento in dato for texto in valores(elemento)]
    return [dato] if isinstance(dato, str) else []


def _es_de_git(privada, ruta):
    return ruta.relative_to(privada.carpeta).parts[0] == ".git"


def _texto(datos):
    return datos.decode("utf-8-sig").replace("\r\n", "\n")


def _texto_si_esta(ruta):
    try:
        return _texto(ruta.read_bytes())
    except FileNotFoundError:
        if ruta.is_symlink():  # apunta a algo que falta: no es «no hay nada»
            raise
        return None


def _archivos_de_hoy(privada):
    for ruta in privada.carpeta.rglob("*.md"):
        if ruta.is_file() and not _es_de_git(privada, ruta):
            yield ruta.relative_to(privada.carpeta).as_posix(), _texto(ruta.read_bytes())


def _archivos_del_historial(privada):
    """Todo `.md` que haya estado en algún commit, también en los que ya solo recuerda el reflog."""
    try:
        commits = git(privada, "rev-list", "--all", "--reflog").decode().split()
        versiones = {(ruta, sha) for _, sha, accion, ruta in cambios(privada, commits) if accion != "D" and ruta.endswith(".md")}
        shas = sorted({sha for _, sha in versiones})
        contenidos = {sha: _texto(datos) for sha, (_, datos) in zip(shas, objetos(privada, shas))}
    except Rechazo as error:
        # El detalle de git puede nombrar un archivo privado.
        raise Rechazo("el historial de privado/ no se puede comprobar: no se sigue") from error
    return [(ruta, contenidos[sha]) for ruta, sha in versiones]


def _carpetas(ruta):
    return {hija.name for hija in ruta.iterdir() if hija.is_dir()} if ruta.exists() else set()


def _textos_de_ideas(carpeta):
    """Los textos de las listas que guarda `destilar.py`. Una con otra forma no se sabe qué esconde."""
    textos = []
    for ruta in carpeta.iterdir() if carpeta.exists() else ():
        if ruta.suffix != ".json":
            continue
        lista = json.loads(_texto(ruta.read_bytes()))
        ideas = lista.get("ideas") if isinstance(lista, dict) else None
        if not isinstance(ideas, list) or not all(isinstance(idea, dict) for idea in ideas):
            raise ValueError("una lista de ideas con otra forma")
        textos += valores(lista)
    return textos


def _reunir(privada):
    nombres, textos, fichas = set(), [], {}
    for ruta, texto in [*_archivos_de_hoy(privada), *_archivos_del_historial(privada)]:
        partes = ruta.split("/")
        if partes[0] == "fuentes" or partes[:2] == ["borradores", "fuentes"]:
            fichas.setdefault(Path(ruta).stem, []).append(texto)
        elif partes[0] in ("conocimientos", "borradores"):
            nombres.add(Path(ruta).stem)
            textos.append(texto)

    trabajo, ideas = carpeta_de_datos() / "trabajo", carpeta_de_datos() / "ideas"
    destinos = carpeta_de_datos() / "destinos"
    # Con punto delante, los temporales de una escritura a medias: no son fuentes.
    decididas = {ruta.name for ruta in destinos.iterdir() if ruta.name[0] != "."} if destinos.exists() else set()
    for fuente in sorted(_carpetas(trabajo) | _carpetas(ideas) | decididas | set(fichas)):
        if destino_de(fuente, privada.repo) != PRIVADO:
            continue
        nombres.add(fuente)
        textos += fichas.get(fuente, []) + _textos_de_ideas(ideas / fuente)
        for archivo in ("transcript.md", "texto.md"):
            if (texto := _texto_si_esta(trabajo / fuente / archivo)) is not None:
                # También sin los títulos: parten en dos una frase que se dijo seguida.
                textos += [texto, re.sub(r"^#.*\n?", "", texto, flags=re.M)]
    return Material(frozenset(nombres), textos)


def raiz_publica(repo):
    return Raiz(repo, False, repo)


def raiz_privada(repo):
    """La raíz privada, o Rechazo si falta o no vale: que falte no significa que no haya nada privado."""
    privada = Raiz(carpeta_de_datos() / "privado", True, repo)
    try:
        motivo = _por_que_no_vale(privada)
    except (OSError, Rechazo) as error:
        motivo = f"no se puede comprobar ({type(error).__name__})"
    if motivo:
        raise Rechazo(f"la raíz privada (privado/, en tu carpeta de datos) {motivo}: {PREPARAR}")
    return privada


def _lanzar(error):
    raise error


def _por_que_no_vale(privada):
    real, publico = privada.carpeta.resolve(), privada.repo.resolve()
    if not real.is_dir():
        return "no está"
    if real.is_relative_to(publico) or publico.is_relative_to(real):
        return "está dentro del repo público o lo contiene"
    # Una carpeta que no se puede leer parecería vacía.
    for _ in os.walk(real, onerror=_lanzar):
        pass
    propio = real / ".git"
    if propio.is_symlink() or not propio.is_dir():
        return "no es la raíz de su propio git"
    salida = git(privada, "rev-parse", "--show-toplevel", "--absolute-git-dir", "--git-common-dir").decode()
    if [(real / ruta).resolve() for ruta in salida.splitlines()] != [real, propio, propio]:
        return "no es la raíz de su propio git"
    if git(privada, "remote").strip():
        return "tiene un remoto"
    return None
