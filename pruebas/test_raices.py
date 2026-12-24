"""Las dos raíces: cuál usa cada orden, qué reglas rigen en la privada y que sin ella no se hace nada."""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from base import CUERPO, PRIVADA, RAIZ, TRANSCRIPCION, VIDEO, Cerebro, hoy, nota, nota_privada

sys.path.insert(0, str(RAIZ / "scripts"))
import raices  # noqa: E402

HOME_REAL = "/ho" + "me/" + "juanperez"
CLAVE = "AKIA" + "ABCDEFGHIJKLMNOP"
AJENO = "persona@" + "example.org"


class SinRaizPrivada(Cerebro):
    """Que falte no significa que no haya nada privado: toda orden sobre notas se niega y manda preparar."""

    def setUp(self):
        super().setUp()
        self.borrador()
        # Ni `claude` ni nada que no sea git: ninguna orden puede llegar a consultar.
        programas = self.repo.parent / "solo-git"
        programas.mkdir()
        (programas / "git").symlink_to(shutil.which("git"))
        self.entorno["PATH"] = str(programas)
        (self.repo.parent / "cambios.tsv").write_text("reintentos\tia\ttecnica\ttema\n", encoding="utf-8")

    def ordenes(self):
        cambios = str(self.repo.parent / "cambios.tsv")
        entrada = f"refs/heads/main {self.git('rev-parse', 'HEAD').strip()} refs/heads/main {'0' * 40}\n"
        yield "validar", ["cerebro.py", "validar"], None
        yield "validar un borrador", ["cerebro.py", "validar", "reintentos"], None
        yield "mostrar", ["cerebro.py", "mostrar", "reintentos"], None
        yield "aprobar", ["cerebro.py", "aprobar", "reintentos", "--huella", "0" * 64], None
        yield "quitar", ["cerebro.py", "quitar", "reintentos"], None
        yield "clasificar", ["cerebro.py", "clasificar", cambios], None
        yield "indice", ["cerebro.py", "indice"], None
        yield "pre-push", ["cerebro.py", "pre-push", "origin", "url"], entrada
        yield "verificar", ["verificar.py", "reintentos"], None
        yield "destilar", ["destilar.py", VIDEO, "--para", "algo"], None
        yield "rescatar", ["destilar.py", VIDEO, "--rescatar", "1"], None

    def todo_se_niega(self):
        antes = self.estado()
        for nombre, (programa, *args), entrada in self.ordenes():
            with self.subTest(orden=nombre):
                resultado = self.correr([sys.executable, str(self.repo / "scripts" / programa), *args], entrada=entrada)
                self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
                self.assertIn("preparar.sh", resultado.stderr)
                self.assertNotIn("Traceback", resultado.stderr)
                self.assertEqual(self.estado(), antes)

    def test_falta(self):
        shutil.rmtree(self.privada)
        self.todo_se_niega()

    def test_es_un_archivo(self):
        shutil.rmtree(self.privada)
        self.privada.write_text("no soy una carpeta\n", encoding="utf-8")
        self.todo_se_niega()

    def test_no_es_un_repositorio(self):
        shutil.rmtree(self.privada / ".git")
        self.todo_se_niega()

    def test_su_git_es_el_de_otro(self):
        """Un `.git` que apunta fuera no es «su propio git»: un push de ahí llevaría las notas con él."""
        otro = self.repo.parent / "otro.git"
        shutil.move(self.privada / ".git", otro)
        (self.privada / ".git").write_text(f"gitdir: {otro}\n", encoding="utf-8")
        self.todo_se_niega()

    def test_esta_dentro_de_otro_repositorio_y_no_tiene_el_suyo(self):
        shutil.rmtree(self.privada / ".git")
        self.git("init", "-q", str(self.datos))
        self.todo_se_niega()

    def test_tiene_un_remoto(self):
        self.git_privado("remote", "add", "copia", str(self.repo.parent / "copia.git"))
        self.todo_se_niega()

    def test_esta_dentro_del_repo_publico(self):
        dentro = self.repo / "datos"
        shutil.copytree(self.datos, dentro, symlinks=True)
        self.entorno["APRENDER_DIR"] = str(dentro)
        self.todo_se_niega()

    def test_un_enlace_la_lleva_dentro_del_repo_publico(self):
        shutil.move(self.privada, self.repo / "guardada")
        self.privada.symlink_to(self.repo / "guardada")
        self.todo_se_niega()

    def test_contiene_el_repo_publico(self):
        """La carpeta que contiene el repo no puede ser la raíz privada: su git se llevaría las dos cosas."""
        shutil.rmtree(self.privada)
        self.privada.symlink_to(self.repo.parent)
        self.git("init", "-q", str(self.repo.parent))
        self.todo_se_niega()

    @unittest.skipIf(os.geteuid() == 0, "como administrador todo se puede leer")
    def test_no_se_puede_leer(self):
        cerrada = self.privada / "conocimientos"
        cerrada.chmod(0)
        self.addCleanup(cerrada.chmod, 0o700)
        self.todo_se_niega()


