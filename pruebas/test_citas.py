"""Citar en una nota un documento o una página leídos: el lugar, la copia, lo privado, con textos inventados."""

import json
import shutil
import sys
import unittest

import yaml

from base import CUERPO, PRIVADA, VIDEO, Cerebro, hoy, nota, nota_privada
from falsos import raiz_privada
from test_pre_push import ConRemoto

DOC = "doc-manual-de-entregas-a1b2c3"
WEB = "web-guia-de-esperas-0f9e8d"
AUTOR = "Taller Inventado"
TITULO_LARGO = "Cómo se decide cada mañana quién lleva las bombonas vacías hasta la planta de llenado"
TITULO_RARO = "Costes | C# (año 2) · Ñandú"
# Como lo deja `leer.py`: los títulos en su línea y cada párrafo con su lugar delante.
TEXTO = f"""# Manual inventado de entregas
## Horarios
[§ Horarios] El camión pequeño sale antes de que amanezca y vuelve cuando ya no queda ningún pedido pendiente.
## Horarios
[§ Horarios (2)] Los sábados nadie reparte fuera del barrio aunque el cliente insista mucho por teléfono.
## {TITULO_LARGO}
[§ {TITULO_LARGO}] {TITULO_LARGO}
## {TITULO_RARO}
[§ {TITULO_RARO}] Cada depósito nuevo se paga dos veces si nadie apunta su número en la hoja.
## Sin párrafos debajo
[p. 2] # nunca se deja la llave puesta en el contacto mientras se descargan las bombonas del camión
[p. 2] El turno de tarde revisa las válvulas una por una antes de cargar
# Un marcador entre dos páginas
[p. 3] y devuelve al almacén todas las que pierdan presión por la junta, como ya avisa [§ Falso] arriba.
[párr. 9] Filtro nuevo | cada tres meses | lo cambia quien cierra la tienda | sin apuntarlo en ningún sitio aparte
"""
CUERPO_DOC = f"Según {AUTOR}. Reparte temprano y apunta cada depósito.\n\n- Revisa las válvulas antes de cargar.\n"


def cita(lugar, fuente=DOC):
    return f"[[{fuente}|{lugar}]]"


def nota_doc(cuerpo=CUERPO_DOC, lugares=("§ Horarios",), **cambios):
    cambios.setdefault("fuentes", [cita(lugar) for lugar in lugares])
    return nota(cuerpo, atribuir=False, **cambios)


class Citas(Cerebro):
    def lectura(self, fuente=DOC, texto=TEXTO, destino="publico\n", terminado=True):
        """Lo que deja `leer.py` de una lectura, escrito a mano."""
        carpeta = self.datos / "trabajo" / fuente
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "texto.md").write_text(texto, encoding="utf-8")
        (carpeta / "documento.json").write_text(json.dumps({"terminado": terminado}), encoding="utf-8")
        if destino:
            self.destino(fuente, destino)
        return carpeta

    def ficha_doc(self, fuente=DOC, **cambios):
        campos = {"title": "Manual inventado de entregas", "autor": AUTOR, "consultado": hoy()}
        campos |= {"archivo": "manual.pdf"} if fuente.startswith("doc-") else {"url": "https://example.com/guia"}
        campos = {clave: valor for clave, valor in (campos | cambios).items() if valor is not None}
        cabecera = yaml.safe_dump(campos, allow_unicode=True, sort_keys=False, width=1000)
        return self.escribir(f"borradores/fuentes/{fuente}.md", f"---\n{cabecera}---\n")

    def citar(self, texto=None, fuente=DOC):
        """El borrador y la ficha del documento, y lo que dice `validar`."""
        self.borrador(texto=nota_doc() if texto is None else texto, con_ficha=False)
        self.ficha_doc(fuente)
        return self.cerebro("validar", "reintentos")


