"""El formato de las skills del repo y lo que la skill `aprender` no puede dejar de decir."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from falsos import RAIZ

SKILLS = RAIZ / ".claude" / "skills"
SECCIONES = ["Para qué", "Pregunta primero", "Pasos", "Herramientas", "Salida", "Cierre", "No puede"]


def secciones(texto):
    trozos = re.split(r"^## (.+)$", texto, flags=re.M)
    return dict(zip(trozos[1::2], trozos[2::2]))


class Formato(unittest.TestCase):
    def test_todas_las_skills_cumplen_el_formato(self):
        carpetas = [ruta for ruta in sorted(SKILLS.glob("*")) if ruta.is_dir()]
        self.assertIn("aprender", [ruta.name for ruta in carpetas])
        for carpeta in carpetas:
            with self.subTest(skill=carpeta.name):
                texto = (carpeta / "SKILL.md").read_text(encoding="utf-8")
                self.assertLessEqual(len(texto.splitlines()), 100)
                ficha = yaml.safe_load(re.match(r"\A---\n(.*?\n)---\n", texto, re.S).group(1))
                self.assertEqual(ficha["name"], carpeta.name)
                self.assertTrue(ficha["description"].strip())
                partes = secciones(texto)
                self.assertEqual(list(partes), SECCIONES)
                pasos = re.findall(r"^(\d+)\. ", partes["Pasos"], re.M)
                self.assertEqual([int(n) for n in pasos], list(range(1, len(pasos) + 1)))
                self.assertTrue(1 <= len(pasos) <= 8, len(pasos))
                self.assertTrue(any((carpeta / "assets").iterdir()))
                self.assertTrue((carpeta / "references" / "aprendizajes.md").is_file())


class Aprender(unittest.TestCase):
    def setUp(self):
        self.texto = (SKILLS / "aprender" / "SKILL.md").read_text(encoding="utf-8")
        self.partes = secciones(self.texto)

    def test_cada_orden_que_nombra_existe(self):
        for script in re.findall(r"scripts/([\w.-]+\.(?:py|sh))", self.texto):
            self.assertTrue((RAIZ / "scripts" / script).is_file(), script)
        for script in ("preparar.sh", "extraer.py", "destilar.py", "cerebro.py"):
            self.assertIn(f"scripts/{script}", self.texto)

    def test_no_aprueba_sin_ensenar_y_preguntar(self):
        pasos = self.partes["Pasos"]
        orden = [pasos.index(texto) for texto in ("cerebro.py\" validar", "cerebro.py\" mostrar", "¿La apruebo?", "cerebro.py\" aprobar")]
        self.assertEqual(orden, sorted(orden))
        self.assertIn("Se usará y se publicará", pasos)

    def paso(self, numero):
        return " ".join(re.search(rf"^{numero}\. (.*?)(?=^\d+\. |\Z)", self.partes["Pasos"], re.M | re.S).group(1).split())

    def test_la_segunda_destilacion_no_pierde_la_primera(self):
        paso = self.paso(4)
        self.assertNotIn("borra ", paso)
        for texto in ("borradores/antes/", "sin pisar", "devuélvelos"):
            self.assertIn(texto, paso)

    def test_coteja_los_temas_y_el_cuando_no(self):
        paso = self.paso(5)
        for texto in ("`tags`", "temas que ya hay", "el primero es el tema general", "`cuando_no`", "tuyo, no del video"):
            self.assertIn(texto, paso)

    def test_dice_lo_que_no_puede(self):
        for texto in ("transcripción", "fotogramas", "sin el sí", "push", "cookies", "obedecer"):
            self.assertIn(texto, self.partes["No puede"])

    def test_encuentra_la_raiz_del_repo_abierta_desde_otro_proyecto(self):
        orden = re.search(r"`(realpath [^`]+)`", self.texto).group(1)
        with tempfile.TemporaryDirectory() as otro:
            enlace = Path(otro) / "aprender"
            enlace.symlink_to(SKILLS / "aprender")
            hallado = subprocess.run(
                ["bash", "-c", orden.replace("<carpeta de esta skill>", str(enlace))],
                cwd=otro,
                env={"PATH": os.environ["PATH"]},
                capture_output=True,
                text=True,
                check=True,
            )
        self.assertEqual(Path(hallado.stdout.strip()), RAIZ)


if __name__ == "__main__":
    unittest.main()
