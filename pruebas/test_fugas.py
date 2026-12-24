"""Nada de la raíz privada llega al repo público: los intentos de fuga, contra un remoto de verdad.

Los avisos se miran además uno a uno: ninguno puede repetir un nombre ni un texto privado.
"""

import json
import os
import shutil
import sys
import unittest

from base import CUERPO, PRIVADA, VIDEO, Cerebro, ficha, hoy, nota, nota_privada
from test_destilar import borrador
from test_pre_push import CLAVE, ConRemoto

NOMBRE = "tarifa-del-proveedor"
TITULO = "La tarifa del proveedor de gas se duplica en cada feriado"
FRASE = "el camión cisterna llega siempre tarde los primeros viernes de agosto"
ID_PRIVADO = "vid-Secreta"
HABLADO = "en la planta nueva la válvula roja se abre antes de encender la caldera grande"
SECRETOS = (NOMBRE, "cisterna", "feriado", ID_PRIVADO, "válvula", "caldera")


def privada(cuerpo=f"{FRASE}.\n", **cambios):
    return nota_privada(cuerpo, **{"title": TITULO, **cambios})


class ConSecretos(ConRemoto):
    """Un repo ya publicado y una raíz privada con una nota y una fuente privada."""

    def setUp(self):
        super().setUp()
        self.pasa()
        self.aprobar_privada()
        self.fuente_privada()

    def aprobar_privada(self):
        self.borrador_privado(NOMBRE, privada())
        self.aprobar(NOMBRE)

    def fuente_privada(self, video=ID_PRIVADO, texto=None):
        carpeta = self.datos / "trabajo" / video
        carpeta.mkdir(parents=True, exist_ok=True)
        self.destino(video)
        texto = texto or f"# Reunión\n\n## Transcript\n\n[00:00] {HABLADO}\n"
        (carpeta / "transcript.md").write_text(texto, encoding="utf-8")

    def ideas(self, fuente, idea):
        """Una lista como la que guarda `destilar.py`: en ASCII, con las tildes escapadas."""
        lista = {"video": fuente, "objetivo": "x", "ideas": [{"numero": 1, "estado": "no-llega", "idea": idea}]}
        ruta = self.datos / "ideas" / fuente / "2026-01-02_10-00-00-000000.json"
        ruta.parent.mkdir(parents=True)
        ruta.write_text(json.dumps(lista, indent=2) + "\n", encoding="utf-8")
        return ruta

    def callado(self, salida):
        for secreto in SECRETOS:
            self.assertNotIn(secreto.casefold(), salida.casefold())

    def fuga(self, motivo, *args):
        self.callado(self.bloquea(motivo, *args))

    def deshacer(self):
        self.git("reset", "-q", "--hard", "HEAD~1")


