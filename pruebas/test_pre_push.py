"""El control antes del push, con `git push` de verdad contra un remoto local."""

import subprocess
import sys
import unittest
from pathlib import Path

from base import PRIVADA, RAIZ, Cerebro, hoy, nota

HOME_REAL = "/ho" + "me/" + "juanperez"
CLAVE = "AKIA" + "ABCDEFGHIJKLMNOP"


class ConRemoto(Cerebro):
    def setUp(self):
        super().setUp()
        remoto = self.datos / "remoto.git"
        self.git("init", "-q", "--bare", str(remoto))
        self.git("remote", "add", "origin", str(remoto))
        self.git("config", "core.hooksPath", ".githooks")

    def empujar(self, *args):
        return self.correr(["git", "push", "origin", *(args or ["main"])])

    def pasa(self, *args):
        resultado = self.empujar(*args)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def bloquea(self, motivo, *args):
        antes = self.git("ls-remote", "origin")
        resultado = self.empujar(*args)
        self.assertNotEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn(motivo, resultado.stderr)
        self.assertEqual(self.git("ls-remote", "origin"), antes)
        return resultado.stderr

    def con_archivo(self, ruta, texto, mensaje="cambio"):
        self.escribir(ruta, texto)
        self.confirmar(mensaje)


class Contenido(ConRemoto):
    def test_un_repo_limpio_pasa_como_rama_nueva_y_como_existente(self):
        self.pasa()
        self.con_archivo("apuntes.md", "nada privado\n")
        self.pasa()

    def test_palabra_anadida_y_borrada_en_el_commit_siguiente(self):
        for rama_existente in (False, True):
            with self.subTest(rama_existente=rama_existente):
                if rama_existente:
                    self.git("reset", "-q", "--hard", "HEAD~2")
                    self.pasa()
                self.con_archivo("apuntes.md", f"con {PRIVADA.upper()}\n")
                self.git("rm", "-q", "apuntes.md")
                self.confirmar("quitado")
                salida = self.bloquea("palabra de la lista privada")
                self.assertNotIn("violeta", salida.casefold())

    def test_en_el_nombre_de_un_archivo(self):
        self.con_archivo(f"{PRIVADA}.txt", "nada\n")
        salida = self.bloquea("palabra de la lista privada")
        self.assertNotIn(PRIVADA, salida)

    def test_en_el_mensaje(self):
        self.con_archivo("apuntes.md", "nada\n", f"trabajo para {PRIVADA}")
        self.bloquea("palabra de la lista privada")

    def test_en_el_autor_y_en_el_committer(self):
        for campo in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
            with self.subTest(campo):
                self.entorno[campo] = PRIVADA
                self.con_archivo(f"{campo}.md", "nada\n")
                del self.entorno[campo]
                self.bloquea("palabra de la lista privada")
                self.git("reset", "-q", "--hard", "HEAD~1")

    def test_en_el_nombre_de_la_rama(self):
        self.privadas("zorro")
        salida = self.bloquea("palabra de la lista privada", "main:tema/zorro")
        self.assertNotIn("tema/zorro", salida.split("error: failed")[0])

    def test_en_una_etiqueta_anotada(self):
        self.pasa()
        self.git("tag", "-a", "v1", "-m", f"entrega para {PRIVADA}")
        self.bloquea("palabra de la lista privada", "v1")

    def test_clave_y_ruta_de_una_persona(self):
        for texto, motivo in ((CLAVE, "contiene una clave"), (HOME_REAL, "ruta de /home")):
            with self.subTest(motivo):
                self.con_archivo("apuntes.md", f"{texto}\n")
                salida = self.bloquea(motivo)
                self.assertNotIn(texto, salida)
                self.git("reset", "-q", "--hard", "HEAD~1")

    def test_cambio_hecho_al_fusionar(self):
        self.git("switch", "-q", "-c", "otra")
        self.con_archivo("b.md", "b\n")
        self.git("switch", "-q", "main")
        self.con_archivo("a.md", "a\n")
        self.git("merge", "-q", "--no-commit", "--no-ff", "otra")
        self.con_archivo("c.md", f"{PRIVADA}\n", "fusión")
        self.bloquea("palabra de la lista privada")

    def test_un_archivo_que_no_es_texto(self):
        (self.repo / "imagen.bin").write_bytes(b"\x89PNG\x00\x01")
        self.confirmar("imagen")
        self.bloquea("no es texto")


class Borradores(ConRemoto):
    def forzar(self, texto="texto limpio\n"):
        self.escribir("borradores/idea.md", texto)
        self.git("add", "-f", "borradores/idea.md")
        self.git("commit", "-q", "--no-verify", "-m", "forzado")

    def quitar(self):
        self.git("rm", "-q", "borradores/idea.md")
        self.git("commit", "-q", "--no-verify", "-m", "quitado")

    def test_anadido_a_la_fuerza_aunque_se_borre_despues(self):
        self.forzar()
        self.bloquea("borradores/idea.md: es un borrador")
        self.quitar()
        self.bloquea("borradores/idea.md: es un borrador")

    def test_cambiar_uno_bloquea_y_quitarlo_pasa(self):
        self.forzar()
        self.pasa("--no-verify", "main")
        self.forzar("otro texto\n")
        self.bloquea("es un borrador")
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.quitar()
        self.pasa()


