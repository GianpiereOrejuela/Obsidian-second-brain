"""`preparar.sh` en una máquina de mentira: ni red ni instalaciones de verdad."""

import os
import shutil
import unittest

from falsos import INDICE_VACIO, RAIZ, Maquina

COMMIT = "1c4c890b337b22e1133f7219d280e9fdd4a3f6f8"
SKILLS = ("aprender", "conocimientos")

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

    def worktree(self):
        quien = ["-c", "user.name=Persona de Prueba", "-c", "user.email=persona@example.com"]
        otro = self.base / "otro"
        for orden in (["add", "-A"], [*quien, "commit", "-qm", "inicio"], ["worktree", "add", "-q", str(otro)]):
            resultado = self.correr([self.real, *orden])
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return otro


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


class NotasPrivadas(Preparar):
    """La raíz privada y su enlace en el repo."""

    def setUp(self):
        super().setUp()
        shutil.copy(RAIZ / ".gitignore", self.repo)
        self.privada = self.datos / "privado"
        self.enlace = self.repo / "privado"

    def en_privada(self, *args):
        resultado = self.correr([self.real, "-C", str(self.privada), *args])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout

    def deja_como_estaba(self, ruta, motivo):
        """Sale con 1, lo dice, no lo da por listo y lo que había en `ruta` sigue igual, también en la segunda vuelta."""
        antes = os.readlink(ruta) if ruta.is_symlink() else self.foto(ruta) if ruta.is_dir() else ruta.read_bytes()
        for vuelta in (1, 2):
            resultado = self.preparar("--si")
            self.assertEqual(resultado.returncode, 1, f"vuelta {vuelta}: {resultado.stdout}{resultado.stderr}")
            self.assertIn(motivo, resultado.stderr)
            self.assertNotIn("Listo", resultado.stdout)
            self.assertNotIn("Todo listo", resultado.stdout)
        despues = os.readlink(ruta) if ruta.is_symlink() else self.foto(ruta) if ruta.is_dir() else ruta.read_bytes()
        self.assertEqual(despues, antes)

    def test_lo_anuncia_y_sin_un_si_no_la_crea(self):
        resultado = self.preparar(entrada="n\n")
        for texto in ("notas privadas", str(self.enlace)):
            self.assertIn(texto, resultado.stdout)
        self.assertFalse(self.datos.exists())
        self.assertFalse(self.enlace.is_symlink())

    def test_la_crea_con_su_git_sin_remoto_y_un_primer_commit(self):
        self.listo()
        self.assertEqual(self.privada.stat().st_mode & 0o777, 0o700)
        for carpeta in ("conocimientos", "fuentes", "borradores"):
            self.assertTrue((self.privada / carpeta).is_dir(), carpeta)
        self.assertEqual(self.en_privada("remote"), "")
        self.assertEqual(len(self.en_privada("log", "--format=%H").split()), 1)
        self.assertEqual((self.privada / ".gitignore").read_text(encoding="utf-8"), "borradores/\n")
        self.assertEqual((self.privada / "INDICE.md").read_text(encoding="utf-8"), INDICE_VACIO)
        self.assertEqual([r.name for r in self.datos.glob(".privado*")], [])
        # `cerebro.py` la da por buena y no cambiaría nada de ella.
        (self.datos / "privadas.txt").write_text("zorro violeta\n", encoding="utf-8")
        resultado = self.script("cerebro.py", "indice")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.en_privada("status", "--porcelain"), "")

    def test_el_enlace_apunta_a_ella_y_git_lo_ignora(self):
        self.listo()
        self.assertTrue(self.enlace.is_symlink())
        self.assertEqual(self.enlace.resolve(), self.privada.resolve())
        estado = self.correr([self.real, "status", "--porcelain", "--untracked-files=all"]).stdout.splitlines()
        self.assertEqual([linea for linea in estado if linea.endswith("privado")], [])
        self.assertIn("/privado", (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines())

    def test_no_deja_subir_nada_ni_con_hooks_globales(self):
        general = self.base / "gitconfig"
        general.write_text(f"[core]\n\thooksPath = {self.base / 'sin-hooks'}\n", encoding="utf-8")
        self.entorno["GIT_CONFIG_GLOBAL"] = str(general)
        self.listo()
        destino = self.base / "destino.git"
        self.correr([self.real, "init", "-q", "--bare", str(destino)])
        resultado = self.correr([self.real, "-C", str(self.privada), "push", str(destino), "HEAD:main"])
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn("son privadas", resultado.stderr)
        self.assertEqual(self.correr([self.real, "-C", str(destino), "for-each-ref"]).stdout, "")

    def test_repetirlo_no_cambia_nada(self):
        self.listo()
        antes, destino = self.foto(self.privada), os.readlink(self.enlace)
        resultado = self.preparar()
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("Todo listo", resultado.stdout)
        self.assertEqual(self.foto(self.privada), antes)
        self.assertEqual(os.readlink(self.enlace), destino)

    def test_no_toca_lo_que_no_es_una_raiz_privada(self):
        ajeno = self.base / "ajeno"
        ajeno.mkdir()

        def con_remoto():
            self.correr([self.real, "init", "-q", str(self.privada)])
            self.correr([self.real, "-C", str(self.privada), "remote", "add", "origin", str(ajeno)])

        casos = {
            "carpeta sin git": lambda: (self.privada.mkdir(), (self.privada / "nota.md").write_text("mía", encoding="utf-8")),
            "archivo": lambda: self.privada.write_text("mío", encoding="utf-8"),
            "con remoto": con_remoto,
            "enlace a otra carpeta": lambda: self.privada.symlink_to(ajeno),
            "enlace roto": lambda: self.privada.symlink_to(self.base / "no existe"),
        }
        for caso, ocupar in casos.items():
            with self.subTest(caso):
                shutil.rmtree(self.datos, ignore_errors=True)
                self.datos.mkdir(mode=0o700)
                ocupar()
                self.deja_como_estaba(self.privada, str(self.privada))
                self.assertFalse(self.enlace.is_symlink())

    def test_no_pisa_lo_que_ya_se_llama_privado_en_el_repo(self):
        casos = {
            "carpeta": lambda: self.enlace.mkdir(),
            "archivo": lambda: self.enlace.write_text("mío", encoding="utf-8"),
            "enlace a otro sitio": lambda: self.enlace.symlink_to(self.base),
        }
        for caso, ocupar in casos.items():
            with self.subTest(caso):
                ocupar()
                self.deja_como_estaba(self.enlace, str(self.enlace))
                self.assertTrue((self.privada / ".git").is_dir())
                if self.enlace.is_dir() and not self.enlace.is_symlink():
                    self.enlace.rmdir()
                else:
                    self.enlace.unlink()

    def test_pone_el_control_si_falta_y_no_cambia_uno_ajeno(self):
        self.listo()
        control = self.privada / ".git" / "hooks" / "pre-push"
        nuestro = control.read_text(encoding="utf-8")
        control.unlink()
        self.assertIn("se niega a subirlas", self.listo().stdout)
        self.assertEqual(control.read_text(encoding="utf-8"), nuestro)
        control.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.deja_como_estaba(control, "otro control")

    def test_desde_un_worktree_no_crea_el_enlace(self):
        otro = self.worktree()
        resultado = self.correr(["bash", str(otro / "scripts" / "preparar.sh"), "--si"], cwd=otro)
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("worktree", resultado.stderr)
        self.assertTrue((self.privada / ".git").is_dir())
        for copia in (otro, self.repo):
            self.assertFalse((copia / "privado").is_symlink(), copia)

    def test_no_la_crea_dentro_del_repo(self):
        for datos in (self.repo / "datos", self.repo):
            with self.subTest(datos=datos.name):
                self.entorno["APRENDER_DIR"] = str(datos)
                resultado = self.preparar("--si")
                self.assertEqual(resultado.returncode, 1, resultado.stdout + resultado.stderr)
                self.assertIn("dentro del repo", resultado.stderr)
                self.assertFalse((datos / "privado").exists())

    def test_un_git_dir_heredado_no_lo_lleva_al_repo_publico(self):
        self.entorno["GIT_DIR"] = str(self.repo / ".git")
        self.listo()
        del self.entorno["GIT_DIR"]
        self.assertEqual(len(self.en_privada("log", "--format=%H").split()), 1)
        self.assertNotEqual(self.correr([self.real, "rev-parse", "--verify", "HEAD"]).returncode, 0)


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


class Global(Preparar):
    """`--global`: las skills del repo, enlazadas en la carpeta de Claude Code de la persona."""

    def setUp(self):
        super().setUp()
        shutil.copytree(RAIZ / ".claude" / "skills", self.repo / ".claude" / "skills")
        self.config = self.casa / ".claude"
        self.skills = self.config / "skills"

    def assertEnlazada(self, nombre, carpeta=None):
        enlace = (carpeta or self.skills) / nombre
        self.assertTrue(enlace.is_symlink(), enlace)
        self.assertEqual(enlace.resolve(), self.repo / ".claude" / "skills" / nombre)

    def test_sin_global_no_toca_la_carpeta_de_claude(self):
        self.listo()
        self.assertFalse(self.config.exists())

    def test_lo_anuncia_pregunta_y_sin_un_si_no_enlaza(self):
        self.listo()
        resultado = self.preparar("--global", entrada="n\n")
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        for nombre in SKILLS:
            self.assertIn(str(self.skills / nombre), resultado.stdout)
        self.assertFalse(self.config.exists())

    def test_con_un_si_enlaza_y_repetirlo_no_cambia_nada(self):
        self.listo("--global")
        for nombre in SKILLS:
            self.assertEnlazada(nombre)
        antes = self.foto(self.config)
        resultado = self.preparar("--global")
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("Todo listo", resultado.stdout)
        self.assertEqual(self.foto(self.config), antes)
        # Repetir con `ln` sobre un enlace a una carpeta crearía otro enlace dentro de la skill.
        self.assertFalse((self.repo / ".claude" / "skills" / "aprender" / "aprender").is_symlink())

    def test_respeta_claude_config_dir(self):
        otra = self.base / "otra config"
        self.entorno["CLAUDE_CONFIG_DIR"] = str(otra)
        self.listo("--global")
        for nombre in SKILLS:
            self.assertEnlazada(nombre, otra / "skills")
        self.assertFalse(self.config.exists())

    def test_no_pisa_lo_que_ya_tiene_ese_nombre(self):
        ajena = self.base / "ajena"
        ajena.mkdir()
        ocupantes = {
            "carpeta": lambda ruta: (ruta.mkdir(), (ruta / "SKILL.md").write_text("mía", encoding="utf-8")),
            "archivo": lambda ruta: ruta.write_text("mío", encoding="utf-8"),
            "enlace a otra carpeta": lambda ruta: ruta.symlink_to(ajena),
            "enlace roto": lambda ruta: ruta.symlink_to(self.base / "no existe"),
        }
        for caso, ocupar in ocupantes.items():
            with self.subTest(caso):
                shutil.rmtree(self.config, ignore_errors=True)
                self.skills.mkdir(parents=True)
                ocupado = self.skills / "aprender"
                ocupar(ocupado)
                destino = os.readlink(ocupado) if ocupado.is_symlink() else None
                antes = None if destino else self.foto(ocupado) if ocupado.is_dir() else ocupado.read_bytes()
                # La primera vuelta enlaza las demás; la segunda ya no tiene nada que hacer y sigue avisando.
                for vuelta in (1, 2):
                    resultado = self.preparar("--global", "--si")
                    self.assertEqual(resultado.returncode, 1, f"vuelta {vuelta}: {resultado.stdout}{resultado.stderr}")
                    self.assertIn(str(ocupado), resultado.stderr)
                    self.assertNotIn("Todo listo", resultado.stdout)
                    self.assertEnlazada("conocimientos")
                if destino:
                    self.assertEqual(os.readlink(ocupado), destino)
                else:
                    self.assertEqual(self.foto(ocupado) if ocupado.is_dir() else ocupado.read_bytes(), antes)
                self.assertEqual(list(ajena.iterdir()), [])

    def test_funciona_en_una_copia_sin_git(self):
        shutil.rmtree(self.repo / ".git")
        self.listo("--global")
        self.assertEnlazada("conocimientos")

    def test_desde_un_worktree_secundario_se_niega_sin_tocar_nada(self):
        otro = self.worktree()
        resultado = self.correr(["bash", str(otro / "scripts" / "preparar.sh"), "--global", "--si"], cwd=otro)
        self.assertEqual(resultado.returncode, 1, resultado.stdout)
        self.assertIn("worktree", resultado.stderr)
        self.assertFalse(self.config.exists())
        self.assertFalse(self.datos.exists())
        self.assertEqual(self.descargas(), [])

    def test_el_repo_principal_con_worktrees_si_puede(self):
        self.worktree()
        self.listo("--global")
        self.assertEnlazada("aprender")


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