class Formas(Citas):
    def setUp(self):
        super().setUp()
        self.lectura()

    def test_cada_lugar_que_existe_vale(self):
        for lugar in ("§ Horarios", "§ Horarios (2)", f"§ {TITULO_RARO}", "p. 2", "p. 3", "párr. 9"):
            with self.subTest(lugar):
                errores = self.citar(nota_doc(lugares=[lugar])).stderr
                self.assertNotIn("campo «fuentes»", errores)
                self.assertNotIn("no está en el documento", errores)

    def test_una_cita_con_otra_forma_no_vale(self):
        for fuente in (
            cita("02:15"),
            cita("p. 2", VIDEO),
            cita("§ Horarios", VIDEO),
            cita("parr. 9"),
            cita("p. dos"),
            cita("§ "),
            cita("Horarios"),
            f"[[{DOC}]]",
            cita("p. 2", "doc-manual-12345"),
            cita("p. 2", "doc-manual-A1B2C3"),
            cita("p. 2", "pdf-manual-a1b2c3"),
        ):
            with self.subTest(fuente):
                self.assertIn("campo «fuentes»", self.citar(nota_doc(fuentes=[fuente])).stderr)

    def test_una_nota_mezcla_videos_y_documentos(self):
        texto = nota_doc(fuentes=[f"[[{VIDEO}|02:15]]", cita("p. 2")])
        self.borrador(texto=texto)
        self.ficha_doc()
        errores = self.cerebro("validar", "reintentos").stderr
        self.assertNotIn("campo «fuentes»", errores)
        self.assertNotIn("no está en el documento", errores)


class Lugar(Citas):
    def test_uno_inventado_se_rechaza_con_su_nombre(self):
        self.lectura()
        for lugar in (
            "§ Horarios (3)",
            "§ Horario",
            "§ horarios",
            "§ Sin párrafos debajo",
            "§ Falso",
            "p. 7",
            "párr. 2",
        ):
            with self.subTest(lugar):
                self.citar(nota_doc(lugares=[lugar]))
                self.rechaza(f"el lugar «{lugar}» no está en el documento {DOC}")

    def test_sin_el_texto_de_una_lectura_terminada_no_se_aprueba(self):
        casos = {
            "nunca leído": lambda carpeta: [ruta.unlink() for ruta in carpeta.iterdir()],
            "sin terminar": lambda carpeta: (carpeta / "documento.json").write_text('{"terminado": false}', "utf-8"),
            "sin resumen": lambda carpeta: (carpeta / "documento.json").unlink(),
            "resumen roto": lambda carpeta: (carpeta / "documento.json").write_text("{", "utf-8"),
            "resumen con otra forma": lambda carpeta: (carpeta / "documento.json").write_text("[]", "utf-8"),
            "sin texto": lambda carpeta: (carpeta / "texto.md").unlink(),
            "texto que no es UTF-8": lambda carpeta: (carpeta / "texto.md").write_bytes(b"\xff\xfe"),
        }
        for nombre, romper in casos.items():
            with self.subTest(nombre):
                romper(self.lectura())
                self.citar()
                self.rechaza(f"falta el texto del documento {DOC}: no se puede aprobar")

    def test_el_motivo_no_ensena_nada_de_una_fuente_privada(self):
        self.lectura(destino="privado\n")
        self.citar(nota_doc(lugares=["§ Nombre que nadie debe ver"]))
        errores = self.rechaza("cita una fuente privada: una nota pública no puede")
        self.assertIn("el lugar «oculto» no está en el documento «oculto»", errores)
        for secreto in (DOC, "nadie debe ver", "camión"):
            self.assertNotIn(secreto, errores)


