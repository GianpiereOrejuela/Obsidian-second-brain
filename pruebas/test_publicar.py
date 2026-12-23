"""El camino normal: validar, mostrar, aprobar e índice."""

import datetime
import hashlib
import importlib.util
import re
import sys
import unittest

import yaml

from base import CAMPOS, RAIZ, VIDEO, Cerebro, ficha, hoy, nota

sys.path.insert(0, str(RAIZ / "scripts"))


def cabecera(texto):
    return yaml.safe_load(texto.split("---\n")[1])


class Validar(Cerebro):
    def test_acepta_un_borrador_correcto(self):
        self.borrador()
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_sin_slug_revisa_lo_publicado(self):
        self.borrador()
        self.aprobar()
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_sin_slug_detecta_un_indice_atrasado(self):
        self.borrador()
        self.aprobar()
        self.escribir("INDICE.md", "# Índice\n")
        resultado = self.cerebro("validar")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("INDICE.md: no está al día", resultado.stderr)

    def test_sin_slug_avisa_si_no_puede_comprobar_la_copia(self):
        self.borrador()
        self.aprobar()
        (self.datos / "trabajo" / VIDEO / "transcript.md").unlink()
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("aviso", resultado.stderr)

    def test_ignora_los_ajustes_ocultos_de_obsidian(self):
        self.escribir("conocimientos/.obsidian/app.json", "{}")
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_el_ejemplo_del_formato_es_valido(self):
        bloques = re.findall(r"^```markdown\n(.*?)^```", (RAIZ / "FORMATO.md").read_text(encoding="utf-8"), re.M | re.S)
        self.assertEqual(len(bloques), 2, "FORMATO.md trae una nota y una ficha de ejemplo")
        texto_nota, texto_ficha = bloques
        video = re.search(r"\[\[([^\]|]+)\|", texto_nota).group(1)
        self.transcripcion(video)
        self.escribir("borradores/ejemplo.md", texto_nota)
        self.escribir(f"borradores/fuentes/{video}.md", texto_ficha)
        resultado = self.cerebro("validar", "ejemplo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class Mostrar(Cerebro):
    def test_ensena_lo_que_se_publicaria_sin_escribir(self):
        self.borrador()
        antes = self.estado()
        salida = self.cerebro("mostrar", "reintentos").stdout
        self.assertEqual(self.estado(), antes)
        self.assertIn("Crea la nota nueva conocimientos/reintentos.md", salida)
        self.assertIn(f"aprobado: {hoy()}", salida)
        self.assertIn("revisar: ", salida)
        self.assertIn("- [[reintentos]]", salida)
        self.assertIn(f"+- [[reintentos]] (tecnica · automatizacion · solo-fuente): {CAMPOS['para_que']}", salida)
        self.assertRegex(salida, r"Huella: [0-9a-f]{64}")

    def test_la_huella_cubre_los_bytes_y_sus_rutas(self):
        self.borrador()
        huella = self.huella()
        self.cerebro("aprobar", "reintentos", "--huella", huella)
        suma = hashlib.sha256()
        for ruta in sorted(["INDICE.md", "conocimientos/reintentos.md", f"fuentes/{VIDEO}.md"]):
            datos = (self.repo / ruta).read_bytes()
            suma.update(f"{ruta}\0{len(datos)}\0".encode() + datos)
        self.assertEqual(suma.hexdigest(), huella)

    def test_dice_que_reemplaza_una_nota_existente(self):
        self.borrador()
        self.aprobar()
        self.borrador(texto=nota("Versión corregida.\n"))
        salida = self.cerebro("mostrar", "reintentos").stdout
        self.assertIn("Reemplaza la nota existente conocimientos/reintentos.md", salida)


class Aprobar(Cerebro):
    def test_publica_en_un_solo_commit_y_retira_el_borrador(self):
        self.borrador()
        antes = self.git("rev-list", "--count", "HEAD")
        self.aprobar()
        self.assertEqual(int(self.git("rev-list", "--count", "HEAD")), int(antes) + 1)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), f"nota: {CAMPOS['title']}")
        tocados = self.git("show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(
            sorted(tocados), ["INDICE.md", "conocimientos/reintentos.md", f"fuentes/{VIDEO}.md"]
        )
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertFalse((self.repo / "borradores" / "reintentos.md").exists())
        self.assertFalse((self.repo / "borradores" / "fuentes" / f"{VIDEO}.md").exists())
        publicada = cabecera(self.leer("conocimientos/reintentos.md"))
        self.assertEqual(publicada["aprobado"], hoy())
        self.assertGreater(publicada["revisar"], hoy() + datetime.timedelta(days=178))
        self.assertIn("- [[reintentos]]", self.leer(f"fuentes/{VIDEO}.md"))

    def test_ignora_los_borradores_apartados(self):
        """`borradores/antes/` guarda los de la primera destilación: ni se validan ni se publican."""
        self.escribir("borradores/antes/reintentos.md", "sin cabecera")
        self.escribir("borradores/antes/otra.md", "sin cabecera")
        self.assertNotEqual(self.cerebro("validar", "otra").returncode, 0)
        self.assertNotEqual(self.cerebro("validar", "antes/reintentos").returncode, 0)
        self.borrador()
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.aprobar()
        self.assertEqual(self.leer("borradores/antes/reintentos.md"), "sin cabecera")
        self.assertEqual(self.leer("borradores/antes/otra.md"), "sin cabecera")
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_respeta_la_fecha_de_revision_del_borrador(self):
        self.borrador(texto=nota(revisar=datetime.date(2030, 1, 31)))
        self.aprobar()
        self.assertEqual(cabecera(self.leer("conocimientos/reintentos.md"))["revisar"], datetime.date(2030, 1, 31))

    def test_una_segunda_nota_del_mismo_video_actualiza_la_ficha(self):
        self.borrador()
        self.aprobar()
        self.borrador("otra-idea", nota("Otra idea distinta.\n", requiere=["[[reintentos]]"]))
        self.aprobar("otra-idea")
        texto = self.leer(f"fuentes/{VIDEO}.md")
        self.assertIn("- [[otra-idea]]\n- [[reintentos]]\n", texto)
        self.assertIn("canal: Canal Inventado", texto)

    def test_reemplazar_con_otra_fuente_actualiza_las_dos_fichas(self):
        self.borrador()
        self.aprobar()
        otro = "-otro_video"
        self.transcripcion(otro)
        self.escribir("borradores/reintentos.md", nota(fuentes=[f"[[{otro}|00:10]]"]))
        self.escribir(f"borradores/fuentes/{otro}.md", ficha("Otro video"))
        self.aprobar()
        self.assertIn("- [[reintentos]]", self.leer(f"fuentes/{otro}.md"))
        self.assertNotIn("- [[reintentos]]", self.leer(f"fuentes/{VIDEO}.md"))
        self.assertEqual(self.git("status", "--porcelain"), "")


