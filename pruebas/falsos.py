"""Una máquina de mentira: HOME y datos temporales, y programas falsos que apuntan cómo los llamaron."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# Lo único real que ven las pruebas además de git: las utilidades que usa un script de consola.
BASICOS = ("bash", "cat", "chmod", "dirname", "find", "grep", "ln", "mkdir", "mv", "rm", "tail")

# Cabecera común de los programas falsos: apuntan la llamada y leen de `guion.json` qué deben hacer.
COMUN = """#!{python}
import json, os, sys, time
from pathlib import Path
base = Path({base!r})
argv = sys.argv[1:]
with open(base / "llamadas.jsonl", "a", encoding="utf-8") as registro:
    entorno = {{k: os.environ.get(k) for k in ("PATH", "XDG_CONFIG_HOME", "CLAUDETUBE_CACHE", "CLAUDETUBE_BROWSER")}}
    registro.write(json.dumps({{"programa": {nombre!r}, "argv": argv, "cwd": os.getcwd(), "entorno": entorno}}) + "\\n")
guion = json.loads((base / "guion.json").read_text(encoding="utf-8")) if (base / "guion.json").exists() else {{}}
"""


class Maquina(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name).resolve()
        self.repo, self.casa, self.datos = self.base / "repo", self.base / "casa", self.base / "datos"
        self.bin, basicos = self.base / "bin", self.base / "basicos"
        for carpeta in (self.repo, self.casa, self.bin, basicos):
            carpeta.mkdir()
        for nombre in BASICOS:
            (basicos / nombre).symlink_to(shutil.which(nombre))
        self.entorno = {
            "PATH": f"{self.bin}{os.pathsep}{basicos}",
            "HOME": str(self.casa),
            "LANG": "C.UTF-8",
            "APRENDER_DIR": str(self.datos),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        shutil.copytree(RAIZ / "scripts", self.repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(RAIZ / "CATALOGO.md", self.repo)
        self.guion = {}

    def falso(self, nombre, cuerpo, carpeta=None):
        ruta = (carpeta or self.bin) / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(COMUN.format(python=sys.executable, base=str(self.base), nombre=nombre) + cuerpo, encoding="utf-8")
        ruta.chmod(0o755)
        return ruta

    def guionizar(self, **datos):
        self.guion.update(datos)
        (self.base / "guion.json").write_text(json.dumps(self.guion), encoding="utf-8")

    def llamadas(self, programa=None):
        registro = self.base / "llamadas.jsonl"
        lineas = registro.read_text(encoding="utf-8").splitlines() if registro.exists() else []
        todas = [json.loads(linea) for linea in lineas]
        return [llamada for llamada in todas if programa in (None, llamada["programa"])]

    def correr(self, comando, entrada="", cwd=None):
        return subprocess.run(
            comando, cwd=cwd or self.repo, env=self.entorno, input=entrada, capture_output=True, text=True, timeout=60
        )

    def script(self, nombre, *args, **opciones):
        return self.correr([sys.executable, str(self.repo / "scripts" / nombre), *args], **opciones)

    def foto(self, carpeta):
        """Archivos, contenidos y permisos: para comprobar que algo no cambió."""
        if not carpeta.exists():
            return None
        return {
            str(ruta.relative_to(carpeta)): (ruta.stat().st_mode, ruta.read_bytes() if ruta.is_file() else None)
            for ruta in [carpeta, *carpeta.rglob("*")]
        }
