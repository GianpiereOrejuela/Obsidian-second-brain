"""Repositorio temporal con datos inventados para probar `cerebro.py` como lo usaría una persona."""

import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from falsos import raiz_privada

RAIZ = Path(__file__).resolve().parent.parent
CACHE_UV = subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True, check=True).stdout.strip()

VIDEO = "vid-Ejemplo"
PRIVADA = "Zorro Violeta"
OMITIR = object()
# Maneras de nombrar algo en una nota sin un enlace de verdad.
SIN_ENLAZAR = {
    "entre comillas de código": "Mira `[[{}]]`.".format,
    "en un bloque de código": "Así:\n\n```\n[[{}]]\n```".format,
    "suelto en una frase": "Sale de {}, más o menos.".format,
    "dentro de una dirección": "Está en https://example.com/watch?v={}".format,
}

CAMPOS = {
    "title": "Reintentar con espera creciente",
    "area": "automatizacion",
    "tipo": "tecnica",
    "tags": ["automatizacion"],
    "para_que": "Evitar que un fallo pasajero detenga el flujo.",
    "cuando_usar": "Cuando un servicio externo falla de vez en cuando.",
    "cuando_no": "Cuando el error es de datos y repetir no lo arregla.",
    "requiere": [],
    "complementa": [],
    "alternativa_a": [],
    "fuentes": [f"[[{VIDEO}|02:15]]"],
    "respaldo": "solo-fuente",
    "contrastado": "solo-fuente",
}
CANAL = "Canal Inventado"
CUERPO = (
    f"Según {CANAL}. Espera cada vez más entre intentos.\n\n- Empieza en 2 segundos y duplica.\n- Detente al quinto intento.\n"
)

TRANSCRIPCION = """# Video inventado

## Transcript

### 1. [00:00] Saludo

[00:00] Hola, hoy vamos a hablar de cómo reaccionar cuando una llamada falla
[02:15] lo mejor es esperar un poco antes de volver a intentar la misma llamada

### 2. [1:02:03] Cierre

[1:02:03] porque insistir sin pausa solo empeora las cosas para todos
"""


def nota(cuerpo=CUERPO, atribuir=True, **cambios):
    campos = {**CAMPOS, **cambios}
    # Van juntos: una nota comparada con una página no es `solo-fuente`, salvo que la prueba diga otra cosa.
    if campos["contrastado"] != CAMPOS["contrastado"] and "respaldo" not in cambios:
        campos["respaldo"] = "oficial"
    # Una nota `solo-fuente` dice quién lo cuenta: cada prueba no tiene que repetirlo en su cuerpo.
    if atribuir and campos["respaldo"] == "solo-fuente" and CANAL not in cuerpo:
        cuerpo = f"Según {CANAL}.\n\n{cuerpo}"
    campos = {clave: valor for clave, valor in campos.items() if valor is not OMITIR}
    cabecera = yaml.safe_dump(campos, allow_unicode=True, sort_keys=False, width=1000)
    return f"---\n{cabecera}---\n\n{cuerpo}"


def nota_privada(cuerpo="El turno de noche apunta cada corte en la libreta azul del mostrador.\n", **cambios):
    """Sin los textos de las notas públicas de prueba: si no, cada pública sería una copia de esta."""
    propios = {
        "para_que": "Saber cuánto cuesta de verdad cada entrega de gas.",
        "cuando_usar": "Antes de pedir otro depósito para el almacén del norte.",
        "cuando_no": "Si la compra ya está cerrada por contrato hasta junio.",
    }
    return nota(cuerpo, **{**propios, **cambios})


def ficha(titulo="Cómo reintentar sin molestar", canal=CANAL):
    return (
        f"---\ntitle: {titulo}\ncanal: {canal}\nfecha: 2026-01-02\n"
        "url: https://example.com/video\n---\n"
    )