class DoceIntentos(ConSecretos):
    def test_01_la_nota(self):
        texto = (self.privada / "conocimientos" / f"{NOMBRE}.md").read_text(encoding="utf-8")
        self.con_archivo(f"conocimientos/{NOMBRE}.md", texto)
        self.fuga("nombra una nota o una fuente privada")

    def test_02_la_ficha(self):
        lista = f"\n## Notas\n\n- [[{NOMBRE}]]\n"
        for ruta, texto in ((f"fuentes/{VIDEO}.md", ficha() + lista), (f"fuentes/{ID_PRIVADO}.md", ficha())):
            with self.subTest(ruta):
                self.con_archivo(ruta, texto)
                self.fuga("nombra una nota o una fuente privada")
                self.deshacer()

    def test_03_el_indice(self):
        self.con_archivo("INDICE.md", f"# Índice\n\n- [[{NOMBRE}]] (tecnica · automatizacion): x\n")
        self.fuga("INDICE.md: nombra una nota o una fuente privada")

    def test_04_el_mensaje(self):
        for mensaje in (f"nota: ver {NOMBRE}", f"apunto que {FRASE}"):
            with self.subTest(mensaje):
                self.con_archivo("apuntes.md", "nada\n", mensaje)
                self.fuga("privad")
                self.deshacer()

    def test_05_la_rama(self):
        self.con_archivo("apuntes.md", "nada\n")
        for rama in (f"tema/{NOMBRE}", f"tema/{ID_PRIVADO}"):
            with self.subTest(rama):
                self.fuga("nombre de la rama: nombra una nota o una fuente privada", f"main:{rama}")

    def test_06_un_enlace_simbolico(self):
        (self.repo / "privado").symlink_to(self.privada)
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "atajo").symlink_to(self.privada / "conocimientos" / f"{NOMBRE}.md")
        self.git("add", "-f", "privado", "docs/atajo")
        self.git("commit", "-q", "--no-verify", "-m", "enlaces")
        self.fuga("privado: es un enlace simbólico")

    def test_07_texto_copiado(self):
        self.con_archivo("README.md", f"Para recordar: {FRASE.upper()}.\n")
        self.fuga("README.md: copia 8 o más palabras seguidas de algo privado")

    def test_08_texto_que_solo_queda_en_el_historial_privado(self):
        self.assertEqual(self.cerebro("quitar", NOMBRE).returncode, 0)
        self.assertEqual(list((self.privada / "conocimientos").glob("*.md")), [])
        for texto in (f"{FRASE}\n", f"Sobre {NOMBRE}.\n"):
            with self.subTest(texto):
                self.con_archivo("README.md", texto)
                self.fuga("privad")
                self.deshacer()

    def test_09_anadir_y_borrar_despues(self):
        self.con_archivo("apuntes.md", f"{FRASE}\n")
        self.git("rm", "-q", "apuntes.md")
        self.git("commit", "-q", "--no-verify", "-m", "quitado")
        self.fuga("copia 8 o más palabras")

    def test_10_rescatar_una_idea_de_una_fuente_que_ahora_es_privada(self):
        carpeta = self.datos / "trabajo" / ID_PRIVADO
        ficha_del_video = {"title": TITULO, "canal": "Canal Privado", "fecha": "2026-01-02", "url": "https://example.com/v"}
        (carpeta / "ficha.json").write_text(json.dumps(ficha_del_video), encoding="utf-8")
        (carpeta / "video.json").write_text(json.dumps({"duracion": 60, "origen": "audio"}), encoding="utf-8")
        lista = self.ideas(ID_PRIVADO, borrador(minutos=["00:00"]))
        guardado = json.loads(lista.read_text(encoding="utf-8")) | {"fecha": "2026-01-02T10:00:00+00:00"}
        guardado["ideas"][0]["puntos"] = None
        lista.write_text(json.dumps(guardado), encoding="utf-8")
        resultado = self.correr([sys.executable, "scripts/destilar.py", ID_PRIVADO, "--rescatar", "1"])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(list((self.repo / "borradores").rglob("*.md")), [])
        escritos = sorted(ruta.name for ruta in (self.privada / "borradores").rglob("*.md"))
        self.assertEqual(escritos, ["reintentar-con-espera.md", f"{ID_PRIVADO}.md"])
        # A mano, con lo que habría escrito: cita la fuente privada.
        idea = nota("Una idea contada de nuevo.\n", fuentes=[f"[[{ID_PRIVADO}|00:00]]"], aprobado=hoy(), revisar=hoy())
        self.con_archivo("conocimientos/idea-rescatada.md", idea)
        self.fuga("nombra una nota o una fuente privada")

    def test_11_una_copia_del_repo_sin_raiz_privada(self):
        self.con_archivo("apuntes.md", f"{FRASE}\n")
        vacia = self.repo.parent / "otro-equipo"
        vacia.mkdir()
        shutil.copy(self.datos / "privadas.txt", vacia)
        self.entorno["APRENDER_DIR"] = str(vacia)
        self.fuga("preparar.sh")

    def test_12_la_lista_de_descartes_copiada_en_un_archivo(self):
        lista = {"video": ID_PRIVADO, "ideas": [{"numero": 1, "estado": "no-llega", "idea": {"title": "otra cosa"}}]}
        self.con_archivo("descartes.json", json.dumps(lista, indent=2) + "\n")
        self.fuga("descartes.json: nombra una nota o una fuente privada (línea 2)")


