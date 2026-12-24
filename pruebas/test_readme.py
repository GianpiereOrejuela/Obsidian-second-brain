"""El README: cada orden que nombra existe, y las de empezar de cero hacen lo que dice."""

import json
import re
import subprocess
import sys
import unittest

from base import RAIZ, Cerebro

TEXTO = (RAIZ / "README.md").read_text(encoding="utf-8")
BLOQUE = re.compile(r"^[ \t]*```\w*\n(.*?)^[ \t]*```[ \t]*$", re.M | re.S)
BLOQUES = BLOQUE.findall(TEXTO)
# Cada línea de un bloque y cada tramo de código de la prosa.
ORDENES = [linea.strip() for bloque in BLOQUES for linea in bloque.splitlines()]
ORDENES += re.findall(r"`([^`\n]+)`", BLOQUE.sub("", TEXTO))
# Opciones de otros programas que la prosa nombra sueltas.
AJENAS = {"--no-verify"}


class Ordenes(unittest.TestCase):
    def assertOpcion(self, script, opcion):
        codigo = (RAIZ / "scripts" / script).read_text(encoding="utf-8")
        patron = rf"^\s*{opcion}\)" if script.endswith(".sh") else rf'"{opcion}"'
        self.assertRegex(codigo, re.compile(patron, re.M), f"{script} no tiene {opcion}")

    def test_cada_script_subcomando_y_opcion_existen(self):
        nombrados = set()
        for orden in ORDENES:
            if not (hallado := re.search(r"scripts/([\w.-]+)(.*)", orden)):
                continue
            script, resto = hallado.groups()
            with self.subTest(orden):
                self.assertTrue((RAIZ / "scripts" / script).is_file(), script)
                nombrados.add(script)
                for opcion in re.findall(r"(?<!\S)--[\w-]+", resto):
                    self.assertOpcion(script, opcion)
                if script == "cerebro.py" and resto.split():
                    ayuda = [sys.executable, str(RAIZ / "scripts" / script), resto.split()[0], "--help"]
                    self.assertEqual(subprocess.run(ayuda, capture_output=True).returncode, 0, resto)
        self.assertIn("preparar.sh", nombrados)

    def test_las_opciones_sueltas_son_de_preparar(self):
        sueltas = {orden for orden in ORDENES if re.fullmatch(r"--[\w-]+", orden)} - AJENAS
        for opcion in sueltas:
            with self.subTest(opcion):
                self.assertOpcion("preparar.sh", opcion)

    def test_las_skills_el_plugin_y_los_archivos_existen(self):
        for orden in ORDENES:
            if hallado := re.match(r"/([\w-]+)(?: |$)", orden):
                self.assertTrue((RAIZ / ".claude" / "skills" / hallado.group(1) / "SKILL.md").is_file(), orden)
        ajustes = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8"))
        plugins = re.findall(r"claude plugin install (\S+) --scope project", TEXTO)
        self.assertEqual(plugins, ["obsidian@obsidian-skills"])
        self.assertIn(plugins[0], ajustes["enabledPlugins"])
        for destino in re.findall(r"\]\((?!https?://)([^)#]+)", TEXTO):
            self.assertTrue((RAIZ / destino).exists(), destino)

    def test_explica_el_riesgo_de_publicar_sin_preguntar(self):
        seccion = " ".join(TEXTO.split("## Cómo se comprueba una nota")[1].split("\n## ")[0].split())
        for texto in (
            "segundo modelo",
            "cada cita",
            "No es infalible",
            "leerlas antes",
            "uv run scripts/cerebro.py quitar <slug>",
            "historial de git",
            "push",
        ):
            self.assertIn(texto, seccion)

    def test_cuenta_que_pasa_sin_documentacion_y_como_preguntar_el_catalogo(self):
        prosa = " ".join(TEXTO.split())
        for texto in ("no hay documentación", "«según <canal>»", "no que sea cierto", "«¿qué herramientas de Google tengo?»"):
            self.assertIn(texto, prosa)
        self.assertNotIn("| Área |", TEXTO)

    def test_dice_que_se_guarda_como_escribir_los_intereses_y_como_rescatar(self):
        prosa = " ".join(TEXTO.split())
        for texto in (
            "6 o más de 8",
            "otra consulta, aparte",
            "nunca los ve",
            "No llegan",
            "intereses.md",
            "sin nombres de clientes ni datos de una empresa",
            "uv run scripts/destilar.py --rescatar N -- <id>",
        ):
            self.assertIn(texto, prosa)

    def test_dice_que_un_documento_largo_no_se_lee_entero(self):
        prosa = " ".join(TEXTO.split("## Leer documentos y páginas web")[1].split("\n## ")[0].split())
        for texto in ("120.000 caracteres", "no se lee entero", "partes.md", "--partes 4,7-9", "FORMATO.md#documentos-largos"):
            self.assertIn(texto, prosa)
        self.assertNotIn("De momento solo se estudian", prosa)

    def test_cuenta_como_usarlo_y_lo_que_no_esta_probado(self):
        for texto in ("/aprender", "privadas.txt", "--global", "conocimientos.base", "YT_DLP", "Desinstalar", "MIT", "CC BY 4.0"):
            self.assertIn(texto, TEXTO)
        self.assertNotIn("En construcción", TEXTO)
        sin_probar = TEXTO.split("## Lo que no está probado")[1].split("\n## ")[0]
        self.assertIn("macOS", sin_probar)
        for probado in ("sin subtítulos", "Obsidian"):
            self.assertNotIn(probado, sin_probar)


class EmpezarDeCero(Cerebro):
    def test_los_comandos_del_readme_dejan_el_repo_sin_notas_y_listo_para_las_tuyas(self):
        bloques = [bloque for bloque in BLOQUES if "cerebro.py indice" in bloque]
        self.assertEqual(len(bloques), 1)
        self.borrador()
        self.aprobar()
        resultado = self.correr(["bash", "-e", "-c", bloques[0]])
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        for carpeta in ("conocimientos", "fuentes"):
            self.assertEqual([ruta.name for ruta in (self.repo / carpeta).iterdir()], [".gitkeep"])
        self.assertIn("Todavía no hay notas", self.leer("INDICE.md"))
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.cerebro("validar").returncode, 0)
        # Sigue sirviendo: la siguiente nota se publica igual.
        self.borrador()
        self.aprobar()


if __name__ == "__main__":
    unittest.main()