class Copia(Citas):
    def setUp(self):
        super().setUp()
        self.lectura()

    def test_doce_palabras_seguidas_del_documento_se_rechazan(self):
        casos = {
            "un párrafo": "El camión pequeño sale antes de que amanezca y vuelve cuando ya",
            "uno que empieza por #": "nunca se deja la llave puesta en el contacto mientras se descargan",
            "de una página a otra": "revisa las válvulas una por una antes de cargar y devuelve al almacén",
            "una fila de tabla": "Filtro nuevo cada tres meses lo cambia quien cierra la tienda sin",
        }
        for nombre, frase in casos.items():
            with self.subTest(nombre):
                self.citar(nota_doc(f"Según {AUTOR}. {frase}.\n"))
                self.rechaza(f"copia 12 o más palabras seguidas del documento {DOC}")

    def test_el_titulo_del_propio_documento_no_es_una_copia_pero_lo_que_le_sigue_si(self):
        titulo = TITULO_LARGO
        sigue = "firmado por quien cierra la caja despues de apagar las luces del almacen grande"
        carpeta = self.lectura(texto=f"{TEXTO}[p. 4] {titulo} {sigue}\n")

        def validar(cuerpo, ficha_leida):
            (carpeta / "ficha.json").write_text(ficha_leida, encoding="utf-8")
            self.borrador(texto=nota_doc(cuerpo), con_ficha=False)
            self.ficha_doc(title=titulo, autor=None)
            return self.cerebro("validar", "reintentos")

        suya = json.dumps({"title": titulo})
        resultado = validar(f"Según {titulo}. Reparte temprano.\n", suya)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        casos = {
            "lo que sigue": (f"Según {titulo}. Va {sigue}.\n", suya),
            "el título y su continuación": (f"Según {titulo}. {titulo} {sigue}.\n", suya),
            "el final del título y lo que sigue": (f"Según {titulo}. La planta de llenado {sigue[:45]}.\n", suya),
            "sin ficha leída": (f"Según {titulo}.\n", "{"),
            "con otro título": (f"Según {titulo}.\n", json.dumps({"title": "Manual inventado de entregas"})),
            "con un título que no es texto": (f"Según {titulo}.\n", json.dumps({"title": 7})),
        }
        for nombre, (cuerpo, ficha_leida) in casos.items():
            with self.subTest(nombre):
                errores = validar(cuerpo, ficha_leida).stderr
                self.assertIn(f"reintentos.md: copia 12 o más palabras seguidas del documento {DOC}", errores)
                self.assertNotIn("Traceback", errores)

    def test_tambien_en_la_cabecera_y_en_la_ficha(self):
        frase = "Los sábados nadie reparte fuera del barrio aunque el cliente insista mucho"
        for nombre, texto, ficha in (("cabecera", nota_doc(para_que=frase), {}), ("ficha", nota_doc(), {"title": frase})):
            with self.subTest(nombre):
                self.borrador(texto=texto, con_ficha=False)
                self.ficha_doc(**ficha)
                self.rechaza(f"copia 12 o más palabras seguidas del documento {DOC}")

    def test_once_palabras_no_son_copia(self):
        errores = self.citar(nota_doc(f"Según {AUTOR}. El camión pequeño sale antes de que amanezca y vuelve.\n")).stderr
        self.assertNotIn("copia", errores)

    def test_citar_un_titulo_largo_no_es_copiar_pero_contarlo_si(self):
        lugar = f"§ {TITULO_LARGO}"
        valida = nota_doc(lugares=[lugar])
        formas = {
            "como la escribe YAML": valida,
            "entre comillas dobles y con escapes": valida.replace(f"'{cita(lugar)}'", f'"[[{DOC}|\\u00a7 {TITULO_LARGO}]]"'),
            "partida en dos líneas": valida.replace(f"'{cita(lugar)}'", f'"{cita(lugar).replace("mañana ", "mañana" + chr(10) + "    ")}"'),
            "en un bloque": valida.replace(f"'{cita(lugar)}'", f"|-\n  {cita(lugar)}"),
            "dos en una sola línea": valida.replace(f"\n- '{cita(lugar)}'", f" ['{cita(lugar)}', '{cita('p. 2')}']"),
        }
        for nombre, texto in formas.items():
            with self.subTest(nombre):
                errores = self.citar(texto).stderr
                self.assertNotIn("copia", errores)
                self.assertNotIn("campo «fuentes»", errores)
        repetida = nota_doc(lugares=[lugar], para_que=cita(lugar))
        for nombre, texto in {
            "en el cuerpo": nota_doc(f"Según {AUTOR}. {TITULO_LARGO}.\n", [lugar]),
            "en otro campo": nota_doc(lugares=[lugar], para_que=TITULO_LARGO),
            "en un enlace del cuerpo": nota_doc(f"Según {AUTOR}. Ver {cita(lugar)}.\n", [lugar]),
            "la misma cita en otro campo": repetida,
            "la misma cita con un alias": repetida.replace("para_que: ", "para_que: &c ").replace(f"- '{cita(lugar)}'", "- *c"),
        }.items():
            with self.subTest(nombre):
                self.assertIn("copia 12", self.citar(texto).stderr)

    def test_una_ficha_con_la_cabecera_rota_se_rechaza_con_su_motivo(self):
        self.borrador(texto=nota_doc(), con_ficha=False)
        self.escribir(f"borradores/fuentes/{DOC}.md", "---\ntitle: [sin cerrar\n---\n")
        self.rechaza(f"borradores/fuentes/{DOC}.md: YAML inválido")


