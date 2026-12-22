"""`preparar.sh` en una máquina de mentira: ni red ni instalaciones de verdad."""

import shutil
import unittest

from falsos import Maquina

COMMIT = "1c4c890b337b22e1133f7219d280e9fdd4a3f6f8"

# El `python` del entorno falso solo sabe decir si el componente extra de yt-dlp está puesto.
UV = """
if argv[0] == "venv":
    destino = Path(argv[-1])
    (destino / "bin").mkdir(parents=True, exist_ok=True)
    (destino / "bin" / "python").write_text('#!/bin/sh\\n[ -e "${0%/*}/con-extra" ]\\n', encoding="utf-8")
    (destino / "bin" / "python").chmod(0o755)
elif argv[:2] == ["pip", "install"]:
    if guion.get("uv_falla"):
        sys.exit(1)
    destino = Path(argv[argv.index("--python") + 1]).parent
    paquete = argv[-1]
    nombre = "yt-dlp" if paquete.startswith("yt-dlp") else "whisper"
    if "[default]" in paquete:
        (destino / "con-extra").write_text("", encoding="utf-8")
    (destino / nombre).write_text("#!/bin/sh\\necho " + paquete.split("==")[1] + "\\n", encoding="utf-8")
    (destino / nombre).chmod(0o755)
"""

# Delega en el git de verdad salvo lo que necesitaría red o un commit que no se puede inventar.
GIT = """
carpeta = Path(argv[1]) if argv[:1] == ["-C"] else None
orden = argv[2:] if carpeta else argv
quiet = [a for a in orden if a != "-q"]
if quiet[0] == "clone":
    if guion.get("clone_falla"):
        Path(quiet[-1]).mkdir(parents=True)
        sys.exit(128)
    destino = Path(quiet[-1])
    (destino / ".git").mkdir(parents=True)
    (destino / ".git" / "HEAD").write_text("punta", encoding="utf-8")
    script = destino / "skills" / "watch-youtube" / "scripts"
    script.mkdir(parents=True)
    (script / "claudetube.py").write_text("", encoding="utf-8")
elif carpeta and "claudetube" in carpeta.name:
    cabeza = carpeta / ".git" / "HEAD"
    if quiet[0] == "checkout":
        cabeza.write_text(quiet[-1], encoding="utf-8")
    elif quiet[0] == "rev-parse":
        print(cabeza.read_text(encoding="utf-8"))
    elif quiet[0] == "status":
        if (carpeta / "cambio-local").exists():
            print(" M cambio-local")
else:
    os.execv({real!r}, [{real!r}, *argv])
"""


class Preparar(Maquina):
    def setUp(self):
        super().setUp()
        self.real = shutil.which("git")
        self.falso("git", GIT.replace("{real!r}", repr(self.real)))
        self.falso("uv", UV)
        for nombre in ("ffmpeg", "node", "claude"):
            self.falso(nombre, "")
        self.correr([self.real, "init", "-q"])

    def preparar(self, *args, **opciones):
        return self.correr(["bash", str(self.repo / "scripts" / "preparar.sh"), *args], **opciones)

    def listo(self, *args):
        resultado = self.preparar("--si", *args)
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        return resultado

    def hooks(self):
        return self.correr([self.real, "config", "--get", "core.hooksPath"]).stdout.strip()

    def descargas(self):
        return [ll for ll in self.llamadas() if ll["programa"] == "uv" or "clone" in ll["argv"] or "checkout" in ll["argv"]]


class Requisitos(Preparar):
    def test_dice_que_falta_y_como_instalarlo_sin_tocar_nada(self):
        (self.bin / "ffmpeg").unlink()
        (self.bin / "node").unlink()
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 2, resultado.stderr)
        for texto in ("ffmpeg", "node", "apt", "brew"):
            self.assertIn(texto, resultado.stderr)
        self.assertNotIn("claude:", resultado.stderr)
        self.assertFalse(self.datos.exists())
        self.assertEqual(self.hooks(), "")
        self.assertEqual(self.descargas(), [])

    def test_no_usa_sudo(self):
        texto = (self.repo / "scripts" / "preparar.sh").read_text(encoding="utf-8")
        self.assertNotIn("sudo ", texto)