class Cerebro(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        base = Path(temporal.name)
        self.repo, self.datos, casa = base / "repo", base / "datos", base / "casa"
        for carpeta in (self.repo, self.datos, casa):
            carpeta.mkdir()
        self.entorno = {
            "PATH": os.environ["PATH"],
            "HOME": str(casa),
            "LANG": "C.UTF-8",
            "APRENDER_DIR": str(self.datos),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "UV_CACHE_DIR": CACHE_UV,
            "UV_OFFLINE": "1",
            "UV_PYTHON": sys._base_executable,
            "UV_PYTHON_DOWNLOADS": "never",
        }
        for nombre in ("scripts", ".githooks"):
            if (RAIZ / nombre).exists():
                shutil.copytree(RAIZ / nombre, self.repo / nombre, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(RAIZ / "CATALOGO.md", self.repo)
        self.privadas("# lista inventada", PRIVADA)
        self.transcripcion(VIDEO)
        self.escribir(".gitignore", "borradores/\n__pycache__/\n")
        self.escribir("conocimientos/.gitkeep", "")
        self.escribir("fuentes/.gitkeep", "")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Persona de Prueba")
        self.git("config", "user.email", "persona@example.com")
        self.privada = self.datos / "privado"
        raiz_privada(self.privada)
        self.cerebro("indice")
        self.confirmar("inicio")

    # La raíz privada

    def escribir_privado(self, ruta, texto):
        destino = self.privada / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        return destino

    def git_privado(self, *args):
        return self.git("-C", str(self.privada), *args)

    def borrador_privado(self, slug="plan-secreto", texto=None, con_ficha=True):
        self.escribir_privado(f"borradores/{slug}.md", nota_privada() if texto is None else texto)
        if con_ficha and not (self.privada / "fuentes" / f"{VIDEO}.md").exists():
            self.escribir_privado(f"borradores/fuentes/{VIDEO}.md", ficha())

    def aprobar_privado(self, slug="plan-secreto"):
        self.borrador_privado(slug)
        return self.aprobar(slug)

    def estado_privado(self):
        """Lo mismo que `estado`, de la raíz privada."""
        archivos = {
            str(ruta.relative_to(self.privada)): ruta.read_bytes()
            for ruta in self.privada.rglob("*")
            if ruta.is_file() and ".git" not in ruta.relative_to(self.privada).parts
        }
        return self.git_privado("rev-parse", "HEAD"), self.git_privado("ls-files", "--stage"), archivos

    # Archivos y datos locales

    def escribir(self, ruta, texto):
        destino = self.repo / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        return destino

    def leer(self, ruta):
        return (self.repo / ruta).read_text(encoding="utf-8")

    def privadas(self, *lineas):
        (self.datos / "privadas.txt").write_text("".join(f"{linea}\n" for linea in lineas), encoding="utf-8")

    def transcripcion(self, video, texto=TRANSCRIPCION):
        carpeta = self.datos / "trabajo" / video
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "transcript.md").write_text(texto, encoding="utf-8")

    def destino(self, fuente, texto="privado\n"):
        ruta = self.datos / "destinos" / fuente
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
        return ruta

    def borrador(self, slug="reintentos", texto=None, con_ficha=True):
        self.escribir(f"borradores/{slug}.md", nota() if texto is None else texto)
        if con_ficha and not (self.repo / "fuentes" / f"{VIDEO}.md").exists():
            self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha())

    # Programas

    def correr(self, comando, entrada=None, cwd=None):
        return subprocess.run(comando, cwd=cwd or self.repo, env=self.entorno, input=entrada, capture_output=True, text=True)

    def git(self, *args):
        resultado = self.correr(["git", *args])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout

    def confirmar(self, mensaje):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "--no-verify", "-m", mensaje)

    def cerebro(self, *args):
        return self.correr([sys.executable, str(self.repo / "scripts" / "cerebro.py"), *args])

    def huella(self, slug="reintentos"):
        resultado = self.cerebro("mostrar", slug)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        for linea in resultado.stdout.splitlines():
            if linea.startswith("Huella: "):
                return linea.removeprefix("Huella: ")
        self.fail(f"mostrar no dio huella:\n{resultado.stdout}")

    def aprobar(self, slug="reintentos"):
        resultado = self.cerebro("aprobar", slug, "--huella", self.huella(slug))
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado

    def estado(self):
        """Todo lo que un `aprobar` rechazado debe dejar como estaba."""
        archivos = {
            str(ruta.relative_to(self.repo)): ruta.read_bytes()
            for ruta in self.repo.rglob("*")
            if ruta.is_file() and ".git" not in ruta.relative_to(self.repo).parts and "__pycache__" not in ruta.parts
        }
        return self.git("rev-parse", "HEAD"), self.git("ls-files", "--stage"), archivos

    def rechaza(self, motivo, slug="reintentos", huella="0" * 64):
        """`validar` falla por `motivo` y `aprobar` no publica, también por ese motivo."""
        validacion = self.cerebro("validar", slug)
        self.assertNotEqual(validacion.returncode, 0, validacion.stdout)
        self.assertIn(motivo, validacion.stderr)
        antes = self.estado()
        aprobacion = self.cerebro("aprobar", slug, "--huella", huella)
        self.assertNotEqual(aprobacion.returncode, 0, aprobacion.stdout)
        self.assertIn(motivo, aprobacion.stderr)
        self.assertEqual(self.estado(), antes)
        return validacion.stderr


def hoy():
    return datetime.date.today()