class LugarPublicado(Citas):
    """Una nota que ya está publicada: se escribe a mano para no depender de cómo se aprueba."""

    MOTIVO = f"el lugar «p. 7» no está en el documento {DOC}"

    def setUp(self):
        super().setUp()
        self.lectura()
        publicada = nota_doc(lugares=["p. 7"], aprobado=hoy(), revisar=hoy())
        self.escribir("conocimientos/reparto.md", publicada)
        self.confirmar("publicada a mano")

    def test_validar_y_clasificar_rechazan_un_lugar_inventado(self):
        self.assertIn(f"conocimientos/reparto.md: {self.MOTIVO}", self.cerebro("validar").stderr)
        lista = self.repo.parent / "cambios.tsv"
        lista.write_text("reparto\tautomatizacion\tpractica\tautomatizacion\n", encoding="utf-8")
        antes = self.estado()
        self.assertIn(self.MOTIVO, self.cerebro("clasificar", str(lista)).stderr)
        self.assertEqual(self.estado(), antes)


class Ficha(Citas):
    def setUp(self):
        super().setUp()
        self.lectura()
        self.lectura(WEB)

    def test_la_del_documento_lleva_archivo_y_la_de_la_pagina_url(self):
        casos = {
            "documento completo": (DOC, {"fecha": hoy()}, None),
            "documento sin autor ni fecha": (DOC, {"autor": None}, None),
            "página": (WEB, {}, None),
            "documento con url": (DOC, {"archivo": None, "url": "https://example.com/a"}, "falta el campo «archivo»"),
            "documento con las dos": (DOC, {"url": "https://example.com/a"}, "campo «url» no permitido"),
            "página con archivo": (WEB, {"url": None, "archivo": "a.pdf"}, "falta el campo «url»"),
            "página con las dos": (WEB, {"archivo": "a.pdf"}, "campo «archivo» no permitido"),
            "archivo con carpeta": (DOC, {"archivo": "docs/a.pdf"}, "campo «archivo» con tipo o valor"),
            "archivo con barra de Windows": (DOC, {"archivo": "docs\\a.pdf"}, "campo «archivo» con tipo o valor"),
            "url sin https": (WEB, {"url": "http://example.com/a"}, "campo «url» con tipo o valor"),
            "sin consultado": (DOC, {"consultado": None}, "falta el campo «consultado»"),
            "consultado que no es fecha": (DOC, {"consultado": "ayer"}, "campo «consultado» con tipo o valor"),
            "sin title": (DOC, {"title": None}, "falta el campo «title»"),
            "con canal": (DOC, {"canal": "Canal"}, "campo «canal» no permitido"),
        }
        for nombre, (fuente, cambios, motivo) in casos.items():
            with self.subTest(nombre):
                según = cambios.get("autor", AUTOR) or "Manual inventado de entregas"
                texto = nota_doc(f"Según {según}.\n", fuentes=[cita("§ Horarios", fuente)])
                self.borrador(texto=texto, con_ficha=False)
                ficha = self.ficha_doc(fuente, **cambios)
                resultado = self.cerebro("validar", "reintentos")
                if motivo is None:
                    self.assertEqual(resultado.returncode, 0, resultado.stderr)
                else:
                    self.assertIn(motivo, resultado.stderr)
                ficha.unlink()

    def test_falta_la_ficha(self):
        self.borrador(texto=nota_doc(), con_ficha=False)
        self.rechaza(f"fuentes/{DOC}.md: falta la ficha del documento (borradores/fuentes/)")

    def test_cerebro_escribe_su_lista_de_notas_y_la_retira_sin_ninguna(self):
        self.borrador(texto=nota_doc(), con_ficha=False)
        self.ficha_doc()
        self.aprobar()
        self.assertFalse((self.repo / "borradores" / "fuentes" / f"{DOC}.md").exists())
        self.assertIn("## Notas\n\n- [[reintentos]]\n", self.leer(f"fuentes/{DOC}.md"))
        segunda = nota_doc(lugares=["p. 2"], fuentes=[cita("p. 2"), f"[[{VIDEO}|02:15]]"], title="Otra nota")
        self.borrador("otra-nota", segunda)
        self.aprobar("otra-nota")
        self.assertIn("- [[otra-nota]]\n- [[reintentos]]\n", self.leer(f"fuentes/{DOC}.md"))
        self.assertEqual(self.cerebro("validar").returncode, 0)

        self.assertEqual(self.cerebro("quitar", "reintentos").returncode, 0)
        self.assertNotIn("reintentos", self.leer(f"fuentes/{DOC}.md"))
        self.assertEqual(self.cerebro("quitar", "otra-nota").returncode, 0)
        self.assertFalse((self.repo / "fuentes" / f"{DOC}.md").exists())
        self.assertFalse((self.repo / "fuentes" / f"{VIDEO}.md").exists())

    def test_en_la_raiz_privada_si_se_cita_un_documento_privado(self):
        self.destino(DOC)
        self.escribir_privado("borradores/reparto-del-norte.md", nota_doc())
        self.escribir_privado(f"borradores/fuentes/{DOC}.md", self.ficha_doc().read_text(encoding="utf-8"))
        self.aprobar("reparto-del-norte")
        self.assertTrue((self.privada / "fuentes" / f"{DOC}.md").is_file())
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class Segun(Citas):
    def setUp(self):
        super().setUp()
        self.lectura()

    def validar(self, frase, **ficha):
        self.borrador(texto=nota_doc(f"{frase}\n"), con_ficha=False)
        self.ficha_doc(**ficha)
        return self.cerebro("validar", "reintentos")

    def test_nombra_al_autor_o_si_no_lo_tiene_el_titulo(self):
        titulo = "Manual de reparto | Edición del norte"
        for frase, autor, vale in (
            (f"Según {AUTOR}.", AUTOR, True),
            (f"Según el taller de {AUTOR}.", AUTOR, True),
            ("Según Manual de reparto.", AUTOR, False),
            ("Según Manual de reparto | Edición del norte.", None, True),
            ("Según Manual de reparto.", None, True),
            ("Según Manual.", None, False),
            (f"Según {AUTOR}.", None, False),
        ):
            with self.subTest(frase, autor=autor):
                resultado = self.validar(frase, title=titulo, autor=autor)
                self.assertEqual(resultado.returncode == 0, vale, resultado.stderr)

    def test_el_motivo_dice_que_escribir(self):
        for autor, pide in ((AUTOR, f"«según {AUTOR}»"), (None, "«según Manual de reparto»")):
            with self.subTest(autor=autor):
                errores = self.validar("Sin atribuir.", title="Manual de reparto | Norte", autor=autor).stderr
                self.assertIn(f"su primer párrafo tiene que decir {pide}", errores)
        self.borrador(texto=nota_doc("Sin atribuir.\n"), con_ficha=False)
        (self.repo / "borradores" / "fuentes" / f"{DOC}.md").unlink()
        self.rechaza("tiene que decir «según» y el autor o el título de su ficha")


