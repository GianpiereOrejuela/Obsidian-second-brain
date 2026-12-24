"""Citar en una nota un documento o una página leídos: el lugar, la copia, lo privado, con textos inventados."""

import json
import unittest

import yaml

from base import CUERPO, VIDEO, Cerebro, hoy, nota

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

    def ficha_doc(self, fuente=DOC, carpeta="borradores/fuentes", **cambios):
        campos = {"title": "Manual inventado de entregas", "autor": AUTOR, "consultado": "2026-01-03"}
        campos |= {"archivo": "manual.pdf"} if fuente.startswith("doc-") else {"url": "https://example.com/guia"}
        campos = {clave: valor for clave, valor in (campos | cambios).items() if valor is not None}
        cabecera = yaml.safe_dump(campos, allow_unicode=True, sort_keys=False, width=1000)
        # La fecha, sin comillas: así es una fecha y no un texto.
        cabecera = cabecera.replace("consultado: '2026-01-03'", "consultado: 2026-01-03")
        return self.escribir(f"{carpeta}/{fuente}.md", f"---\n{cabecera}---\n")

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
        }
        for nombre, texto in formas.items():
            with self.subTest(nombre):
                self.assertNotIn("copia", self.citar(texto).stderr)
        for nombre, texto in {
            "en el cuerpo": nota_doc(f"Según {AUTOR}. {TITULO_LARGO}.\n", [lugar]),
            "en otro campo": nota_doc(lugares=[lugar], para_que=TITULO_LARGO),
            "en un enlace del cuerpo": nota_doc(f"Según {AUTOR}. Ver {cita(lugar)}.\n", [lugar]),
        }.items():
            with self.subTest(nombre):
                self.assertIn("copia 12", self.citar(texto).stderr)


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


if __name__ == "__main__":
    unittest.main()
