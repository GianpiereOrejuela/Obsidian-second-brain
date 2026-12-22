"""`aprobar` publica exactamente lo que se enseñó o no cambia nada."""

import unittest

from base import CUERPO, VIDEO, Cerebro, nota


class Rechazos(Cerebro):
    def rechazado(self, huella, motivo, slug="reintentos"):
        antes = self.estado()
        resultado = self.cerebro("aprobar", slug, "--huella", huella)
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn(motivo, resultado.stderr)
        self.assertEqual(self.estado(), antes)

    def test_nota_cambiada_despues_de_mostrar(self):
        self.borrador()
        huella = self.huella()
        self.escribir("borradores/reintentos.md", nota(CUERPO + "Una línea que nadie vio.\n"))
        self.rechazado(huella, "la huella no coincide")

    def test_otro_archivo_preparado_en_git(self):
        self.borrador()
        huella = self.huella()
        self.escribir("apuntes.txt", "cosa mía\n")
        self.git("add", "apuntes.txt")
        self.rechazado(huella, "área de preparación")

    def test_cambios_sin_commit_en_lo_publicado(self):
        self.borrador()
        self.aprobar()
        self.borrador("segunda", nota("Otra idea.\n"))
        self.escribir("conocimientos/reintentos.md", self.leer("conocimientos/reintentos.md") + "Retoque a mano.\n")
        self.rechazado(self.huella("segunda"), "cambios sin commit", slug="segunda")

    def test_archivo_nuevo_sin_commit_en_fuentes(self):
        self.borrador()
        huella = self.huella()
        self.escribir("fuentes/.obsidiano", "")
        self.rechazado(huella, "cambios sin commit")

    def test_nada_que_publicar(self):
        self.borrador()
        self.aprobar()
        self.escribir("borradores/reintentos.md", self.leer("conocimientos/reintentos.md"))
        self.rechazado(self.huella(), "no hay nada que publicar")


class CommitFallido(Cerebro):
    def hook_de_commit(self, guion):
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(f"#!/bin/sh\n{guion}\n")
        hook.chmod(0o755)

    def falla_y_restaura(self, motivo):
        self.borrador()
        huella = self.huella()
        antes = self.estado()
        resultado = self.cerebro("aprobar", "reintentos", "--huella", huella)
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn(motivo, resultado.stderr)
        self.assertEqual(self.estado(), antes)

    def test_un_hook_impide_el_commit(self):
        self.hook_de_commit("exit 1")
        self.falla_y_restaura("git commit falló")

    def test_un_hook_reescribe_la_nota(self):
        self.hook_de_commit("echo retoque >> conocimientos/reintentos.md; git add conocimientos/reintentos.md")
        self.falla_y_restaura("no quedó como se aprobó")

    def test_un_hook_mete_otro_archivo(self):
        self.hook_de_commit("echo ajeno > ajeno.txt; git add ajeno.txt")
        self.borrador()
        huella = self.huella()
        cabeza, preparados, archivos = self.estado()
        resultado = self.cerebro("aprobar", "reintentos", "--huella", huella)
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn("no quedó como se aprobó", resultado.stderr)
        self.assertIn("ajeno.txt", resultado.stderr)
        # El archivo de más podría ser de la persona: se nombra y se queda, sin commit ni preparar.
        self.assertEqual(self.estado(), (cabeza, preparados, {**archivos, "ajeno.txt": b"ajeno\n"}))
        self.assertEqual(self.git("status", "--porcelain"), "?? ajeno.txt\n")

    def test_no_se_puede_escribir_un_archivo(self):
        carpeta = self.repo / "fuentes"
        self.addCleanup(carpeta.chmod, 0o755)
        self.borrador()
        huella = self.huella()
        carpeta.chmod(0o500)
        antes = self.estado()
        resultado = self.cerebro("aprobar", "reintentos", "--huella", huella)
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("Permission", resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(self.estado(), antes)


class RetiradaFallida(Cerebro):
    def falla_al_retirar(self, carpeta):
        self.borrador()
        huella = self.huella()
        for ruta in (self.repo / "borradores").rglob("*.md"):
            ruta.chmod(0o600)
        antes = self.estado()
        cerrada = self.repo / carpeta
        self.addCleanup(cerrada.chmod, 0o755)
        cerrada.chmod(0o500)
        resultado = self.cerebro("aprobar", "reintentos", "--huella", huella)
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn("Permission", resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(self.estado(), antes)
        self.assertEqual(self.git("status", "--porcelain"), "")
        for ruta in (self.repo / "borradores").rglob("*.md"):
            self.assertEqual(ruta.stat().st_mode & 0o777, 0o600)

    def test_no_se_puede_retirar_la_nota(self):
        self.falla_al_retirar("borradores")

    def test_se_retira_la_nota_y_falla_la_ficha(self):
        self.falla_al_retirar("borradores/fuentes")


class SinPush(Cerebro):
    def test_aprobar_no_sube_nada(self):
        remoto = self.datos / "remoto.git"
        self.git("init", "-q", "--bare", str(remoto))
        self.git("remote", "add", "origin", str(remoto))
        self.borrador()
        self.aprobar()
        self.assertEqual(self.git("ls-remote", "origin"), "")
        self.assertTrue((self.repo / "fuentes" / f"{VIDEO}.md").is_file())


if __name__ == "__main__":
    unittest.main()