class SinTexto(Citas):
    """Otra copia del repo: lo publicado está, el texto leído no."""

    def setUp(self):
        super().setUp()
        self.carpeta = self.lectura()
        self.borrador(texto=nota_doc(), con_ficha=False)
        self.ficha_doc()
        self.aprobar()

    def test_validar_avisa_sin_fallar(self):
        (self.carpeta / "documento.json").unlink()
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        aviso = f"aviso: sin el texto del documento {DOC}, no se comprobó la copia ni los lugares\n"
        self.assertEqual(resultado.stderr, aviso)

    def test_el_aviso_no_ensena_el_nombre_de_una_fuente_privada(self):
        self.destino(DOC)
        (self.carpeta / "documento.json").unlink()
        resultado = self.cerebro("validar")
        self.assertIn("cita una fuente privada", resultado.stderr)
        self.assertNotIn(f"[[{DOC}", resultado.stderr)
        self.assertNotIn(f"documento {DOC}", resultado.stderr)


class OtraCopia(Citas):
    """Un clon del repo, con la carpeta de datos vacía salvo la raíz privada y la lista sin la que no se valida nada."""

    def setUp(self):
        super().setUp()
        self.lectura(WEB, destino="publico\n")
        self.borrador(texto=nota_doc(fuentes=[cita("§ Horarios", WEB)]), con_ficha=False)
        self.ficha_doc(WEB)
        self.aprobar()
        clon = self.repo.parent / "clon"
        self.git("clone", "-q", str(self.repo), str(clon))
        datos = self.repo.parent / "datos-del-clon"
        datos.mkdir()
        self.repo, self.datos, self.privada = clon, datos, datos / "privado"
        self.entorno["APRENDER_DIR"] = str(datos)
        raiz_privada(self.privada)
        self.privadas(PRIVADA)

    def rechazada_por_privada(self):
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        self.assertIn("cita una fuente privada: una nota pública no puede", resultado.stderr)

    def test_lo_publicado_se_valida_sin_nada_de_lo_leido(self):
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        aviso = f"aviso: sin el texto del documento {WEB}, no se comprobó la copia ni los lugares\n"
        self.assertEqual(resultado.stderr, aviso)
        self.assertEqual(self.cerebro("destino", WEB).returncode, 1, "sin lectura no hay fuente que consultar")

    def test_con_archivo_de_destino_manda_el_archivo(self):
        for nombre, contenido in {"privado": b"privado\n", "raro": b"quiza\n", "ilegible": b"\xff"}.items():
            with self.subTest(nombre):
                self.destino(WEB).write_bytes(contenido)
                self.rechazada_por_privada()
        with self.subTest("enlace roto"):
            ruta = self.datos / "destinos" / WEB
            ruta.unlink()
            ruta.symlink_to(self.datos / "no-esta")
            self.rechazada_por_privada()

    def test_un_cambio_cualquiera_se_sube(self):
        for clave, valor in (("user.name", "Otra"), ("user.email", "otra@example.com"), ("core.hooksPath", ".githooks")):
            self.git("config", clave, valor)
        self.escribir("apuntes.md", "nada privado\n")
        self.confirmar("cambio")
        # A otra rama: git no deja subir a la que el original tiene abierta.
        resultado = self.correr(["git", "push", "origin", "main:otra"])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_una_ficha_publicada_y_retirada_despues_sigue_siendo_publica(self):
        original = str(self.repo.parent / "repo")
        self.git("-C", original, "rm", "-q", f"fuentes/{WEB}.md")
        self.git("-C", original, "commit", "-q", "-m", "retirada")
        self.git("fetch", "-q")
        self.git("reset", "-q", "--hard", "origin/main")
        self.assertFalse((self.repo / "fuentes" / f"{WEB}.md").exists())
        self.lectura(WEB, destino="")
        self.assertEqual(self.cerebro("destino", WEB).stdout, "publico\n")

    def test_una_ficha_sin_subir_no_hace_publica_la_fuente(self):
        nueva = "web-otra-guia-123abc"
        ficha = self.leer(f"fuentes/{WEB}.md")
        self.escribir(f"fuentes/{nueva}.md", ficha)
        self.escribir("conocimientos/otra-nota.md", nota_doc(fuentes=[cita("p. 2", nueva)], aprobado=hoy(), revisar=hoy()))
        with self.subTest("solo en disco"):
            self.assertIn("conocimientos/otra-nota.md: cita una fuente privada", self.cerebro("validar").stderr)
        with self.subTest("en el área de preparación"):
            self.git("add", "-A")
            self.assertIn("conocimientos/otra-nota.md: cita una fuente privada", self.cerebro("validar").stderr)
        with self.subTest("en un commit sin subir"):
            self.git("-c", "user.name=Otra", "-c", "user.email=otra@example.com", "commit", "-q", "-m", "a mano")
            self.assertIn("conocimientos/otra-nota.md: cita una fuente privada", self.cerebro("validar").stderr)
        with self.subTest("un borrador con su ficha nueva"):
            self.lectura(nueva, destino="")
            self.borrador("borrador-nuevo", nota_doc(fuentes=[cita("p. 2", nueva)]), con_ficha=False)
            self.ficha_doc(nueva)
            self.assertIn("cita una fuente privada", self.cerebro("validar", "borrador-nuevo").stderr)

    def test_destino_dice_lo_que_se_aplica(self):
        self.lectura(WEB, destino="")
        self.assertEqual(self.cerebro("destino", WEB).stdout, "publico\n")
        self.lectura("web-nunca-publicada-123abc", destino="")
        self.assertEqual(self.cerebro("destino", "web-nunca-publicada-123abc").stdout, "privado\n")

    def test_una_nota_privada_que_la_cita_no_la_vuelve_privada(self):
        # Su nombre entraría en la lista de lo privado y el push de la propia ficha quedaría detenido.
        ficha = self.leer(f"fuentes/{WEB}.md")
        self.escribir_privado(f"fuentes/{WEB}.md", ficha)
        self.git_privado("add", "-A")
        self.git_privado("commit", "-q", "-m", "ficha")
        self.assertEqual(self.cerebro("validar").returncode, 0)