class DosRaices(Cerebro):
    def publica(self, slug="reintentos", **cambios):
        self.borrador(slug, nota(**cambios))
        self.aprobar(slug)

    def falla(self, motivo, *args):
        antes = self.estado(), self.estado_privado()
        resultado = self.cerebro(*args)
        self.assertNotEqual(resultado.returncode, 0, resultado.stdout)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual((self.estado(), self.estado_privado()), antes)
        return resultado.stderr

    def va(self, *args):
        resultado = self.cerebro(*args)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout


class Publicar(DosRaices):
    def test_un_borrador_privado_se_publica_en_su_git_y_el_publico_no_se_toca(self):
        self.borrador_privado()
        antes = self.estado()
        self.va("validar", "plan-secreto")
        salida = self.va("mostrar", "plan-secreto")
        self.assertIn("Crea la nota nueva privado/conocimientos/plan-secreto.md", salida)
        self.assertIn("=== privado/fuentes/vid-Ejemplo.md ===", salida)
        self.assertIn("Publicada: privado/conocimientos/plan-secreto.md", self.aprobar("plan-secreto").stdout)
        self.assertEqual(self.estado(), antes)
        self.assertIn("nota: Reintentar con espera creciente", self.git_privado("log", "-1", "--format=%B"))
        tocados = self.git_privado("show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(sorted(tocados), ["INDICE.md", "conocimientos/plan-secreto.md", "fuentes/vid-Ejemplo.md"])
        self.assertIn("[[plan-secreto]]", (self.privada / "INDICE.md").read_text(encoding="utf-8"))
        self.assertIn(f"aprobado: {hoy()}", (self.privada / "conocimientos/plan-secreto.md").read_text(encoding="utf-8"))
        self.assertFalse((self.privada / "borradores" / "plan-secreto.md").exists())

    def test_la_huella_de_un_borrador_privado_no_publica_el_mismo_movido_a_la_publica(self):
        self.borrador_privado()
        huella = self.huella("plan-secreto")
        for nombre in ("plan-secreto.md", f"fuentes/{VIDEO}.md"):
            origen = self.privada / "borradores" / nombre
            self.escribir(f"borradores/{nombre}", origen.read_text(encoding="utf-8"))
            origen.unlink()
        self.falla("la huella no coincide", "aprobar", "plan-secreto", "--huella", huella)

    def test_quitar_una_privada_va_a_su_git(self):
        self.aprobar_privado()
        antes = self.estado()
        self.assertIn("Retirada: privado/conocimientos/plan-secreto.md", self.va("quitar", "plan-secreto"))
        self.assertEqual(self.estado(), antes)
        self.assertFalse((self.privada / "conocimientos/plan-secreto.md").exists())
        self.assertFalse((self.privada / "fuentes" / f"{VIDEO}.md").exists())
        self.assertIn("nota: quitar", self.git_privado("log", "-1", "--format=%s"))

    def test_si_algo_falla_en_el_commit_privado_no_queda_nada_a_medias(self):
        gancho = self.privada / ".git" / "hooks" / "pre-commit"
        gancho.parent.mkdir(exist_ok=True)
        gancho.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        gancho.chmod(0o755)
        self.borrador_privado()
        huella = self.huella("plan-secreto")
        self.falla("git commit falló", "aprobar", "plan-secreto", "--huella", huella)

    def test_las_fichas_se_repiten_cada_raiz_tiene_la_suya(self):
        self.publica()
        self.aprobar_privado()
        for raiz, slug in ((self.repo, "reintentos"), (self.privada, "plan-secreto")):
            lista = (raiz / "fuentes" / f"{VIDEO}.md").read_text(encoding="utf-8").split("## Notas")[1]
            self.assertEqual(lista.split(), ["-", f"[[{slug}]]"])
        self.va("validar")

    def test_clasificar_una_privada_va_a_su_git(self):
        self.aprobar_privado()
        cambios = self.repo.parent / "cambios.tsv"
        cambios.write_text("plan-secreto\tia\tpractica\treintentos\n", encoding="utf-8")
        antes = self.estado()
        self.assertIn("Clasificada: privado/conocimientos/plan-secreto.md", self.va("clasificar", str(cambios)))
        self.assertEqual(self.estado(), antes)
        self.assertIn("## ia", (self.privada / "INDICE.md").read_text(encoding="utf-8"))
        self.assertIn("nota: clasificar 1 nota", self.git_privado("log", "-1", "--format=%s"))

    def test_una_lista_con_notas_de_las_dos_raices_se_rechaza_entera(self):
        self.publica()
        self.aprobar_privado()
        cambios = self.repo.parent / "cambios.tsv"
        cambios.write_text(
            "reintentos\tia\tpractica\treintentos\nplan-secreto\tia\tpractica\treintentos\n", encoding="utf-8"
        )
        self.falla("mezcla notas públicas y privadas", "clasificar", str(cambios))
        cambios.write_text("no-existe\tia\tpractica\treintentos\n", encoding="utf-8")
        self.falla("no hay ninguna nota publicada", "clasificar", str(cambios))

    def test_indice_y_validar_sin_nombre_miran_las_dos(self):
        self.aprobar_privado()
        indice = self.privada / "INDICE.md"
        bueno = indice.read_text(encoding="utf-8")
        indice.write_text("viejo\n", encoding="utf-8")
        self.falla("privado/INDICE.md: no está al día", "validar")
        self.va("indice")
        self.assertEqual(indice.read_text(encoding="utf-8"), bueno)
        guardada = self.privada / "conocimientos/plan-secreto.md"
        guardada.write_text("sin cabecera\n", encoding="utf-8")
        self.falla("privado/conocimientos/plan-secreto.md: no tiene cabecera", "validar")

    def test_un_nombre_en_las_dos_raices_es_un_fallo(self):
        self.aprobar_privado()
        self.borrador("plan-secreto", nota(para_que="Otra cosa."))
        cambios = self.repo.parent / "cambios.tsv"
        cambios.write_text("plan-secreto\tia\tpractica\treintentos\n", encoding="utf-8")
        for args in (
            ("validar", "plan-secreto"),
            ("mostrar", "plan-secreto"),
            ("aprobar", "plan-secreto", "--huella", "0" * 64),
            ("quitar", "plan-secreto"),
            ("clasificar", str(cambios)),
            ("validar",),
            ("indice",),
        ):
            with self.subTest(args[0], args=args):
                self.falla("está en las dos raíces", *args)

    def test_un_borrador_que_no_esta_en_ninguna(self):
        self.falla("borradores/no-hay.md: no existe el borrador", "validar", "no-hay")
        self.falla("conocimientos/no-hay.md: no existe la nota", "quitar", "no-hay")


class ReglasPrivadas(DosRaices):
    """En la privada rigen el formato, las claves y lo que no se ve; la lista, los correos y `/home`, no."""

    def test_la_lista_los_correos_y_las_rutas_pueden_estar_y_no_hace_falta_privadas_txt(self):
        cuerpo = f"{CUERPO}\n{PRIVADA} escribe a {AJENO} desde {HOME_REAL}/notas.\n"
        self.borrador_privado(texto=nota(cuerpo, title=f"Plan de {PRIVADA}"))
        (self.datos / "privadas.txt").unlink()
        self.va("validar", "plan-secreto")
        self.aprobar("plan-secreto")
        self.assertIn(PRIVADA, (self.privada / "INDICE.md").read_text(encoding="utf-8") + self.git_privado("log", "-1"))
        self.borrador()
        self.falla("no se publica nada", "validar", "reintentos")

    def test_claves_y_caracteres_ocultos_se_rechazan_igual(self):
        for cuerpo, motivo in ((f"{CUERPO}{CLAVE}\n", "contiene una clave"), (f"{CUERPO}a\u200bb\n", "carácter oculto")):
            with self.subTest(motivo):
                self.borrador_privado(texto=nota(cuerpo))
                error = self.falla(motivo, "validar", "plan-secreto")
                self.assertNotIn(CLAVE, error)

    def test_lo_de_formato_rige_como_siempre(self):
        hablado = TRANSCRIPCION.split("[02:15] ")[1].split("\n")[0]
        casos = {
            "campo «tipo»": nota(tipo="receta"),
            "enlace roto [[no-hay]]": nota(f"{CUERPO}Ver [[no-hay]].\n"),
            "copia 12 o más palabras": nota(f"{CUERPO}{hablado}\n"),
            "el tope es 80": nota(CUERPO + "línea\n" * 80),
            "su primer párrafo": nota("Sin decir quién.\n", atribuir=False),
        }
        for motivo, texto in casos.items():
            with self.subTest(motivo):
                self.borrador_privado(texto=texto)
                self.falla(motivo, "validar", "plan-secreto")

    def test_el_nombre_lleva_dos_palabras_o_mas(self):
        self.borrador_privado("secreto")
        self.falla("dos palabras o más", "validar", "secreto")
        self.falla("dos palabras o más", "aprobar", "secreto", "--huella", "0" * 64)

    def test_el_nombre_no_puede_estar_ya_en_el_ultimo_commit_publico(self):
        self.escribir("apuntes.md", "Sobre Plan-Secreto, aún sin escribir.\n")
        self.escribir("carpeta/otro-nombre.md", "nada\n")
        self.escribir("pegado.md", "mi-plan-largo_y-mas\n")
        self.confirmar("apuntes")
        for slug, vale in (("plan-secreto", False), ("otro-nombre", False), ("plan-largo", True)):
            with self.subTest(slug):
                self.borrador_privado(slug)
                if vale:
                    self.va("validar", slug)
                else:
                    self.falla("ya aparece en el repo público", "validar", slug)
                (self.privada / "borradores" / f"{slug}.md").unlink()

    def test_lo_que_aun_no_tiene_commit_no_cuenta(self):
        self.escribir("apuntes.md", "plan-secreto\n")
        self.borrador_privado()
        self.va("validar", "plan-secreto")


class Destino(unittest.TestCase):
    def test_sin_archivo_un_id_de_video_es_publico_y_cualquier_otro_privado(self):
        with tempfile.TemporaryDirectory() as datos, mock.patch.dict(os.environ, {"APRENDER_DIR": datos}):
            for fuente, esperado in ((VIDEO, "publico"), ("manual-interno-2026", "privado"), ("corto", "privado")):
                with self.subTest(fuente):
                    self.assertEqual(raices.destino_de(fuente), esperado)

    def test_con_archivo_manda_lo_que_dice_y_lo_que_no_se_entiende_es_privado(self):
        casos = (("publico\n", "publico"), ("  publico  ", "publico"), ("privado", "privado"))
        casos += tuple((texto, "privado") for texto in ("", "Publico", "público", "publico y privado", "otra cosa"))
        with tempfile.TemporaryDirectory() as datos, mock.patch.dict(os.environ, {"APRENDER_DIR": datos}):
            carpeta = Path(datos) / "destinos"
            carpeta.mkdir()
            for texto, esperado in casos:
                with self.subTest(texto=texto):
                    (carpeta / VIDEO).write_text(texto, encoding="utf-8")
                    self.assertEqual(raices.destino_de(VIDEO), esperado)
            (carpeta / VIDEO).unlink()
            (carpeta / VIDEO).symlink_to("no-existe")
            self.assertEqual(raices.destino_de(VIDEO), "privado")
            (carpeta / VIDEO).unlink()
            (carpeta / VIDEO).mkdir()
            self.assertEqual(raices.destino_de(VIDEO), "privado")

    def test_una_carpeta_de_destinos_que_no_se_puede_leer_es_privada(self):
        with tempfile.TemporaryDirectory() as datos, mock.patch.dict(os.environ, {"APRENDER_DIR": datos}):
            carpeta = Path(datos) / "destinos"
            carpeta.symlink_to("no-existe")
            self.assertEqual(raices.destino_de(VIDEO), "privado")
            carpeta.unlink()
            carpeta.write_text("", encoding="utf-8")
            self.assertEqual(raices.destino_de(VIDEO), "privado")

    def test_borrar_lo_extraido_no_lo_hace_publico(self):
        with tempfile.TemporaryDirectory() as datos, mock.patch.dict(os.environ, {"APRENDER_DIR": datos}):
            (Path(datos) / "destinos").mkdir()
            (Path(datos) / "destinos" / VIDEO).write_text("privado\n", encoding="utf-8")
            # Sin `trabajo/<id>`, como queda tras borrarlo.
            self.assertEqual(raices.destino_de(VIDEO), "privado")


class Contagio(DosRaices):
    """Lo privado no pasa a lo público; al revés sí se puede enlazar."""

    def test_una_publica_que_enlaza_una_privada_no_valida(self):
        self.aprobar_privado()
        for cuerpo, cambios in ((f"{CUERPO}Ver [[plan-secreto]].\n", {}), (CUERPO, {"requiere": ["[[plan-secreto]]"]})):
            with self.subTest(cambios=cambios):
                self.borrador(texto=nota(cuerpo, **cambios))
                self.falla("enlace roto [[", "validar", "reintentos")

    def test_una_privada_puede_enlazar_notas_publicas(self):
        self.publica()
        self.borrador_privado(texto=nota_privada("Ver [[reintentos]].\n", requiere=["[[reintentos]]"]))
        self.aprobar("plan-secreto")
        self.va("validar")

    def test_una_publica_no_puede_usar_una_ficha_que_solo_esta_en_la_privada(self):
        self.aprobar_privado()
        self.borrador(con_ficha=False)
        self.falla("falta la ficha del video", "validar", "reintentos")
        self.borrador("otra-publica", nota(f"{CUERPO}Ver [[{VIDEO}]].\n", fuentes=["[[vid-SinFich|00:10]]"]))
        self.falla(f"enlace roto [[{VIDEO}]]", "validar", "otra-publica")

    def test_quitar_una_publica_que_una_privada_enlaza_se_niega(self):
        self.publica()
        self.borrador_privado(texto=nota_privada("Ver [[reintentos]].\n"))
        self.aprobar("plan-secreto")
        error = self.falla("la enlaza una nota privada", "quitar", "reintentos")
        self.assertNotIn("plan-secreto", error)
        self.va("quitar", "plan-secreto")
        self.va("quitar", "reintentos")

    def test_una_publica_no_puede_citar_una_fuente_privada(self):
        self.destino(VIDEO)
        self.borrador()
        self.falla("cita una fuente privada", "validar", "reintentos")
        self.falla("cita una fuente privada", "mostrar", "reintentos")
        self.falla("cita una fuente privada", "aprobar", "reintentos", "--huella", "0" * 64)
        self.borrador_privado()
        (self.repo / "borradores" / "reintentos.md").unlink()
        self.aprobar("plan-secreto")
        self.va("validar")

    def test_una_fuente_que_pasa_a_ser_privada_se_ve_en_lo_ya_publicado(self):
        self.publica()
        self.destino(VIDEO)
        error = self.falla("cita una fuente privada", "validar")
        self.assertIn("conocimientos/reintentos.md: cita una fuente privada", error)
        # El id de esa fuente ya es privado: ni el aviso ni la ruta de su ficha lo repiten.
        self.assertIn("«oculto»: cita una fuente privada", error)
        self.assertNotIn(VIDEO, error)
        cambios = self.repo.parent / "cambios.tsv"
        cambios.write_text("reintentos\tia\tpractica\treintentos\n", encoding="utf-8")
        self.falla("cita una fuente privada", "clasificar", str(cambios))


if __name__ == "__main__":
    unittest.main()