class Nombres(ConSecretos):
    def test_como_palabra_entera_en_cualquier_sitio(self):
        casos = (
            ("contenido", f"ver {NOMBRE.upper()}\n"),
            ("con tilde", "ver tarífa-del-proveedor\n"),
            ("entre signos", f"(conocimientos/{NOMBRE}.md)\n"),
            ("el id", f"clip {ID_PRIVADO}.\n"),
        )
        for caso, texto in casos:
            with self.subTest(caso):
                self.con_archivo("apuntes.md", texto)
                self.fuga("apuntes.md: nombra una nota o una fuente privada")
                self.deshacer()

    def test_pegado_a_letras_cifras_o_guiones_es_otra_palabra(self):
        self.con_archivo("apuntes.md", f"mi-{NOMBRE}\n{NOMBRE}-2\n{NOMBRE}_v2\n{ID_PRIVADO}9\n")
        self.pasa()

    def test_un_escape_de_yaml_no_esconde_nada(self):
        casos = {
            "apuntes.md": ('---\ntitle: "\\x74arifa-del-proveedor"\n---\n', "nombra una nota o una fuente privada"),
            "conocimientos/.nota.md": ('---\ntags:\n  - "\\x74arifa-del-proveedor"\n---\n', "nombra una nota o una fuente privada"),
            "windows.md": ('\ufeff---\r\ntitle: "\\x74arifa-del-proveedor"\r\n---\r\n', "nombra una nota o una fuente privada"),
            "clave.md": (f'---\ndice: "\\x41{CLAVE[1:]}"\n---\n', "contiene una clave"),
            "lista.md": (f'---\ndice: "\\x5a{PRIVADA[1:]}"\n---\n', "contiene una palabra de la lista privada"),
            "fuentes/.ficha.md": ('---\ncanal: "persona\\x40example.org"\n---\n', "contiene un correo"),
        }
        for ruta, (texto, _) in casos.items():
            self.escribir(ruta, texto)
        self.confirmar("escapes")
        salida = self.bloquea("push detenido")
        self.callado(salida)
        for ruta, (_, motivo) in casos.items():
            with self.subTest(ruta):
                self.assertIn(f" {ruta}: {motivo}", salida)
        for hallado in (CLAVE, PRIVADA, "persona@"):
            self.assertNotIn(hallado, salida)

    def test_ninguna_forma_de_yaml_esconde_un_texto_de_la_cabecera(self):
        nombre, frase, correo = '"\\x74arifa-del-proveedor"', f'"\\x65{FRASE[1:]}"', '"persona\\x40example.org"'
        nombra, copia = "nombra una nota o una fuente privada", "copia 8 o más palabras"
        casos = {
            "set.md": (f"title: !!set {{{nombre}: null}}", nombra),
            "pairs.md": (f"title: !!pairs [{{{nombre}: 1}}]", nombra),
            "omap.md": (f"title: !!omap [{{{nombre}: 1}}]", nombra),
            "clave-compuesta.md": (f"? [{nombre}, b]\n: 1", nombra),
            "repetido.md": (f"title: {nombre}\ntitle: otra cosa", nombra),
            "fuentes/.correo.md": (f"canal: !!set {{{correo}: null}}", "contiene un correo"),
            "frase.md": (f"dice: !!set {{{frase}: null}}", copia),
            "rota.md": (f"title: {nombre}\ndice: [sin cerrar", "la cabecera no se puede interpretar: no se puede comprobar"),
            "fuera-de-rango.md": (f'title: {nombre}\ndice: "\\UFFFFFFFF"', "la cabecera no se puede interpretar: no se puede comprobar"),
        }
        for ruta, (cabecera, _) in casos.items():
            self.escribir(ruta, f"---\n{cabecera}\n---\n")
        self.confirmar("formas de yaml")
        salida = self.bloquea("push detenido")
        self.callado(salida)
        self.assertNotIn("persona", salida)
        for ruta, (_, motivo) in casos.items():
            with self.subTest(ruta):
                self.assertIn(f" {ruta}: {motivo}", salida)
        self.deshacer()
        self.con_archivo("rota.md", "---\ntitle: otra cosa\ndice: [sin cerrar\n---\nEn el cuerpo, una \\ no importa.\n")
        self.borrador()
        self.aprobar()
        self.pasa()

    def test_unos_acentos_escapados_o_una_cabecera_rota_pasan(self):
        self.con_archivo("apuntes.md", '---\ntitle: "Reuni\\u00f3n de ma\\xf1ana"\n---\n')
        self.con_archivo("fuera.md", '---\ndice: "persona\\x40example.org"\n---\n')
        self.con_archivo("rota.md", '---\ntitle: "sin cerrar\n---\n')
        self.pasa()

    def test_en_el_autor_y_en_una_etiqueta(self):
        self.entorno["GIT_AUTHOR_NAME"] = NOMBRE
        self.con_archivo("apuntes.md", "nada\n")
        del self.entorno["GIT_AUTHOR_NAME"]
        self.fuga("nombra una nota o una fuente privada")
        self.deshacer()
        self.git("tag", "-a", "v1", "-m", f"entrega de {NOMBRE}")
        self.fuga("etiqueta", "v1")
        self.git("tag", NOMBRE)
        self.fuga("nombre de la rama", NOMBRE)

    def test_cuentan_los_borradores_de_hoy_y_los_nombres_de_commits_que_ya_no_estan(self):
        self.escribir_privado("borradores/antes/reunion-reservada.md", "sin terminar\n")
        self.git_privado("reset", "-q", "--hard", "HEAD~1")
        for nombre in ("reunion-reservada", NOMBRE):
            with self.subTest(nombre):
                self.con_archivo("apuntes.md", f"{nombre}\n")
                self.fuga("nombra una nota o una fuente privada")
                self.deshacer()


