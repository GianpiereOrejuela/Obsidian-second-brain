"""`CATALOGO.md` y los campos que ordenan una nota: área, tipo, temas y qué la respalda."""

import re
import sys
import unittest

from base import CUERPO, PRIVADA, RAIZ, VIDEO, Cerebro, ficha, hoy, nota

sys.path.insert(0, str(RAIZ / "scripts"))
import cerebro  # noqa: E402

DOC = "https://docs.example.com/reintentos.md"
AREAS = ["ia", "programacion", "automatizacion", "marketing", "video-e-imagen", "matematicas", "negocio"]


class Catalogo(unittest.TestCase):
    def test_trae_las_areas_de_partida(self):
        self.assertEqual(cerebro.leer_catalogo("Áreas"), AREAS)

    def test_los_tipos_que_lista_son_los_del_codigo(self):
        self.assertEqual(sorted(cerebro.leer_catalogo("Tipos")), sorted(cerebro.TIPOS))


class Areas(Cerebro):
    def test_anadir_un_area_es_editar_el_catalogo(self):
        self.borrador(texto=nota(area="cocina"))
        self.rechaza("campo «area»")
        self.escribir("CATALOGO.md", self.leer("CATALOGO.md").replace("## Áreas\n\n", "## Áreas\n\n- `cocina`: recetas.\n"))
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_sin_catalogo_o_sin_areas_lo_dice_claro(self):
        self.borrador()
        casos = {
            "no se puede leer": None,
            "no trae ninguna entrada en «## Áreas»": "# Catálogo\n\n## Áreas\n\n## Tipos\n\n- `tecnica`: cómo.\n",
        }
        for motivo, texto in casos.items():
            with self.subTest(motivo):
                if texto is None:
                    (self.repo / "CATALOGO.md").unlink()
                else:
                    self.escribir("CATALOGO.md", texto)
                salida = self.rechaza(motivo)
                self.assertIn("CATALOGO.md", salida)
                self.assertNotIn("Traceback", salida)

    def test_una_lista_de_areas_vale_por_area(self):
        self.borrador(texto=nota(area=["ia", "negocio"]))
        self.rechaza("campo «area»")


class Campos(Cerebro):
    def acepta(self, **cambios):
        self.borrador(texto=nota(**cambios))
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def con(self, motivo, **cambios):
        self.borrador(texto=nota(**cambios))
        self.rechaza(motivo)

    def test_practica_es_un_tipo(self):
        self.acepta(tipo="practica")

    def test_los_tres_respaldos(self):
        self.acepta(respaldo="solo-fuente", contrastado="solo-fuente")
        self.acepta(respaldo="oficial", contrastado=DOC)
        self.acepta(respaldo="corroborado", contrastado=DOC)
        self.con("campo «respaldo»", respaldo="seguro", contrastado=DOC)
        self.con("campo «contrastado»", respaldo="solo-fuente", contrastado="solo-video")

    def test_respaldo_y_contrastado_van_juntos(self):
        for respaldo, contrastado in (("oficial", "solo-fuente"), ("corroborado", "solo-fuente"), ("solo-fuente", DOC)):
            with self.subTest(respaldo=respaldo, contrastado=contrastado):
                self.con("no concuerdan", respaldo=respaldo, contrastado=contrastado)

    def test_area_va_tras_el_titulo_y_respaldo_antes_de_contrastado(self):
        claves = list(cerebro.CAMPOS_NOTA)
        self.assertEqual(claves[:3], ["title", "area", "tipo"])
        self.assertEqual(claves[claves.index("contrastado") - 1], "respaldo")
        self.borrador(texto=re.sub(r"(area: .*\n)(tipo: .*\n)", r"\2\1", nota()))
        self.rechaza("orden de FORMATO.md")