class Instalacion(Preparar):
    def test_pregunta_antes_y_sin_un_si_no_toca_nada(self):
        for entrada in ("", "n\n", "\n"):
            with self.subTest(entrada=entrada):
                resultado = self.preparar(entrada=entrada)
                self.assertEqual(resultado.returncode, 1, resultado.stderr)
                for texto in (str(self.datos), "yt-dlp", "2026.12.12", "claudetube", COMMIT, "privadas.txt"):
                    self.assertIn(texto, resultado.stdout)
                self.assertFalse(self.datos.exists())
                self.assertEqual(self.hooks(), "")
                self.assertEqual(self.descargas(), [])

    def test_con_un_si_instala_todo_en_la_carpeta_de_datos(self):
        resultado = self.preparar(entrada="s\n")
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertEqual(self.datos.stat().st_mode & 0o777, 0o700)
        self.assertTrue((self.datos / "venv" / "bin" / "yt-dlp").is_file())
        config = (self.datos / "config" / "yt-dlp" / "config").read_text(encoding="utf-8")
        self.assertIn("--js-runtimes node", config.splitlines())
        self.assertEqual((self.datos / "claudetube" / ".git" / "HEAD").read_text(encoding="utf-8"), COMMIT)
        clonado = next(ll["argv"] for ll in self.llamadas("git") if "clone" in ll["argv"])
        self.assertIn("https://github.com/moazessam376-dev/claudetube", clonado)
        instalado = next(ll["argv"] for ll in self.llamadas("uv") if ll["argv"][:2] == ["pip", "install"])
        self.assertEqual(instalado[-1], "yt-dlp[default]==2026.12.12")
        self.assertFalse((self.datos / "whisper").exists())
        self.assertEqual(self.hooks(), ".githooks")

    def test_la_lista_privada_nace_vacia_y_con_instrucciones(self):
        resultado = self.listo()
        lineas = (self.datos / "privadas.txt").read_text(encoding="utf-8").splitlines()
        self.assertTrue(lineas and all(linea.startswith("#") for linea in lineas))
        self.assertIn("no se publica", resultado.stdout)

    def test_la_segunda_vez_no_descarga_ni_cambia_nada(self):
        self.listo()
        antes, descargas = self.foto(self.datos), self.descargas()
        resultado = self.preparar()
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertEqual(self.foto(self.datos), antes)
        self.assertEqual(self.descargas(), descargas)

    def test_audio_instala_whisper_aparte(self):
        self.listo()
        self.listo("--audio")
        self.assertTrue((self.datos / "whisper" / "bin" / "whisper").is_file())
        antes = self.descargas()
        self.listo("--audio")
        self.assertEqual(self.descargas(), antes)