class NotasDelArbolFinal(ConRemoto):
    def test_cabecera_mala(self):
        self.con_archivo("conocimientos/idea.md", nota(tipo="receta", aprobado=hoy(), revisar=hoy()))
        self.bloquea("campo «tipo»")

    def test_cabecera_corregida_antes_de_subir_pasa(self):
        self.con_archivo("conocimientos/idea.md", "sin cabecera\n")
        self.con_archivo("conocimientos/idea.md", nota(aprobado=hoy(), revisar=hoy()))
        self.pasa()

    def test_un_archivo_oculto_no_es_una_nota(self):
        self.con_archivo("conocimientos/.obsidian/plantilla.md", "sin cabecera\n")
        self.pasa()

    def test_enlace_simbolico(self):
        (self.repo / "fuentes" / "atajo.md").symlink_to("../INDICE.md")
        self.confirmar("atajo")
        self.bloquea("enlace simbólico")

    def test_una_nota_aprobada_pasa(self):
        self.borrador()
        self.aprobar()
        self.pasa()


class Borrado(ConRemoto):
    def test_borrar_una_rama_pasa(self):
        self.pasa("main:temporal")
        self.pasa(":temporal")
        self.assertEqual(self.git("ls-remote", "origin"), "")


class AnteLaDudaBloquea(ConRemoto):
    def test_sin_lista_privada(self):
        (self.datos / "privadas.txt").unlink()
        self.bloquea("no se publica nada")

    def test_sin_el_programa(self):
        (self.repo / "scripts" / "cerebro.py").unlink()
        self.bloquea("cerebro.py")

    def test_un_commit_remoto_que_no_esta_aqui(self):
        entrada = f"refs/heads/main {self.git('rev-parse', 'HEAD').strip()} refs/heads/main {'1' * 40}\n"
        resultado = self.correr([sys.executable, "scripts/cerebro.py", "pre-push", "origin", "url"], entrada=entrada)
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("git rev-list falló", resultado.stderr)

    def test_una_entrada_que_no_entiende(self):
        resultado = self.correr([sys.executable, "scripts/cerebro.py", "pre-push", "origin", "url"], entrada="algo raro\n")
        self.assertNotEqual(resultado.returncode, 0)


class EsteRepo(Cerebro):
    """Sobre el repo real, con una carpeta de datos vacía. Pasa igual con sus notas subidas o sin subir."""

    def setUp(self):
        super().setUp()
        self.privadas("palabra-que-no-" + "existe-en-el-repo")
        self.dar_por_publicas_sus_paginas(RAIZ)

    def dar_por_publicas_sus_paginas(self, repo):
        """El destino público de cada `web-…` que el repo tiene o tuvo: sin él, lo que no se ha subido sería privado.

        De un `doc-…`, que sale de un archivo, nunca.
        """
        orden = ["git", "log", "--full-history", "--format=", "--name-only", "HEAD", "--", "fuentes/web-*.md"]
        historia = subprocess.run(orden, cwd=repo, capture_output=True, text=True, check=True).stdout.split()
        for ruta in [*map(Path, historia), *(repo / "fuentes").glob("web-*.md")]:
            self.destino(ruta.stem, "publico\n")

    def test_una_nota_de_un_archivo_se_sigue_rechazando(self):
        casos = {
            "apunte-de-pagina": ("web-guia-inventada-0f9e8d", "url: https://example.com/guia"),
            "apunte-de-archivo": ("doc-manual-inventado-a1b2c3", "archivo: manual.pdf"),
        }
        for slug, (fuente, origen) in casos.items():
            self.escribir(f"fuentes/{fuente}.md", f"---\ntitle: Guía inventada\nconsultado: 2026-01-03\n{origen}\n---\n")
            campos = {"fuentes": [f"[[{fuente}|§ Uso]]"], "contrastado": "https://docs.example.com/uso"}
            self.escribir(f"conocimientos/{slug}.md", nota(aprobado=hoy(), revisar=hoy(), **campos))
        self.confirmar("dos apuntes")
        self.dar_por_publicas_sus_paginas(self.repo)
        cabeza = self.git("rev-parse", "HEAD").strip()
        entrada = f"HEAD {cabeza} refs/heads/prueba {'0' * 40}\n"
        resultado = self.correr([sys.executable, "scripts/cerebro.py", "pre-push", "sin-remoto", "url"], entrada=entrada)
        self.assertNotEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("conocimientos/apunte-de-archivo.md: cita una fuente privada", resultado.stderr)
        self.assertNotIn("apunte-de-pagina", resultado.stderr)

    def test_lo_publicado_es_valido_y_el_indice_esta_al_dia(self):
        resultado = self.correr([sys.executable, "scripts/cerebro.py", "validar"], cwd=RAIZ)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_el_control_pasa_sobre_toda_su_historia(self):
        cabeza = subprocess.run(["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
        entrada = f"HEAD {cabeza.strip()} refs/heads/prueba {'0' * 40}\n"
        resultado = self.correr(
            [sys.executable, "scripts/cerebro.py", "pre-push", "sin-remoto", "url"], entrada=entrada, cwd=RAIZ
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


if __name__ == "__main__":
    unittest.main()