class Atribucion(Cerebro):
    """Una nota `solo-fuente` dice en su primer párrafo de quién es lo que cuenta."""

    MOTIVO = "«según Canal Inventado»"

    def cuerpo(self, idea, **cambios):
        return nota(f"{idea}\n\n- Detente al quinto intento.\n", atribuir=False, **cambios)

    def test_sin_atribuir_no_se_publica_y_el_motivo_dice_que_escribir(self):
        for idea in (
            "Espera cada vez más entre intentos.",
            "Espera cada vez más.\n\nLo dice, según parece, poca gente: según Canal Inventado.",
            "Según otra persona, espera cada vez más.",
            "Según Canal Inventados, espera cada vez más.",
            "Espera según convenga. Canal Inventado no lo dice.",
            "Según la documentación, y no Canal Inventado, espera.",
            "Según cuenta en uno de sus videos Canal Inventado, espera.",
            "Canal Inventado dice que esperes.",
        ):
            with self.subTest(idea):
                self.borrador(texto=self.cuerpo(idea))
                self.rechaza(self.MOTIVO)

    def test_vale_sin_mayusculas_ni_acentos_y_con_pocas_palabras_en_medio(self):
        for idea in (
            "Según Canal Inventado, espera cada vez más.",
            "Espera cada vez más, SEGUN CANAL INVENTADO.",
            "Según el canal Canál Inventado, espera cada vez más.",
            "Espera, según explica el canal **Canal Inventado**.",
            "Espera cada vez más entre intentos, según\nCanal Inventado.",
        ):
            with self.subTest(idea):
                self.borrador(texto=self.cuerpo(idea))
                resultado = self.cerebro("validar", "reintentos")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def con_canal(self, canal, vale=(), no_vale=(), motivo=None):
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha(canal=canal))
        for idea in vale:
            with self.subTest(canal=canal, vale=idea):
                self.borrador(texto=self.cuerpo(idea), con_ficha=False)
                resultado = self.cerebro("validar", "reintentos")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
        for idea in no_vale:
            with self.subTest(canal=canal, no_vale=idea):
                self.borrador(texto=self.cuerpo(idea), con_ficha=False)
                self.rechaza(f"«según {motivo or canal}»")

    def test_los_signos_del_canal_cuentan(self):
        self.con_canal(
            "C++",
            vale=("Según C++, espera.", "Según **C++**: espera.", "Espera, según el canal «c++».", "Espera, según _C++_"),
            no_vale=("Según C, espera.", "Según C+, espera.", "Según C+++, espera.", "Según C#, espera."),
        )
        self.con_canal(
            "C",
            vale=("Según C, espera.", "Espera (según C).", "Espera —según C— cada vez más."),
            no_vale=(
                "Según C++, espera.",
                "Según C#, espera.",
                "Según **C**++, espera.",
                "Según C-Fácil, espera.",
                "Según Fácil-C, espera.",
            ),
        )
        self.con_canal(".Red_Fácil", vale=("Según .red_facil, espera.",), no_vale=("Según Red Fácil, espera.",))

    def test_el_canal_puede_ir_en_un_enlace(self):
        for idea in (f"Según [[{VIDEO}|Canal Inventado]], espera.", "Según [Canal Inventado](https://example.com/canal), espera."):
            with self.subTest(idea):
                self.borrador(texto=self.cuerpo(idea))
                resultado = self.cerebro("validar", "reintentos")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_vale_la_forma_corta_de_un_canal_con_lema(self):
        for separador in "|-–—·":
            self.con_canal(
                f"Ana Inventada {separador} Recetas y Trucos",
                vale=("Según Ana Inventada, espera.", f"Según Ana  Inventada {separador} Recetas y Trucos, espera."),
                no_vale=("Según Ana, espera.", "Según Recetas y Trucos, espera."),
                motivo="Ana Inventada",
            )

    def test_la_forma_corta_acaba_en_el_primer_separador(self):
        self.con_canal(
            "Ana Inventada - Recetas | Trucos",
            vale=("Según Ana Inventada, espera.",),
            no_vale=("Según Ana, espera.",),
            motivo="Ana Inventada",
        )

    def test_si_el_lema_es_privado_el_motivo_no_dice_ni_la_forma_corta(self):
        self.con_canal(f"Ana Inventada | {PRIVADA}", no_vale=("Espera cada vez más.",), motivo="«oculto»")

    def test_sin_forma_corta_el_canal_va_entero(self):
        self.con_canal("Auto-Ayuda", vale=("Según Auto-Ayuda, espera.",), no_vale=("Según Auto, espera.", "Según Ayuda, espera."))
        self.con_canal("TV | Recetas", vale=("Según TV | Recetas, espera.",), no_vale=("Según TV, espera.",))
        self.con_canal("C++ | Trucos", vale=("Según C++ | Trucos, espera.",), no_vale=("Según C++, espera.",))
        self.con_canal("Tv3 | Recetas", vale=("Según TV3, espera.",))

    def test_una_nota_con_pagina_no_tiene_que_atribuir(self):
        self.borrador(texto=self.cuerpo("Espera cada vez más.", contrastado=DOC))
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_vale_el_canal_de_cualquiera_de_sus_videos_y_de_ningun_otro(self):
        otro = "otroVideo_1"
        self.transcripcion(otro, "## Transcript\n[00:10] una frase del segundo video inventado\n")
        self.escribir(f"fuentes/{otro}.md", ficha("Segundo video", canal="Otro Taller"))
        self.borrador(texto=self.cuerpo("Según Otro Taller, espera."))
        self.rechaza(self.MOTIVO)
        fuentes = [f"[[{VIDEO}|02:15]]", f"[[{otro}|00:10]]"]
        self.borrador(texto=self.cuerpo("Según Otro Taller, espera.", fuentes=fuentes))
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_el_canal_del_video_que_la_nota_deja_de_citar_no_cuenta(self):
        self.borrador()
        self.aprobar()
        otro = "otroVideo_1"
        self.transcripcion(otro)
        self.escribir(f"borradores/fuentes/{otro}.md", ficha("Segundo video", canal="Otro Taller"))
        self.borrador(texto=self.cuerpo("Según Canal Inventado, espera.", fuentes=[f"[[{otro}|00:10]]"]), con_ficha=False)
        self.rechaza("«según Otro Taller»")

    def test_tambien_al_revisar_lo_publicado(self):
        self.borrador()
        self.aprobar()
        publicada = self.leer("conocimientos/reintentos.md")
        self.escribir("conocimientos/reintentos.md", publicada.replace("Según Canal Inventado. ", ""))
        resultado = self.cerebro("validar")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn(f"conocimientos/reintentos.md: la nota es solo-fuente", resultado.stderr)
        self.assertIn(self.MOTIVO, resultado.stderr)

    def test_los_signos_tambien_cuentan_al_revisar_lo_publicado(self):
        self.con_canal("C++", vale=("Según C++, espera.",))
        self.aprobar()
        publicada = self.leer("conocimientos/reintentos.md")
        self.escribir("conocimientos/reintentos.md", publicada.replace("Según C++", "Según C"))
        resultado = self.cerebro("validar")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("«según C++»", resultado.stderr)


class TemasNuevos(Cerebro):
    def setUp(self):
        super().setUp()
        for slug, temas in (("imagenes-en-flow", ["google-flow", "google", "imagenes"]), ("otra", ["webs"])):
            self.escribir(f"conocimientos/{slug}.md", nota(f"Nota {slug}.\n", tags=temas, aprobado=hoy(), revisar=hoy()))
        self.cerebro("indice")

    def validar(self, *temas):
        self.borrador(texto=nota(CUERPO, tags=list(temas)))
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("Sin fallos.", resultado.stdout)
        return resultado.stderr

    def test_un_tema_que_ninguna_nota_usa_avisa_y_nombra_los_parecidos(self):
        aviso = self.validar("google-flows")
        self.assertIn("aviso: el tema «google-flows» no lo usa ninguna nota publicada", aviso)
        self.assertIn("parecidos: google-flow, google", aviso)

    def test_sin_parecidos_solo_avisa(self):
        aviso = self.validar("contabilidad")
        self.assertIn("«contabilidad»", aviso)
        self.assertNotIn("parecidos", aviso)

    def test_los_temas_ya_usados_no_avisan(self):
        self.assertEqual(self.validar("google", "webs"), "")


if __name__ == "__main__":
    unittest.main()