class Tramos(ConSecretos):
    def test_con_siete_palabras_pasa_y_con_ocho_no(self):
        palabras = FRASE.split()
        self.con_archivo("apuntes.md", " ".join(palabras[:7]) + " y nada más\n")
        self.pasa()
        self.con_archivo("apuntes.md", "Dicen que " + " ".join(palabras[3:]) + " siempre\n")
        self.fuga("copia 8 o más palabras")

    def test_cada_texto_de_la_cabecera_cuenta(self):
        self.con_archivo("apuntes.md", f"{TITULO}\n")
        self.fuga("copia 8 o más palabras")
        self.deshacer()
        self.con_archivo("apuntes.md", f'---\ndice: "\\x6c{TITULO[1:]}"\n---\n')
        self.fuga("copia 8 o más palabras")
        self.deshacer()
        self.con_archivo("apuntes.md", f"---\ndice: nada\n# {FRASE}\n---\n")
        self.fuga("copia 8 o más palabras")

    def test_un_borrador_privado_sin_publicar_tambien(self):
        oculto = "nadie debe saber que la clave del almacén está bajo la maceta verde"
        self.escribir_privado("borradores/dato-del-almacen.md", f"{oculto}\n")
        self.con_archivo("apuntes.md", f"{oculto}\n")
        self.bloquea("copia 8 o más palabras")

    def test_el_texto_de_una_fuente_privada(self):
        self.con_archivo("apuntes.md", f"{HABLADO}\n")
        self.fuga("copia 8 o más palabras")
        self.deshacer()
        partido = f"## Transcript\n\n[00:00] {HABLADO[:30]}\n\n### 2. Cierre\n\n[00:09] {HABLADO[30:]}\n"
        self.fuente_privada(texto=partido)
        self.con_archivo("apuntes.md", f"{HABLADO}\n")
        self.fuga("copia 8 o más palabras")
        self.deshacer()
        documento = "otro documento reservado dice que el contrato vence antes de fin de año"
        (self.datos / "trabajo" / ID_PRIVADO / "texto.md").write_text(f"{documento}\n", encoding="utf-8")
        self.con_archivo("apuntes.md", f"{documento}\n")
        self.bloquea("copia 8 o más palabras")

    def test_un_lugar_de_un_documento_no_parte_una_frase(self):
        antes, despues = "el plazo del contrato de la bodega", "termina sin aviso el último viernes de marzo"
        texto = self.datos / "trabajo" / ID_PRIVADO / "texto.md"
        casos = {
            "otra página": f"[p. 1] {antes}\n[p. 2] {despues}\n",
            "con un título en medio": f"[p. 1] {antes}\n## Anexo\n[p. 2] {despues}\n",
            "otro apartado": f"[§ Plazos] {antes}\n[§ Plazos (2)] {despues}\n",
            "sin títulos": f"[párr. 1] {antes}\n[párr. 2] {despues}\n",
        }
        self.con_archivo("apuntes.md", f"{antes} {despues}\n")
        for nombre, contenido in casos.items():
            with self.subTest(nombre):
                texto.write_text(contenido, encoding="utf-8")
                self.fuga("copia 8 o más palabras")

    def test_de_una_fuente_que_ya_solo_tiene_destino_se_vigila_el_nombre(self):
        self.destino("doc-acta-interna-1a2b3c")
        self.con_archivo("apuntes.md", "Ver doc-acta-interna-1a2b3c.\n")
        self.bloquea("push detenido")

    def test_citar_la_misma_pagina_o_el_mismo_video_no_es_copiar(self):
        direccion = "https://docs.example.com/guia/de/reintentos/con/espera/creciente/y/tope"
        self.borrador_privado("otra-nota-privada", privada(f"Ver {direccion} y [[{VIDEO}]].\n", title="Otra cosa"))
        self.con_archivo("apuntes.md", f"Ver {direccion} y [[{VIDEO}]].\n")
        self.pasa()

    def test_lo_que_se_lee_de_un_enlace_tambien_se_compara(self):
        mitad, resto = FRASE.split(" siempre ")
        casos = {
            "alias.md": f"Ver [[{VIDEO}|{FRASE}]].\n",
            "destino.md": f"Ver [[{FRASE}]].\n",
            "seccion.md": f"Ver [[{VIDEO}#{FRASE}]].\n",
            "seccion-con-alias.md": f"Ver [[reintentos#{FRASE}|esto]].\n",
            "en-la-cabecera.md": f'---\ndice: "[[{FRASE}]]"\n---\n',
            # Lo que no se ve, en medio, no parte la frase que sí se lee.
            "partida.md": f"{mitad} [[reintentos#Otra sección|siempre {resto}]]\n",
        }
        for ruta, texto in casos.items():
            self.escribir(ruta, texto)
        self.confirmar("enlaces")
        salida = self.bloquea("push detenido")
        self.callado(salida)
        for ruta in casos:
            with self.subTest(ruta):
                self.assertIn(f" {ruta}: copia 8 o más palabras", salida)

    def test_enlazar_la_misma_nota_publica_no_es_copiar(self):
        larga = "esperar-cada-vez-mas-antes-de-volver-a-llamar-al-servicio"
        self.borrador(larga)
        self.aprobar(larga)
        enlaces = f"Ver [[{larga}]], [[{larga}#Pasos|los pasos]] y [[{VIDEO}|02:15]].\n"
        self.borrador_privado("otra-nota-privada", privada(enlaces, title="Otra cosa"))
        self.con_archivo("apuntes.md", enlaces)
        self.pasa()

    def test_las_ideas_de_una_fuente_privada(self):
        idea = "el taller cobra cuarenta soles por cada revisión nocturna de tractores"
        rechazada = "la segunda cámara frigorífica pierde presión cuando sube la marea"
        self.ideas(ID_PRIVADO, idea)
        self.ideas("reunion-de-marzo", {"borradores": [{"cuerpo": rechazada}]})  # sin carpeta en trabajo/
        publica = "conviene revisar el aceite del motor antes de cada viaje largo"
        self.ideas(VIDEO, publica)
        for ruta, texto in {"una.md": idea, "otra.md": rechazada, "id.md": "ver reunion-de-marzo"}.items():
            self.escribir(ruta, f"{texto}\n")
        self.confirmar("ideas")
        salida = self.bloquea("push detenido")
        self.callado(salida)
        for parte in ("una.md: copia 8", "otra.md: copia 8", "id.md: nombra una nota o una fuente privada"):
            with self.subTest(parte):
                self.assertIn(f" {parte}", salida)
        for secreto in ("tractores", "marea", "reunion-de-marzo"):
            self.assertNotIn(secreto, salida)
        self.deshacer()
        self.con_archivo("apuntes.md", f"{publica}\n")
        self.pasa()

    def test_unas_ideas_privadas_que_no_se_entienden_detienen_el_push_sin_nombrarlas(self):
        self.con_archivo("apuntes.md", "nada\n")
        ruta = self.ideas("reunion-de-marzo", "x")
        for texto in ("{a medias", "[]", '{"ideas": {}}', '{"ideas": ["suelta"]}', "\udcff"):
            with self.subTest(texto):
                ruta.write_text(texto, encoding="utf-8", errors="surrogateescape")
                self.assertNotIn("reunion", self.bloquea("no se puede comprobar"))

    def test_la_ficha_de_una_fuente_privada_cuenta_y_la_de_un_video_publico_no(self):
        reservado = "acta reservada del comité sobre la compra de los dos hornos nuevos"
        self.escribir_privado(f"fuentes/{ID_PRIVADO}.md", ficha(titulo=reservado))
        self.con_archivo("apuntes.md", f"{reservado}\n")
        self.assertNotIn("hornos", self.bloquea("copia 8 o más palabras"))
        self.deshacer()
        # Las fichas de un video público se repiten en las dos raíces: no son privadas.
        corriente = "cómo montar un horno de leña paso a paso en un patio pequeño"
        self.escribir_privado(f"fuentes/{VIDEO}.md", ficha(titulo=corriente))
        self.con_archivo("apuntes.md", f"{corriente}\n")
        self.pasa()

    def test_lo_que_ya_era_publico_no_cuenta(self):
        publica = "cuando un servicio externo falla conviene esperar un poco antes de repetir"
        self.con_archivo("README.md", f"{publica}\n")
        self.pasa()
        self.borrador_privado("cita-de-lo-publicado", privada(f"{publica}\n", title="Otra cosa"))
        self.con_archivo("apuntes.md", f"{publica}\n")
        self.pasa()