class Indice(Cerebro):
    def test_agrupa_por_area_con_tipo_y_temas_de_forma_determinista(self):
        for slug, area, tipo, temas in (
            ("zeta", "programacion", "tecnica", ["webs"]),
            ("beta", "ia", "practica", ["agentes", "webs"]),
            ("alfa", "programacion", "advertencia", ["webs"]),
        ):
            self.escribir(f"conocimientos/{slug}.md", nota(area=area, tipo=tipo, tags=temas, aprobado=hoy(), revisar=hoy()))
        self.assertEqual(self.cerebro("indice").returncode, 0)
        primero = self.leer("INDICE.md")
        self.cerebro("indice")
        self.assertEqual(self.leer("INDICE.md"), primero)
        lineas = [linea for linea in primero.splitlines() if linea.startswith(("## ", "- "))]
        self.assertEqual([linea.split(":")[0] for linea in lineas], [
            "## ia",
            "- [[beta]] (practica · agentes, webs · solo-fuente)",
            "## programacion",
            "- [[alfa]] (advertencia · webs · solo-fuente)",
            "- [[zeta]] (tecnica · webs · solo-fuente)",
        ])
        self.assertIn(CAMPOS["cuando_usar"], primero)

    def test_marca_las_notas_que_solo_respalda_su_fuente_y_ninguna_otra(self):
        doc = "https://docs.example.com/reintentos.md"
        for slug, cambios in (
            ("fuente", {}),
            ("oficial", {"contrastado": doc}),
            ("otra-pagina", {"respaldo": "corroborado", "contrastado": doc}),
        ):
            self.escribir(f"conocimientos/{slug}.md", nota(**cambios, aprobado=hoy(), revisar=hoy()))
        self.assertEqual(self.cerebro("indice").returncode, 0)
        lineas = [linea.split(":")[0] for linea in self.leer("INDICE.md").splitlines() if linea.startswith("- ")]
        self.assertEqual(
            lineas,
            [
                "- [[fuente]] (tecnica · automatizacion · solo-fuente)",
                "- [[oficial]] (tecnica · automatizacion)",
                "- [[otra-pagina]] (tecnica · automatizacion)",
            ],
        )


class SeisMeses(unittest.TestCase):
    def test_recorta_al_ultimo_dia_del_mes(self):
        especificacion = importlib.util.spec_from_file_location("cerebro", RAIZ / "scripts" / "cerebro.py")
        modulo = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(modulo)
        self.assertEqual(modulo.seis_meses_despues(datetime.date(2026, 8, 31)), datetime.date(2027, 2, 28))
        self.assertEqual(modulo.seis_meses_despues(datetime.date(2026, 1, 15)), datetime.date(2026, 7, 15))


if __name__ == "__main__":
    unittest.main()
