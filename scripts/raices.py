"""Las dos raíces de notas, la pública (este repo) y la privada (en la carpeta de datos), y el git de cada una.

La privada tiene la forma del repo y su propio git sin remoto (FORMATO.md). Ante la duda no vale: una fuga no tiene arreglo.
"""

import functools
import os
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

PREPARAR = "ejecuta bash scripts/preparar.sh"
ID_VIDEO = r"[A-Za-z0-9_-]{11}"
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


def destino_de(fuente):
    """Lo que dice `trabajo/<id>/destino`. Sin ese archivo, un video es público y cualquier otra fuente, privada."""
    ruta = carpeta_de_datos() / "trabajo" / fuente / "destino"
    try:
        texto = ruta.read_bytes().decode("utf-8-sig")
    except FileNotFoundError:
        # Un enlace roto no es «sin archivo»: alguien quiso decir algo y no se sabe qué.
        return PUBLICO if re.fullmatch(ID_VIDEO, fuente) and not ruta.is_symlink() else PRIVADO
    except (OSError, UnicodeDecodeError):
        return PRIVADO
    return PUBLICO if texto.strip() == PUBLICO else PRIVADO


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