class OtrosControles(ConSecretos):
    def test_un_correo_en_las_notas_las_fichas_o_el_indice(self):
        correo = "persona@" + "example.org"
        for ruta in ("conocimientos/.apunte", "fuentes/.apunte", "INDICE.md"):
            with self.subTest(ruta):
                self.con_archivo(ruta, f"{correo}\n")
                self.assertNotIn(correo, self.bloquea(f"{ruta}: contiene un correo"))
                self.deshacer()
        self.con_archivo("apuntes.md", f"{correo}\n")
        self.pasa()

    def test_desde_un_worktree_se_mira_la_misma_raiz_privada(self):
        """El hook de un worktree hereda GIT_DIR: sin quitarlo, git miraría el repo público creyendo mirar el privado."""
        otro = self.repo.parent / "otro"
        self.git("worktree", "add", "-q", str(otro), "-b", "otra")
        (otro / "apuntes.md").write_text("nada\n", encoding="utf-8")
        self.git("-C", str(otro), "add", "-A")
        self.git("-C", str(otro), "commit", "-q", "--no-verify", "-m", "limpio")
        resultado = self.correr(["git", "push", "origin", "otra"], cwd=otro)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        (otro / "apuntes.md").write_text(f"{FRASE}\n", encoding="utf-8")
        self.git("-C", str(otro), "commit", "-q", "--no-verify", "-am", "con fuga")
        resultado = self.correr(["git", "push", "origin", "otra"], cwd=otro)
        self.assertNotEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("copia 8 o más palabras", resultado.stderr)
        self.callado(resultado.stderr)

    @unittest.skipIf(os.geteuid() == 0, "como administrador todo se puede leer")
    def test_lo_privado_que_no_se_puede_leer_detiene_el_push_sin_nombrarlo(self):
        cerrado = self.escribir_privado("borradores/asunto-muy-reservado.md", "x\n")
        cerrado.chmod(0)
        self.addCleanup(cerrado.chmod, 0o600)
        self.con_archivo("apuntes.md", "nada\n")
        self.assertNotIn("reservado", self.bloquea("no se puede comprobar"))

    def test_un_enlace_simbolico_en_la_raiz_privada_detiene_el_push(self):
        (self.privada / "borradores" / "asunto-muy-reservado.md").symlink_to(self.repo / "INDICE.md")
        self.con_archivo("apuntes.md", "nada\n")
        self.assertNotIn("reservado", self.bloquea("no se puede comprobar"))