class ConLeer(Citas):
    def test_el_id_y_el_lugar_que_da_leer_valen_en_una_cita(self):
        original = self.repo.parent / "Manual de Reparto (v2).md"
        original.write_text("# Manual\n\n## Costes [2026]\n\nCada depósito se apunta en la hoja.\n", encoding="utf-8")
        leida = self.correr([sys.executable, str(self.repo / "scripts" / "leer.py"), str(original)])
        self.assertEqual(leida.returncode, 0, leida.stderr)
        fuente = leida.stdout.splitlines()[0].removeprefix("id: ")
        texto = nota_doc(fuentes=[cita("§ Costes (2026)", fuente)])
        self.escribir_privado("borradores/reparto-del-norte.md", texto)
        ficha = self.ficha_doc(fuente)
        self.escribir_privado(f"borradores/fuentes/{fuente}.md", ficha.read_text(encoding="utf-8"))
        resultado = self.cerebro("validar", "reparto-del-norte")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class Privado(Citas):
    def test_una_publica_no_cita_un_documento_privado(self):
        casos = {
            "solo el documento": nota_doc(),
            "con un video público": nota_doc(fuentes=[f"[[{VIDEO}|02:15]]", cita("§ Horarios")]),
        }
        self.lectura(destino="privado\n")
        for nombre, texto in casos.items():
            with self.subTest(nombre):
                self.borrador(texto=texto)
                self.ficha_doc()
                self.rechaza("cita una fuente privada: una nota pública no puede")

    def test_sin_archivo_de_destino_un_documento_es_privado(self):
        self.lectura(destino="")
        self.citar()
        self.rechaza("cita una fuente privada: una nota pública no puede")


