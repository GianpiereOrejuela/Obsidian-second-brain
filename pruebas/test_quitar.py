"""`quitar` retira una nota publicada en un commit, sin dejar enlaces rotos ni fichas vacías."""

import unittest

from base import VIDEO, Cerebro, ficha, nota

FICHA = f"fuentes/{VIDEO}.md"
NOTA = "conocimientos/reintentos.md"
OTRO_VIDEO = "otroVideo_1"


class Quitar(Cerebro):
    def setUp(self):
        super().setUp()
        self.borrador()
        self.aprobar()

    def otra(self, cuerpo="Otra idea distinta.\n", **cambios):
        self.borrador("otra-idea", nota(cuerpo, **cambios))
        self.aprobar("otra-idea")

    def de_otro_video(self, cuerpo="Sale de otro video.\n", **cambios):
        self.transcripcion(OTRO_VIDEO)
        self.escribir(f"borradores/fuentes/{OTRO_VIDEO}.md", ficha("Segundo video"))
        campos = {"fuentes": [f"[[{OTRO_VIDEO}|00:10]]"], **cambios}
        self.borrador("aparte", nota(cuerpo, **campos), con_ficha=False)
        self.aprobar("aparte")

    def quitar(self, slug="reintentos"):
        resultado = self.cerebro("quitar", slug)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.cerebro("validar").returncode, 0, self.cerebro("validar").stderr)
        return resultado

    def se_niega(self, motivo, slug="reintentos"):
        antes = self.estado()
        resultado = self.cerebro("quitar", slug)
        self.assertEqual(resultado.returncode, 1, resultado.stdout)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(self.estado(), antes)

    def tocados(self):
        return sorted(self.git("show", "--name-status", "--format=", "HEAD").split("\n"))[1:]

    def test_la_ultima_nota_de_un_video_se_lleva_su_ficha(self):
        antes = self.git("rev-list", "--count", "HEAD")
        self.quitar()
        self.assertEqual(int(self.git("rev-list", "--count", "HEAD")), int(antes) + 1)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "nota: quitar Reintentar con espera creciente")
        self.assertEqual(self.tocados(), [f"D\t{NOTA}", f"D\t{FICHA}", "M\tINDICE.md"])
        self.assertFalse((self.repo / NOTA).exists())
        self.assertFalse((self.repo / FICHA).exists())
        self.assertIn("Todavía no hay notas", self.leer("INDICE.md"))

    def test_la_ficha_con_otras_notas_se_queda_al_dia(self):
        self.otra()
        self.quitar()
        self.assertEqual(self.tocados(), [f"D\t{NOTA}", "M\tINDICE.md", f"M\t{FICHA}"])
        self.assertIn("## Notas\n\n- [[otra-idea]]\n", self.leer(FICHA))
        self.assertNotIn("reintentos", self.leer(FICHA))
        self.assertNotIn("reintentos", self.leer("INDICE.md"))

    def test_solo_toca_las_fichas_de_los_videos_de_esa_nota(self):
        self.de_otro_video()
        self.quitar()
        self.assertTrue((self.repo / "fuentes" / f"{OTRO_VIDEO}.md").is_file())
        self.assertFalse((self.repo / FICHA).exists())

    def test_se_niega_si_otra_nota_la_enlaza_y_dice_cual(self):
        for nombre, cambios in {
            "en una relación": dict(requiere=["[[reintentos]]"]),
            "en el cuerpo": dict(cuerpo="Mira [[reintentos|los reintentos]].\n"),
        }.items():
            with self.subTest(nombre):
                self.otra(**cambios)
                self.se_niega("conocimientos/otra-idea.md")
                self.quitar("otra-idea")

    def test_se_niega_si_otra_nota_enlaza_la_ficha_que_se_iria(self):
        for nombre, cambios in {
            "en el cuerpo": dict(cuerpo=f"Mira [[{VIDEO}]].\n"),
            "en la cabecera": dict(para_que=f"Ampliar lo que cuenta [[{VIDEO}|el primer video]]."),
        }.items():
            with self.subTest(nombre):
                self.de_otro_video(**cambios)
                self.se_niega(f"conocimientos/aparte.md: enlaza [[{VIDEO}]]")
                self.quitar("aparte")

    def test_un_enlace_a_una_ficha_que_se_queda_no_la_retiene(self):
        self.otra()
        self.de_otro_video(f"Mira [[{VIDEO}]].\n")
        self.quitar()
        self.assertTrue((self.repo / FICHA).is_file())

    def test_un_enlace_dentro_de_un_bloque_de_codigo_no_la_retiene(self):
        self.otra("```\n[[reintentos]]\n```\n")
        self.quitar()

    def test_una_que_cita_una_fuente_ahora_privada_se_quita_si_es_la_unica(self):
        """`destilar.py` y `verificar.py` ofrecen esta salida, y solo en este caso."""
        self.de_otro_video(fuentes=[f"[[{VIDEO}|02:15]]", f"[[{OTRO_VIDEO}|00:10]]"])
        self.destino(OTRO_VIDEO)
        self.quitar("aparte")
        self.assertFalse((self.repo / "fuentes" / f"{OTRO_VIDEO}.md").exists())
        self.otra()
        self.destino(VIDEO)
        self.se_niega("nombra una nota o una fuente privada")

    def test_las_que_comparten_una_fuente_ahora_privada_se_quitan_haciendola_publica_un_momento(self):
        """La otra salida que ofrecen `destilar.py` y `verificar.py`."""
        self.otra()
        self.destino(VIDEO)
        for orden in (("destino", VIDEO, "publico"), ("quitar", "reintentos"), ("quitar", "otra-idea"), ("destino", VIDEO, "privado")):
            resultado = self.cerebro(*orden)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertFalse((self.repo / FICHA).exists())

    def test_no_existe_o_el_slug_esta_mal(self):
        self.se_niega("no existe", "nada")
        self.se_niega("mal formado", "../fuentes/reintentos")

    def test_cambios_sin_commit_o_preparados(self):
        self.escribir(NOTA, self.leer(NOTA) + "Retoque a mano.\n")
        self.se_niega("cambios sin commit")
        self.git("checkout", "-q", "--", NOTA)
        self.escribir("apuntes.txt", "cosa mía\n")
        self.git("add", "apuntes.txt")
        self.se_niega("área de preparación")

    def test_un_hook_que_impide_el_commit_lo_deja_todo_como_estaba(self):
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        self.se_niega("git commit falló")

    def test_un_hook_que_devuelve_la_nota_no_cuela(self):
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(f"#!/bin/sh\necho vuelve > {NOTA}; git add {NOTA}\n")
        hook.chmod(0o755)
        self.se_niega("no quedó como se aprobó")

    def test_un_titulo_que_ya_es_privado_no_va_al_mensaje(self):
        self.privadas("espera creciente")
        self.quitar_sin_validar()
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "nota: quitar «oculto»")

    def quitar_sin_validar(self):
        resultado = self.cerebro("quitar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


if __name__ == "__main__":
    unittest.main()