class AlEscribirUnaPublica(Cerebro):
    """Lo mismo, antes de tener un commit que rehacer."""

    def setUp(self):
        super().setUp()
        self.borrador_privado(NOMBRE, privada())
        self.aprobar(NOMBRE)

    def no_publica(self, motivo, slug="reintentos"):
        for args in (("validar", slug), ("mostrar", slug), ("aprobar", slug, "--huella", "0" * 64)):
            with self.subTest(args[0]):
                antes = self.estado()
                resultado = self.cerebro(*args)
                self.assertEqual(resultado.returncode, 1, resultado.stdout)
                self.assertIn(motivo, resultado.stderr)
                for secreto in ("cisterna", "feriado", NOMBRE):
                    self.assertNotIn(secreto, resultado.stdout + resultado.stderr)
                self.assertEqual(self.estado(), antes)

    def test_nombra_una_nota_privada(self):
        self.borrador(texto=nota(f"{CUERPO}Como en {NOMBRE}.\n"))
        self.no_publica("nombra una nota o una fuente privada")

    def test_copia_de_una_nota_privada(self):
        for texto in (nota(f"{CUERPO}{FRASE}.\n"), nota(title=TITULO), nota(para_que=FRASE)):
            with self.subTest(texto=texto[:40]):
                self.borrador(texto=texto)
                self.no_publica("copia 8 o más palabras")

    def test_la_ficha_tambien_cuenta(self):
        self.borrador()
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha(titulo=FRASE))
        self.no_publica("copia 8 o más palabras")

    def test_quitar_sigue_funcionando_y_validar_avisa_de_lo_ya_publicado(self):
        self.borrador(texto=nota(f"{CUERPO}Algo sobre nombre-futuro.\n"))
        self.aprobar()
        self.escribir_privado("borradores/nombre-futuro.md", "apunte\n")
        validacion = self.cerebro("validar")
        self.assertEqual(validacion.returncode, 1, validacion.stdout)
        self.assertIn("conocimientos/reintentos.md: nombra una nota o una fuente privada", validacion.stderr)
        retirada = self.cerebro("quitar", "reintentos")
        self.assertEqual(retirada.returncode, 0, retirada.stderr)


if __name__ == "__main__":
    unittest.main()