class YaHabiaAlgo(Preparar):
    def test_la_lista_privada_nunca_se_reescribe(self):
        self.datos.mkdir(mode=0o700)
        (self.datos / "privadas.txt").write_text("mi palabra\n", encoding="utf-8")
        resultado = self.listo()
        self.assertEqual((self.datos / "privadas.txt").read_text(encoding="utf-8"), "mi palabra\n")
        self.assertNotIn("no se publica", resultado.stdout)

    def test_respeta_un_entorno_y_una_configuracion_que_ya_existen(self):
        (self.datos / "venv" / "bin").mkdir(parents=True)
        (self.datos / "venv" / "bin" / "python").write_text("mío", encoding="utf-8")
        (self.datos / "config" / "yt-dlp").mkdir(parents=True)
        (self.datos / "config" / "yt-dlp" / "config").write_text("--no-mtime", encoding="utf-8")
        self.listo()
        self.assertEqual((self.datos / "venv" / "bin" / "python").read_text(encoding="utf-8"), "mío")
        self.assertNotIn("venv", [ll["argv"][0] for ll in self.llamadas("uv")])
        config = (self.datos / "config" / "yt-dlp" / "config").read_text(encoding="utf-8")
        self.assertEqual(config.splitlines(), ["--no-mtime", "--js-runtimes node"])

    def test_lleva_un_claudetube_limpio_al_commit_fijado(self):
        self.listo()
        (self.datos / "claudetube" / ".git" / "HEAD").write_text("otro", encoding="utf-8")
        self.listo()
        self.assertEqual((self.datos / "claudetube" / ".git" / "HEAD").read_text(encoding="utf-8"), COMMIT)
        self.assertEqual(sum("clone" in ll["argv"] for ll in self.llamadas("git")), 1)

    def test_no_toca_un_claudetube_con_cambios(self):
        self.listo()
        (self.datos / "claudetube" / ".git" / "HEAD").write_text("otro", encoding="utf-8")
        (self.datos / "claudetube" / "cambio-local").write_text("mío", encoding="utf-8")
        antes = self.foto(self.datos)
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("claudetube", resultado.stderr)
        self.assertEqual(self.foto(self.datos), antes)

    def test_no_toca_una_carpeta_claudetube_que_no_es_un_clon(self):
        (self.datos / "claudetube").mkdir(parents=True)
        (self.datos / "claudetube" / "apuntes").write_text("mío", encoding="utf-8")
        antes = self.foto(self.datos)
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 1)
        self.assertEqual(self.foto(self.datos), antes)

    def test_no_pisa_otro_hooks_path(self):
        self.correr([self.real, "config", "core.hooksPath", "mis-hooks"])
        resultado = self.listo()
        self.assertEqual(self.hooks(), "mis-hooks")
        self.assertIn("mis-hooks", resultado.stderr)


class ExtraDeYtDlp(Preparar):
    """La versión fijada puede estar instalada sin el componente que usa node."""

    def setUp(self):
        super().setUp()
        self.listo()
        self.venv = self.datos / "venv"
        (self.venv / "bin" / "con-extra").unlink()
        (self.venv / "mio").write_text("sigue aquí", encoding="utf-8")

    def test_lo_anuncia_y_lo_instala_sin_rehacer_el_entorno(self):
        anuncio = self.preparar()
        self.assertEqual(anuncio.returncode, 1, anuncio.stderr)
        self.assertIn("yt-dlp[default]", anuncio.stdout)
        self.assertFalse((self.venv / "bin" / "con-extra").exists())
        antes = len(self.llamadas("uv"))
        self.listo()
        nuevas = [ll["argv"] for ll in self.llamadas("uv")][antes:]
        self.assertEqual([argv[:2] for argv in nuevas], [["pip", "install"]])
        self.assertEqual(nuevas[0][-1], "yt-dlp[default]==2026.12.12")
        self.assertEqual((self.venv / "mio").read_text(encoding="utf-8"), "sigue aquí")
        self.assertIn("Todo listo", self.preparar().stdout)

    def test_si_falla_no_borra_el_entorno(self):
        self.guionizar(uv_falla=True)
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 1)
        self.assertEqual((self.venv / "mio").read_text(encoding="utf-8"), "sigue aquí")


class Fallos(Preparar):
    def test_un_clon_interrumpido_no_deja_restos(self):
        self.guionizar(clone_falla=True)
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("claudetube", resultado.stderr)
        self.assertEqual([r.name for r in self.datos.glob("*claudetube*")], [])

    def test_una_instalacion_fallida_no_deja_un_entorno_a_medias(self):
        self.guionizar(uv_falla=True)
        resultado = self.preparar("--si")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("yt-dlp", resultado.stderr)
        self.assertFalse((self.datos / "venv").exists())


if __name__ == "__main__":
    unittest.main()