class SinDestinos(Citas, ConRemoto):
    """Se pierde `destinos/` y un commit local lleva algo de un documento privado: el push no lo deja salir."""

    FRASE = "El camión pequeño sale antes de que amanezca y vuelve cuando ya no queda ningún pedido pendiente"

    def setUp(self):
        super().setUp()
        self.pasa()
        ficha = self.ficha_doc()
        self.ficha = ficha.read_text(encoding="utf-8")
        ficha.unlink()

    def test_el_push_se_detiene_sin_nombrar_el_documento(self):
        nombra, cita_privada = "nombra una nota o una fuente privada", "cita una fuente privada: una nota pública no puede"
        suya = nota_doc(aprobado=hoy(), revisar=hoy())
        ficha = {f"fuentes/{DOC}.md": self.ficha}
        casos = {
            "la ficha a mano": (True, ficha, [nombra, cita_privada]),
            "la ficha y una frase del texto": (True, {**ficha, "apuntes.md": f"{self.FRASE}\n"}, [nombra, "copia 8 o más"]),
            "la ficha, sin nada en la carpeta de datos": (False, ficha, [cita_privada]),
            "una nota que lo cita, sin nada en la carpeta de datos": (False, {"conocimientos/reparto.md": suya}, [cita_privada]),
        }
        for nombre, (con_texto, archivos, motivos) in casos.items():
            with self.subTest(nombre):
                carpeta = self.lectura(destino="privado\n")
                shutil.rmtree(self.datos / "destinos")
                if not con_texto:
                    shutil.rmtree(carpeta)
                for ruta, texto in archivos.items():
                    self.escribir(ruta, texto)
                self.confirmar("a mano")
                try:
                    salida = self.bloquea("push detenido")
                    for motivo in motivos:
                        self.assertIn(motivo, salida)
                    for secreto in (DOC, "camión", "Manual inventado"):
                        self.assertNotIn(secreto, salida)
                finally:
                    self.git("reset", "-q", "--hard", "HEAD~1")
                    # Si se escapó, el caso siguiente parte otra vez de un remoto limpio.
                    self.git("push", "-q", "--no-verify", "-f", "origin", "main")

    def test_la_de_una_pagina_publica_sube_y_despues_ya_no_hace_falta_su_destino(self):
        self.lectura(WEB)
        self.borrador(texto=nota_doc(fuentes=[cita("§ Horarios", WEB)]), con_ficha=False)
        self.ficha_doc(WEB)
        self.aprobar()
        self.pasa()
        shutil.rmtree(self.datos / "destinos")
        segunda = nota_doc(fuentes=[cita("p. 2", WEB)], title="Otra nota")
        self.borrador("otra-nota", segunda, con_ficha=False)
        self.aprobar("otra-nota")
        self.pasa()


