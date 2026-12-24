"""`quitar` retira una nota publicada en un commit, sin dejar enlaces rotos ni fichas vacías."""

import unittest

from base import PRIVADA, TRANSCRIPCION, VIDEO, Cerebro, ficha, nota, nota_privada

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

    def quitar(self, *slugs):
        resultado = self.cerebro("quitar", *(slugs or ["reintentos"]))
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.cerebro("validar").returncode, 0, self.cerebro("validar").stderr)
        return resultado

    def se_niega(self, motivo, *slugs):
        antes = self.estado()
        resultado = self.cerebro("quitar", *(slugs or ["reintentos"]))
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

    def test_las_que_comparten_una_fuente_ahora_privada_se_quitan_juntas(self):
        """La salida que ofrecen `destilar.py` y `verificar.py`, también si la fuente no puede volver a ser pública."""
        self.otra()
        self.destino(VIDEO)
        self.transcripcion(VIDEO, f"{TRANSCRIPCION}\n[1:03:00] lo cuenta {PRIVADA}\n")
        self.assertEqual(self.cerebro("destino", VIDEO, "publico").returncode, 1)
        for slug in ("reintentos", "otra-idea"):
            self.se_niega("nombra una nota o una fuente privada", slug)
        self.quitar("reintentos", "otra-idea")
        self.assertFalse((self.repo / FICHA).exists())

    def test_las_que_nombran_una_nota_privada_en_su_linea_del_indice_se_quitan_juntas(self):
        self.otra(para_que="Leer antes el plan-de-noche.")
        self.de_otro_video(para_que="Seguir el plan-de-noche.")
        self.escribir_privado("conocimientos/plan-de-noche.md", nota_privada())
        for slug in ("otra-idea", "aparte"):
            self.se_niega("nombra una nota o una fuente privada", slug)
        resultado = self.cerebro("quitar", "otra-idea", "aparte")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertNotIn("plan-de-noche", self.leer("INDICE.md"))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_varias_se_van_en_un_solo_commit_aunque_se_enlacen_entre_si(self):
        self.otra(requiere=["[[reintentos]]"])
        self.de_otro_video(f"Mira [[{VIDEO}]].\n", complementa=["[[otra-idea]]"])
        antes = int(self.git("rev-list", "--count", "HEAD"))
        resultado = self.quitar("otra-idea", "reintentos", "aparte", "otra-idea")
        self.assertEqual(int(self.git("rev-list", "--count", "HEAD")), antes + 1)
        self.assertEqual(self.git("log", "-1", "--format=%B").strip(), "nota: quitar 3 notas")
        slugs = ("otra-idea", "reintentos", "aparte")
        self.assertEqual(resultado.stdout, "".join(f"Retirada: conocimientos/{slug}.md\n" for slug in slugs))
        self.assertEqual(list((self.repo / "fuentes").glob("*.md")), [])
        self.assertIn("Todavía no hay notas", self.leer("INDICE.md"))

    def test_una_repetida_cuenta_una_vez_y_con_una_dice_lo_de_siempre(self):
        resultado = self.quitar("reintentos", "reintentos")
        self.assertEqual(resultado.stdout, f"Retirada: {NOTA}\n")
        self.assertEqual(self.git("log", "-1", "--format=%B").strip(), "nota: quitar Reintentar con espera creciente")

    def test_todas_o_ninguna(self):
        self.otra()
        self.de_otro_video("Mira [[otra-idea]].\n")
        self.aprobar_privado()
        antes = self.estado_privado()
        self.se_niega("conocimientos/aparte.md: enlaza [[otra-idea]]", "reintentos", "otra-idea")
        self.se_niega("no existe", "reintentos", "nada")
        self.se_niega("mal formado", "reintentos", "../x")
        self.se_niega("públicas y privadas: no se quita ninguna", "reintentos", "plan-secreto")
        self.assertEqual(self.estado_privado(), antes)

    def test_una_nota_privada_que_enlaza_una_retiene_todas(self):
        self.otra()
        self.borrador_privado(texto=nota_privada(complementa=["[[otra-idea]]"]))
        self.aprobar("plan-secreto")
        self.se_niega("la enlaza una nota privada; quita antes ese enlace (busca [[otra-idea]]", "reintentos", "otra-idea")

    def test_varias_privadas_en_un_commit_de_la_raiz_privada(self):
        self.aprobar_privado()
        self.borrador_privado("turno-de-tarde", nota_privada("Otra cosa del almacén.\n"))
        self.aprobar("turno-de-tarde")
        publico = self.git("rev-parse", "HEAD")
        resultado = self.cerebro("quitar", "plan-secreto", "turno-de-tarde")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.git_privado("log", "-1", "--format=%s").strip(), "nota: quitar 2 notas")
        self.assertEqual(self.git("rev-parse", "HEAD"), publico)
        self.assertEqual(self.git_privado("status", "--porcelain"), "")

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
        self.otra()
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        self.se_niega("git commit falló")
        self.se_niega("git commit falló", "reintentos", "otra-idea")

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