class Nombre(Citas):
    MOTIVO = "el nombre de una nota no puede tener la forma del id de un documento"

    def test_un_borrador_no_se_llama_como_un_documento(self):
        for slug in (DOC, WEB, "web-scraping-deface"):
            with self.subTest(slug):
                self.borrador(slug)
                self.rechaza(self.MOTIVO, slug)
        for slug in ("web-scraping-en-serie", "doc-de-a1b2c", "documentos-a1b2c3"):
            with self.subTest(slug):
                self.borrador(slug)
                self.assertNotIn(self.MOTIVO, self.cerebro("validar", slug).stderr)

    def test_una_publicada_tampoco(self):
        self.escribir(f"conocimientos/{WEB}.md", nota(CUERPO, aprobado=hoy(), revisar=hoy()))
        errores = self.cerebro("validar").stderr
        self.assertIn(f"conocimientos/{WEB}.md: {self.MOTIVO}", errores)


class TituloPublico(Citas, ConRemoto):
    """Una nota privada y otra pública citan el mismo apartado, de título largo, de una página pública."""

    LUGAR = f"§ {TITULO_LARGO}"
    RESERVADO = "Nadie debe saber que la llave del almacén está bajo la maceta"

    def setUp(self):
        super().setUp()
        self.pasa()
        self.lectura(WEB)

    def privada_que_cita(self, lugar=LUGAR, **cambios):
        texto = nota_privada(f"Según {AUTOR}. Se apunta cada corte.\n", atribuir=False, fuentes=[cita(lugar, WEB)], **cambios)
        self.escribir_privado("borradores/reparto-del-norte.md", texto)

    def publicar_la_publica(self):
        resultado = self.citar(nota_doc(fuentes=[cita(self.LUGAR, WEB)]), WEB)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.aprobar()
        self.assertEqual(self.cerebro("validar").returncode, 0)
        self.pasa()

    def test_con_la_privada_en_borrador(self):
        self.privada_que_cita()
        self.publicar_la_publica()

    def test_con_la_privada_publicada(self):
        self.privada_que_cita()
        ficha = self.ficha_doc(WEB)
        self.escribir_privado(f"borradores/fuentes/{WEB}.md", ficha.read_text(encoding="utf-8"))
        self.aprobar("reparto-del-norte")
        self.publicar_la_publica()

    def test_lo_que_no_es_el_titulo_de_un_apartado_publico_sigue_contando(self):
        casos = {
            "el documento es privado": (TITULO_LARGO, {}, lambda carpeta: self.destino(WEB)),
            "falta su texto": (TITULO_LARGO, {}, shutil.rmtree),
            "la lectura no terminó": (TITULO_LARGO, {}, lambda carpeta: (carpeta / "documento.json").unlink()),
            "el lugar es inventado": (self.RESERVADO, {"lugar": f"§ {self.RESERVADO}"}, lambda carpeta: None),
            "la cita se repite en otro campo": (TITULO_LARGO, {"para_que": cita(self.LUGAR, WEB)}, lambda carpeta: None),
        }
        for nombre, (texto, cambios, preparar) in casos.items():
            with self.subTest(nombre):
                preparar(self.lectura(WEB))
                self.privada_que_cita(**cambios)
                self.con_archivo("apuntes.md", f"{texto}\n")
                try:
                    self.assertNotIn(texto, self.bloquea("apuntes.md: copia 8 o más palabras seguidas de algo privado"))
                finally:
                    self.git("reset", "-q", "--hard", "HEAD~1")


if __name__ == "__main__":
    unittest.main()
