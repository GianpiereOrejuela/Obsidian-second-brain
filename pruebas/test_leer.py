"""`leer.py` con documentos hechos en la prueba y una red de mentira: sin red y sin datos de nadie."""

import base64
import json
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from base import PRIVADA, Cerebro, hoy
from documentos import docx, parrafo, pdf, tabla

sys.path.insert(0, str(__import__("base").RAIZ / "scripts"))
import descarga  # noqa: E402
import extraer  # noqa: E402
import leer  # noqa: E402

# Lo que no puede salir nunca en pantalla: está en el texto de los documentos de prueba.
SECRETO = "marmolillo"
RELLENO = "Cada entrega se apunta en la libreta del mostrador antes de cerrar la tienda por la tarde."
PAGINA = "https://docs.example.com/guia/reintentos"
PUBLICA = "93.184.216.34"

# Corre `leer.py` de verdad, con las páginas y los nombres del guion en lugar de la red.
CORRER = """import base64, email.message, io, json, runpy, socket, sys, urllib.error, urllib.request, urllib.response
from pathlib import Path
base = Path(sys.argv[1])
guion = json.loads((base / "red.json").read_text(encoding="utf-8"))


def https_open(manejador, peticion):
    url = peticion.full_url
    with open(base / "pedidas.txt", "a", encoding="utf-8") as registro:
        registro.write(url + "\\n")
    if url not in guion["paginas"]:
        raise urllib.error.URLError("sin red")
    pagina = guion["paginas"][url]
    cabeceras = email.message.Message()
    cabeceras["Content-Type"] = pagina["tipo"]
    codigo = 200
    if pagina.get("redirige"):
        cabeceras["Location"], codigo = pagina["redirige"], 302
    respuesta = urllib.response.addinfourl(io.BytesIO(base64.b64decode(pagina["cuerpo"])), cabeceras, url, codigo)
    respuesta.msg = ""
    return respuesta


def getaddrinfo(host, puerto, *args, **opciones):
    ip = guion["dns"].get(host, "93.184.216.34")
    if ip is None:
        raise socket.gaierror("no se conoce")
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, puerto))]


urllib.request.HTTPSHandler.https_open = https_open
socket.getaddrinfo = getaddrinfo
if guion["memoria"]:  # el tope duro que ya trae el sistema
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (guion["memoria"], guion["memoria"]))
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def html(cuerpo, titulo="Guía de reintentos", cabeza=""):
    return f"<!doctype html><html><head><title>{titulo}</title>{cabeza}</head><body>{cuerpo}</body></html>"


def articulo(extra=""):
    return f"<h1>Reintentos</h1><p>{(RELLENO + ' ') * 4}El {SECRETO} manda.</p>{extra}"


class Leer(Cerebro):
    def setUp(self):
        super().setUp()
        self.base = self.repo.parent.resolve()
        self.originales = self.base / "documentos"
        self.originales.mkdir()
        (self.base / "correr.py").write_text(CORRER, encoding="utf-8")
        self.paginas, self.dns, self.memoria = {}, {}, None

    # La red de mentira

    def pagina(self, url=PAGINA, cuerpo=None, tipo="text/html; charset=utf-8", redirige=None):
        cuerpo = html(articulo()) if cuerpo is None else cuerpo
        datos = cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode()
        self.paginas[url] = {"tipo": tipo, "cuerpo": base64.b64encode(datos).decode(), "redirige": redirige}

    def pedidas(self):
        ruta = self.base / "pedidas.txt"
        return ruta.read_text(encoding="utf-8").splitlines() if ruta.exists() else []

    # Lo que se corre y lo que deja

    def archivo(self, nombre, contenido):
        ruta = self.originales / nombre
        ruta.write_bytes(contenido if isinstance(contenido, bytes) else contenido.encode())
        return ruta

    def leer_fuente(self, fuente):
        guion = {"paginas": self.paginas, "dns": self.dns, "memoria": self.memoria}
        (self.base / "red.json").write_text(json.dumps(guion), encoding="utf-8")
        script = str(self.repo / "scripts" / "leer.py")
        resultado = self.correr([sys.executable, str(self.base / "correr.py"), str(self.base), script, str(fuente)])
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertNotIn(SECRETO, resultado.stdout + resultado.stderr)
        return resultado

    def lee(self, fuente):
        """El id de lo leído, que es lo primero que dice."""
        resultado = self.leer_fuente(fuente)
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.salida = resultado.stdout
        return re.match(r"id: (\S+)\n", resultado.stdout)[1]

    def texto(self, fuente):
        return (self.datos / "trabajo" / fuente / "texto.md").read_text(encoding="utf-8")

    def ficha(self, fuente):
        return json.loads((self.datos / "trabajo" / fuente / "ficha.json").read_text(encoding="utf-8"))

    def resumen(self, fuente):
        return json.loads((self.datos / "trabajo" / fuente / "documento.json").read_text(encoding="utf-8"))

    def decidido(self, fuente):
        return (self.datos / "destinos" / fuente).read_text(encoding="utf-8").strip()

    def nada_guardado(self):
        for carpeta in ("trabajo", "destinos"):
            hallados = [r.name for r in (self.datos / carpeta).glob("*") if r.name != "vid-Ejemplo"]
            self.assertEqual(hallados, [], carpeta)


class Formatos(Leer):
    def test_un_pdf_sale_por_paginas_con_los_marcadores_de_titulos(self):
        paginas = [
            [f"El {SECRETO} de la primera pagina explica algo que es muy impor-", "tante para todos los del turno.", "Fin."],
            ["La segunda pagina sigue con el mismo asunto y no tiene marcador alguno."],
            ["La tercera abre otro apartado con sus propias palabras y sus datos."],
        ]
        datos = pdf(
            paginas,
            marcadores=[("Cómo [se] hace", 0), ("Detalle", 2, 2)],
            info={"Title": "Manual del turno", "Author": "Ana Inventada", "CreationDate": "D:20260102030405Z"},
        )
        fuente = self.lee(self.archivo("Manual de Café 2026.pdf", datos))
        self.assertRegex(fuente, r"\Adoc-manual-de-cafe-2026-[0-9a-f]{6}\Z")
        lineas = self.texto(fuente).splitlines()
        self.assertEqual(lineas[0], "# Cómo [se] hace")
        self.assertIn("es muy importante para todos los del turno.", lineas[1])
        self.assertTrue(lineas[1].startswith("[p. 1] "), lineas)
        self.assertIn("[p. 2] La segunda pagina sigue con el mismo asunto y no tiene marcador alguno.", lineas)
        self.assertEqual(lineas[-2:], ["## Detalle", "[p. 3] La tercera abre otro apartado con sus propias palabras y sus datos."])
        ficha = {"title": "Manual del turno", "autor": "Ana Inventada", "fecha": "2026-01-02"}
        ficha |= {"consultado": hoy().isoformat(), "archivo": "Manual de Café 2026.pdf"}
        self.assertEqual(self.ficha(fuente), ficha)
        resumen = self.resumen(fuente)
        esperado = ("pdf", 3, len(self.texto(fuente)), True)
        self.assertEqual(tuple(resumen[c] for c in ("tipo", "paginas", "caracteres", "terminado")), esperado)
        self.assertRegex(resumen["huella"], r"\A[0-9a-f]{64}\Z")
        for dicho in ("tipo: PDF", "3 páginas", "destino: privado", "archivo de este equipo", f"destino {fuente} publico"):
            self.assertIn(dicho, self.salida)
        self.assertNotIn(str(self.originales), json.dumps(self.ficha(fuente)))

    def test_un_word_sigue_sus_estilos_sus_listas_y_sus_tablas(self):
        cuerpo = "".join(
            [
                parrafo(f"Antes de cualquier título va el {SECRETO}."),
                parrafo("Plan", "Ttulo1"),
                parrafo("Uno\tdos [[tres]]"),
                tabla(["celda a", "celda b"], ["celda c", "celda d"]),
                parrafo("Con nivel en el estilo", "Apartado"),
                parrafo("dentro del nivel tres"),
                parrafo("Heredado del estilo", "Heredado"),
                parrafo("Con nivel en el párrafo", nivel=1),
                parrafo("Plan", "Ttulo1"),
                parrafo("fin"),
            ]
        )
        propiedades = "<dc:title>Plan del año</dc:title><dc:creator>Ana</dc:creator>"
        propiedades += "<dcterms:created>2026-03-04T10:00:00Z</dcterms:created>"
        fuente = self.lee(self.archivo("plan.docx", docx(cuerpo, propiedades)))
        self.assertEqual(
            self.texto(fuente).splitlines(),
            [
                f"[párr. 1] Antes de cualquier título va el {SECRETO}.",
                "# Plan",
                "[§ Plan] Uno dos [tres]]",
                "[§ Plan] celda a | celda b",
                "[§ Plan] celda c | celda d",
                "### Con nivel en el estilo",
                "[§ Con nivel en el estilo] dentro del nivel tres",
                "### Heredado del estilo",
                "## Con nivel en el párrafo",
                "# Plan",
                "[§ Plan (2)] fin",
            ],
        )
        self.assertEqual(self.resumen(fuente)["tipo"], "word")
        ficha = self.ficha(fuente)
        self.assertEqual((ficha["title"], ficha["autor"], ficha["fecha"]), ("Plan del año", "Ana", "2026-03-04"))

    def test_markdown_y_texto(self):
        marcado = f"# Turno\n\nUna línea\nque sigue {SECRETO}.\n\n- uno\n- dos\n\n```\n# no es título\n```\n\n## C#\notra\n"
        fuente = self.lee(self.archivo("turno.md", marcado))
        self.assertEqual(
            self.texto(fuente).splitlines(),
            [
                "# Turno",
                f"[§ Turno] Una línea que sigue {SECRETO}.",
                "[§ Turno] - uno",
                "[§ Turno] - dos",
                "[§ Turno] # no es título",
                "## C#",
                "[§ C#] otra",
            ],
        )
        self.assertEqual((self.ficha(fuente)["title"], self.resumen(fuente)["apartados"]), ("Turno", 2))
        fuente = self.lee(self.archivo("acta.txt", f"primer {SECRETO}\r\nsigue\r\n\r\n# segundo\r\n"))
        self.assertEqual(self.texto(fuente), f"[párr. 1] primer {SECRETO} sigue\n[párr. 2] # segundo\n")
        self.assertEqual(self.ficha(fuente)["title"], "acta")
        self.assertNotIn("autor", self.ficha(fuente))

    def test_de_una_pagina_solo_entra_el_texto_visible(self):
        ocultos = "<script>var nada='oculto uno'</script><style>.x{content:'oculto dos'}</style>"
        ocultos += "<noscript>oculto tres</noscript><template><p>oculto cuatro</p></template>"
        ocultos += "<div hidden><div>oculto cinco</div><p>oculto seis</div><span style='display: none'>oculto siete</span>"
        ocultos += "<svg><title>oculto ocho</title></svg><p>visible al final</p><pre># una orden\n  seguida</pre>"
        cabeza = '<meta name="author" content="Equipo Inventado">'
        cabeza += '<meta property="article:published_time" content="2026-05-06T07:08:09Z">'
        self.pagina(cuerpo=html(articulo(ocultos), cabeza=cabeza))
        fuente = self.lee(PAGINA)
        texto = self.texto(fuente)
        self.assertNotIn("oculto", texto)
        self.assertNotIn("Guía de reintentos", texto)
        self.assertEqual(texto.splitlines()[0], "# Reintentos")
        self.assertIn("[§ Reintentos] visible al final\n[§ Reintentos] # una orden\n[§ Reintentos] seguida\n", texto)
        self.assertRegex(fuente, r"\Aweb-guia-de-reintentos-[0-9a-f]{6}\Z")
        ficha = {"title": "Guía de reintentos", "autor": "Equipo Inventado", "fecha": "2026-05-06"}
        self.assertEqual(self.ficha(fuente), ficha | {"consultado": hoy().isoformat(), "url": PAGINA})
        self.assertEqual(self.resumen(fuente)["tipo"], "web")

    def test_un_salto_de_linea_del_html_no_es_un_parrafo(self):
        casos = {
            "en un párrafo": ("<p>uno\ndos\n   tres</p>", ["uno dos tres"]),
            "entre elementos en línea": ("<div>\n<em>uno</em>\n<a>dos</a>\n</div>", ["uno dos"]),
            "en un elemento de lista": ("<ul>\n<li>uno\ndos</li>\n<li>tres</li>\n</ul>", ["uno dos", "tres"]),
            "en celdas": ("<table><tr><td>uno\ndos</td>\n<td>tres\ncuatro</td></tr></table>", ["uno dos | tres cuatro"]),
            "br y bloques separan": ("<p>uno<br>dos<br/>\ntres</p>\n<div>cuatro</div>cinco", "uno dos tres cuatro cinco".split()),
            "en pre no se junta": ("<pre>uno\ndos\n<b>tres\n4</b></pre>\n<p>cinco\nseis</p>", ["uno", "dos", "tres", "4", "cinco seis"]),
        }
        for caso, (cuerpo, lineas) in casos.items():
            with self.subTest(caso):
                self.assertEqual([bloque.texto for bloque in leer.de_html(html(cuerpo)).bloques], lineas)
        # Lo que `verificar.py` manda de una página de documentación no cambia.
        self.assertEqual(descarga.a_texto("<p>uno\ndos</p>"), "uno\ndos")

    # Tablas: {caso: (filas, líneas)}. Una celda es un texto, una lista de párrafos, un título o una tabla (`dict`).
    TABLAS = {
        "una fila es una línea": ([["Pieza", "Precio"], ["Filtro", "20 soles"]], ["Pieza | Precio", "Filtro | 20 soles"]),
        "una celda vacía conserva su sitio": ([["Lunes", "", "14:00"], ["", "9:00", ""]], ["Lunes | | 14:00", "| 9:00 |"]),
        "varios párrafos en una celda": ([[["Filtro", "de aire"], "20 soles"]], ["Filtro de aire | 20 soles"]),
        "una sola columna": ([[["uno", "dos"]], ["tres"]], ["uno", "dos", "tres"]),
        "una sola celda con texto por fila": ([["", ["uno", "dos"]], ["tres", ""]], ["uno", "dos", "tres"]),
        "una tabla dentro de otra": (
            [["antes", {"filas": [["Filtro", "20 soles"], ["Aceite", "30 soles"]]}], ["Bujía", "9 soles"]],
            ["antes", "Filtro | 20 soles", "Aceite | 30 soles", "Bujía | 9 soles"],
        ),
        "una maquetación con una tabla dentro": (
            [[["antes", {"filas": [["Filtro", "20 soles"]]}, "después"]]],
            ["antes", "Filtro | 20 soles", "después"],
        ),
    }

    def en_word(self, celda):
        if isinstance(celda, dict):
            return tabla(*[[self.en_word(una) for una in fila] for fila in celda["filas"]])
        return "".join(map(self.en_word, celda)) if isinstance(celda, list) else parrafo(celda)

    def en_html(self, celda):
        if isinstance(celda, dict):
            filas = ("".join(f"<td>{self.en_html(una)}</td>" for una in fila) for fila in celda["filas"])
            return f"<table><tbody>{''.join(f'<tr>{fila}</tr>' for fila in filas)}</tbody></table>"
        return "".join(map(self.en_html, celda)) if isinstance(celda, list) else f"<p>{celda}</p>"

    def test_una_fila_de_tabla_es_una_linea(self):
        for n, (caso, (filas, lineas)) in enumerate(self.TABLAS.items()):
            esperado = [f"[§ Horarios] {linea}" for linea in lineas] + ["[§ Horarios] fin"]
            with self.subTest(caso, en="word"):
                cuerpo = parrafo("Horarios", "Ttulo1") + self.en_word({"filas": filas}) + parrafo("fin")
                fuente = self.lee(self.archivo(f"tabla-{n}.docx", docx(cuerpo)))
                self.assertEqual(self.texto(fuente).splitlines()[1:], esperado)
            with self.subTest(caso, en="html"):
                cuerpo = "<h1>Horarios</h1>" + self.en_html({"filas": filas}) + "<p>fin</p>"
                fuente = self.lee(self.archivo(f"tabla-{n}.html", html(cuerpo)))
                self.assertEqual(self.texto(fuente).splitlines()[1:], esperado)

    def test_una_tabla_html_mal_cerrada_no_pierde_ni_repite_texto(self):
        casos = {
            "sin cerrar celdas ni filas": ("<table><tr><td>a<td>b<tr><td>c<td>d</table><p>fin", ["a | b", "c | d", "fin"]),
            "con leyenda y cabecera": (
                "<table><caption>Precios</caption><thead><tr><th>a</th><th>b</th></tr></thead></table>",
                ["Precios", "a | b"],
            ),
            "sin cerrar la tabla": ("<table><tr><td>a</td><td>b</td></tr><tr><td>c</td></tr>", ["a | b", "c"]),
            "un cierre de más": ("</table><p>a</p></td></tr></table><p>b</p>", ["a", "b"]),
            "una celda oculta": ("<table><tr><td>a</td><td hidden>no</td><td>b</td></tr></table>", ["a | b"]),
            "una tabla oculta": ("<div hidden><table><tr><td>no</td></tr></table></div><p>a</p>", ["a"]),
            "un título en una celda": (
                "<table><tr><td>menú</td><td><h2>Dos</h2><p>x</p><p>y</p></td></tr></table>",
                ["menú", "## Dos", "x", "y"],
            ),
        }
        for n, (caso, (cuerpo, lineas)) in enumerate(casos.items()):
            with self.subTest(caso):
                fuente = self.lee(self.archivo(f"rota-{n}.html", html(cuerpo)))
                leidas = [re.sub(r"^\[[^\]]*\] ", "", linea) for linea in self.texto(fuente).splitlines()]
                self.assertEqual(leidas, lineas)

    def test_miles_de_tablas_anidadas_no_atascan(self):
        hondo = 20_000
        cuerpo = "<table><tr><td>" * hondo + "<p>a</p>" * hondo + "</td></tr></table>" * hondo
        inicio = time.monotonic()
        self.assertEqual([bloque.texto for bloque in leer.de_html(html(cuerpo)).bloques if bloque.texto], ["a"] * hondo)
        self.assertLess(time.monotonic() - inicio, 10)

    def test_una_direccion_puede_traer_un_pdf_o_markdown_y_sin_datos_el_autor_es_el_sitio(self):
        self.pagina("https://docs.example.com/guia.pdf", pdf([[RELLENO]]), "application/pdf")
        self.pagina("https://docs.example.com/notas.md", f"# Notas\n\n{(RELLENO + ' ') * 4}\n", "text/plain")
        for url, tipo, nombre in (("https://docs.example.com/guia.pdf", "pdf", "guia"),
                                  ("https://docs.example.com/notas.md", "markdown", "notas")):
            with self.subTest(tipo):
                fuente = self.lee(url)
                self.assertRegex(fuente, rf"\Aweb-{nombre}-[0-9a-f]{{6}}\Z")
                self.assertEqual(self.resumen(fuente)["tipo"], tipo)
                self.assertEqual((self.ficha(fuente)["autor"], self.ficha(fuente)["url"]), ("docs.example.com", url))

    def test_el_nombre_se_recorta_y_siempre_pasa_de_once(self):
        for nombre, patron in (("a" * 30 + " " + "b" * 30, r"doc-a{30}-b{9}-"), ("¡!", r"doc-documento-"), ("a", r"doc-a-")):
            with self.subTest(nombre):
                fuente = self.lee(self.archivo(f"{nombre}.txt", f"{nombre} {RELLENO}\n"))
                self.assertRegex(fuente, rf"\A{patron}[0-9a-f]{{6}}\Z")
                self.assertGreater(len(fuente), 11)

    def test_leer_otra_vez_lo_mismo_no_repite_el_trabajo(self):
        archivo = self.archivo("acta.txt", f"{RELLENO}\n")
        self.pagina()
        for fuente_original in (archivo, PAGINA):
            with self.subTest(fuente_original):
                fuente = self.lee(fuente_original)
                primera, antes = self.salida, len(self.pedidas())
                (self.datos / "trabajo" / fuente / "texto.md").write_text("intacto\n", encoding="utf-8")
                self.assertEqual(self.lee(f"{fuente_original}#otra" if fuente_original == PAGINA else archivo), fuente)
                self.assertEqual(self.salida, primera)
                self.assertEqual((self.texto(fuente), len(self.pedidas())), ("intacto\n", antes))
        # Sin el último archivo, la lectura no terminó.
        fuente = self.lee(archivo)
        (self.datos / "trabajo" / fuente / "documento.json").unlink()
        self.lee(archivo)
        self.assertNotEqual(self.texto(fuente), "intacto\n")


REPO = "https://github.com/taller-inventado/guia-de-esperas"
SITIO_GITHUB = '<meta property="og:site_name" content="GitHub">'
DE_UN_REPO = "Taller-Inventado/guia-de-esperas · GitHub"


class AutorDeGitHub(Leer):
    def autor(self, url, titulo, cabeza=SITIO_GITHUB, redirige=None):
        """El `autor` de la ficha de esa página, o None si va sin él."""
        self.pagina(url, html(articulo(), titulo=titulo, cabeza=cabeza), redirige=redirige)
        return self.ficha(self.lee(url)).get("autor")

    def test_en_la_portada_y_en_los_archivos_es_el_dueno_como_lo_escribe_el_titulo(self):
        casos = {
            "portada": (REPO, "GitHub - Taller-Inventado/guia-de-esperas: una guía inventada"),
            "blob": (f"{REPO}/blob/main/LEEME.md", f"guia-de-esperas/LEEME.md at main · {DE_UN_REPO}"),
            "tree": (f"{REPO}/tree/main/docs", f"guia-de-esperas/docs at main · {DE_UN_REPO}"),
            "wiki": (f"{REPO}/wiki/Inicio", "Inicio · Taller-Inventado/guia-de-esperas Wiki · GitHub"),
            "releases": (f"{REPO}/releases/tag/v1", f"Primera versión · {DE_UN_REPO}"),
        }
        for caso, (url, titulo) in casos.items():
            with self.subTest(caso):
                self.assertEqual(self.autor(url, titulo), "Taller-Inventado")

    def test_en_lo_que_escribio_otra_persona_no_hay_autor(self):
        for seccion in ("issues/5", "pull/6", "discussions/7", "issues"):
            with self.subTest(seccion):
                self.assertIsNone(self.autor(f"{REPO}/{seccion}", f"Una duda · {DE_UN_REPO}"))

    def test_una_pagina_de_github_que_no_es_de_un_repo_sigue_con_el_sitio(self):
        url = "https://github.com/features/copilot"
        self.assertEqual(self.autor(url, "GitHub Copilot · Tu ayudante inventado"), "GitHub")

    def test_otro_sitio_y_un_host_que_solo_se_parece_siguen_igual(self):
        for host in ("foro.example.com", "github.com.example.com"):
            with self.subTest(host):
                url = f"https://{host}/taller-inventado/guia-de-esperas/issues/5"
                self.assertEqual(self.autor(url, f"Una duda · {DE_UN_REPO}"), "GitHub")

    def test_una_pagina_firmada_conserva_su_firma(self):
        cabeza = SITIO_GITHUB + '<meta name="author" content="Ana Inventada">'
        self.assertEqual(self.autor(f"{REPO}/issues/5", f"Una duda · {DE_UN_REPO}", cabeza), "Ana Inventada")

    def test_manda_la_direccion_final(self):
        url, final = "https://example.com/corto", f"{REPO}/blob/main/LEEME.md"
        titulo = f"LEEME.md at main · {DE_UN_REPO}"
        self.pagina(final, html(articulo(), titulo=titulo, cabeza=SITIO_GITHUB))
        self.assertEqual(self.autor(url, titulo, redirige=final), "Taller-Inventado")


class NoSeLee(Leer):
    def se_niega(self, fuente, motivo, codigo=2):
        resultado = self.leer_fuente(fuente)
        self.assertEqual(resultado.returncode, codigo, resultado.stdout + resultado.stderr)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("reservada", resultado.stderr)
        self.nada_guardado()

    def test_escaneado_cifrado_roto_vacio_o_de_otro_tipo(self):
        casos = {
            "escaneado.pdf": (pdf([[RELLENO], ["12"], []]), "solo 1 de 3 páginas tienen texto"),
            "sin-paginas.pdf": (pdf([]), "roto"),
            "cifrado.pdf": (pdf([[RELLENO]], cifrado=True), "cifrado"),
            "roto.pdf": (b"%PDF-1.7 roto", "roto"),
            "vacio.pdf": (b"", "vacío"),
            "vacio.txt": (b" \n\n", "vacío"),
            "vacio.docx": (docx(""), "vacío"),
            "roto.docx": (b"PK\x03\x04 roto", "roto"),
            "cifrado.docx": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(64), "cifrado"),
            "otro-zip.docx": (docx("", otros={"word/document.xml": "<a>"}), "roto"),
            "imagen.png": (b"\x89PNG\r\n", "de ese tipo no se lee"),
            "latin.txt": ("camión".encode("latin-1"), "no es texto UTF-8"),
            "binario.txt": (b"a\x00b", "no es texto"),
        }
        for nombre, (contenido, motivo) in casos.items():
            with self.subTest(nombre):
                self.se_niega(self.archivo(nombre, contenido), motivo)

    def test_lo_que_no_existe_o_no_se_puede_bajar(self):
        self.pagina("https://docs.example.com/vacia", html("<div id=app></div>"))
        # Las barras de una tabla no son palabras.
        self.pagina("https://docs.example.com/corta", html(f"<table><tr><td>uno</td><td>{'a ' * 48}</td></tr></table>"))
        self.pagina("https://docs.example.com/foto", b"\x89PNG", "image/png")
        self.pagina("https://docs.example.com/rara", "camión ".encode("latin-1") * 40, "text/plain")
        casos = (
            (self.originales / "no-esta.pdf", "no es un archivo", 1),
            (self.originales, "de ese tipo no se lee", 2),
            ("http://docs.example.com/a", "solo se baja por https", 2),
            ("https://docs.example.com/no-hay", "no se pudo bajar", 1),
            ("https://docs.example.com/vacia", "casi vacía: 0 palabras", 2),
            ("https://docs.example.com/corta", "casi vacía: 49 palabras", 2),
            ("https://docs.example.com/no-hay?sig=reservada", "docs.example.com", 1),
            ("https://docs.example.com/foto", "de ese tipo no se lee", 2),
            ("https://docs.example.com/rara", "no se puede leer el texto", 2),
        )
        for fuente, motivo, codigo in casos:
            with self.subTest(str(fuente)):
                self.se_niega(fuente, motivo, codigo)

    def test_un_archivo_del_equipo_no_tiene_minimo_de_palabras(self):
        self.lee(self.archivo("corta.html", html("<p>dos palabras</p>")))

    def test_sin_la_biblioteca_de_pdf_no_dice_que_el_pdf_este_roto(self):
        (self.repo / "scripts" / "pypdfium2.py").write_text("raise ImportError\n", encoding="utf-8")
        self.se_niega(self.archivo("bueno.pdf", pdf([[RELLENO]])), "falta la biblioteca pypdfium2", 1)

    def biblioteca(self, codigo):
        """Una `pypdfium2` de mentira, que se carga en el proceso que abre el PDF."""
        (self.repo / "scripts" / "pypdfium2.py").write_text(codigo, encoding="utf-8")

    def test_un_tope_de_memoria_menor_no_impide_leer(self):
        self.memoria = leer.TOPE_MEMORIA_PDF // 2
        self.assertIn(RELLENO, self.texto(self.lee(self.archivo("bueno.pdf", pdf([[RELLENO]])))))

    def test_sin_poder_acotar_la_memoria_no_se_abre_el_pdf(self):
        abierto = self.base / "abierto"
        for error in ("ValueError", "OSError"):
            with self.subTest(error):
                self.biblioteca(f"""import resource
from pathlib import Path
def falla(*_):
    raise {error}("reservada")
def PdfDocument(ruta):
    Path({str(abierto)!r}).touch()
    raise SystemExit(5)
resource.setrlimit = falla
""")
                self.se_niega(self.archivo("bueno.pdf", pdf([[RELLENO]])), "no se pudo acotar la memoria", 1)
                self.assertFalse(abierto.exists())

    def test_el_pdf_se_abre_con_la_memoria_acotada(self):
        medida = self.base / "medida.json"
        self.biblioteca(f"""import json, resource
def PdfDocument(ruta):
    try:
        bytearray({leer.TOPE_MEMORIA_PDF})
        cabe = True
    except MemoryError:
        cabe = False
    with open({str(medida)!r}, "w") as salida:
        json.dump([*resource.getrlimit(resource.RLIMIT_AS), cabe], salida)
    raise SystemExit(5)
""")
        for previo in (None, leer.TOPE_MEMORIA_PDF // 2):
            with self.subTest(previo):
                self.memoria, tope = previo, previo or leer.TOPE_MEMORIA_PDF
                self.leer_fuente(self.archivo("bueno.pdf", pdf([[RELLENO]])))
                self.assertEqual(json.loads(medida.read_text()), [tope, tope, False])

    def test_cada_limite(self):
        enorme = self.originales / "enorme.txt"
        with enorme.open("wb") as archivo:
            archivo.truncate(leer.TOPE_ARCHIVO + 1)
        bomba = docx("", otros={"word/media/relleno.bin": bytes(leer.TOPE_DESCOMPRIMIDO)})
        entidad = '<!DOCTYPE w:document [<!ENTITY fuera SYSTEM "file:///etc/hostname">]>'
        casos = {
            "enorme.txt": (None, "pesa más de 50 MB"),
            "largo.pdf": (pdf([[]] * (leer.TOPE_PAGINAS + 1)), "más de 1.000 páginas"),
            "bomba.docx": (bomba, "descomprimido"),
            "entidad.docx": (docx(parrafo("hola"), prologo=entidad), "DTD"),
        }
        for nombre, (contenido, motivo) in casos.items():
            with self.subTest(nombre):
                self.se_niega(enorme if contenido is None else self.archivo(nombre, contenido), motivo)
        self.pagina(cuerpo=html("<p>" + "a " * 3_000_000 + "</p>"))
        self.se_niega(PAGINA, "pesa más de 5 MB")

    def test_un_pdf_que_tarda_se_corta(self):
        with tempfile.TemporaryDirectory() as datos, mock.patch.dict(os.environ, {"APRENDER_DIR": datos}):
            with mock.patch.object(leer, "TIEMPO_PDF", 0.01), self.assertRaises(extraer.Fallo) as fallo:
                leer.de_pdf(pdf([[RELLENO]]))
            self.assertEqual(fallo.exception.codigo, 2)
            self.assertIn("tardó demasiado", str(fallo.exception))
            self.assertEqual(os.listdir(datos), [])


class Destinos(Leer):
    def test_un_archivo_del_equipo_es_siempre_privado(self):
        fuente = self.lee(self.archivo("folleto.txt", f"{RELLENO}\n"))
        self.assertEqual(self.decidido(fuente), "privado")

    def test_una_pagina_publica_sin_nada_privado_es_publica(self):
        self.pagina("https://docs.example.com/vieja?hl=es&view=net-8.0#apartado-2", "", redirige=PAGINA)
        self.pagina()
        fuente = self.lee("https://docs.example.com/vieja?hl=es&view=net-8.0#apartado-2")
        self.assertEqual(self.decidido(fuente), "publico")
        self.assertEqual(self.ficha(fuente)["url"], PAGINA)
        self.assertIn("destino: publico", self.salida)
        self.assertIn(f"destino {fuente} privado", self.salida)

    def test_la_documentacion_oficial_de_una_nube_no_es_nube(self):
        oficial = """developers.notion.com/reference/intro docs.perplexity.ai docs.perplexity.ai/guides developer.box.com/guides
            support.box.com/hc/en-us help.dropbox.com/share www.dropbox.com/developers/documentation dropbox.com/developers
            airtable.com/developers/web/api support.airtable.com/docs support.loom.com/hc help.typeform.com/hc
            www.typeform.com/developers/get-started help.evernote.com/hc coda.io/developers/apis/v1 help.coda.io/en
            docs.pcloud.com/methods mega.io/developers""".split()
        ajenas = """docs.google.com/x airtable.com/developersx www.dropbox.com/developers/../s/x
            www.dropbox.com/developers/%2e%2e/s/x dropbox.com/s/developers help.notion.site/x docs.notion.site
            ana.typeform.com/developers equipo.box.com/developers x.docs.perplexity.ai""".split()
        with mock.patch.object(descarga, "es_red_publica", return_value=True):
            for direccion in oficial:
                with self.subTest(direccion):
                    self.assertIsNone(descarga.motivo_de_direccion(f"https://{direccion}"))
            for direccion in ajenas:
                with self.subTest(direccion):
                    self.assertIn("nube compartida", descarga.motivo_de_direccion(f"https://{direccion}") or "")
            for resto, motivo in (("?sig=x", "firma"), ("p/a1b2c3d4e5f6a7b8", "un código")):
                with self.subTest(resto):
                    self.assertIn(motivo, descarga.motivo_de_direccion(f"https://docs.perplexity.ai/{resto}") or "")
        with mock.patch.object(descarga, "es_red_publica", return_value=False), self.subTest("red"):
            self.assertIn("red no pública", descarga.motivo_de_direccion("https://docs.perplexity.ai/x") or "")
        with self.subTest("un servidor que solo empieza igual"):
            self.assertFalse(descarga.es_documentacion("docs.perplexity.ai.example.com", "x"))
            self.assertTrue(descarga.es_documentacion("docs.perplexity.ai", "x"))

    def test_que_direcciones_son_de_quien_tenga_el_enlace(self):
        uuid = "0f8fad5b-d9cb-469f-a165-70867728950e"
        commit = "9fceb02d0ae598e95dc970b74767f19372d61af8"
        nube = """box.com/s/x app.box.com/s/x mega.nz/x mega.io/x u.pcloud.com/x gist.github.com/ana/x sites.google.com/view/x
            chatgpt.com/share/x chat.openai.com/share/x claude.ai/share/x gemini.google.com/share/x www.perplexity.ai/search/x
            airtable.com/x equipo.atlassian.net/wiki/x coda.io/d/x www.evernote.com/x www.loom.com/share/x ana.typeform.com/to/x
            www.canva.com/design/x www.figma.com/file/x www.figma.com/design/x figma.com/proto/x figma.com/board/x
            figma.com/slides/x miro.com/app/board/x trello.com/b/x trello.com/c/x www.notion.com/x notion.com
            www.canva.com/%64esign/x www.canva.com//design/x www.canva.com/a/../design/x www.canva.com/Design/x
            www.notion.com/help/../x www.notion.com/helpless notion.so/help equipo.notion.com/help
            docsend.com/view/x forms.office.com/r/x forms.microsoft.com/r/x forms.cloud.microsoft/r/x slack-files.com/x
            zoom.us/rec/share/x us02web.zoom.us/rec/play/x pastebin.com/x hackmd.io/x""".split()
        codigo = [f"docs.example.com/{ruta}" for ruta in (
            uuid, uuid.upper(), f"ver/informe-{uuid}/hoja", "p/a1b2c3d4e5f6a7b8", "p/informe_a1b2c3d4e5f6a7b8.html",
            "p/informe%2Da1b2c3d4e5f6a7b8", f"ana/repo/commit/{commit}",
        )]
        codigo += [f"github.com/ana/repo/blob/{commit}a/x", "github.com/ana/repo/a1b2c3d4e5f6a7b8"]
        publicas = f"""docs.example.com/como-crear-agentes-en-2026 docs.example.com/p/a1b2c3d4e5f6a7b docs.example.com
            docs.example.com/internacionalizacion docs.example.com/1234567890123456 docs.example.com/v1.2.3/api_v2~3
            github.com/ana/repo/commit/{commit} github.com/ana/repo/blob/{commit}/LEEME.md
            raw.githubusercontent.com/ana/repo/{commit}/LEEME.md www.notion.com/help
            www.notion.com/help/guides notion.com/integrations
            www.canva.com/help/design www.canva.com/designers www.figma.com/blog/file help.figma.com/hc/es miro.com/apps
            trello.com/guide zoom.us/recursos support.zoom.us/hc www.box.company.example/x github.com/ana/repo""".split()
        casos = [(nube, "nube compartida"), (codigo, "un código"), (publicas, None)]
        with mock.patch.object(descarga, "es_red_publica", return_value=True):
            for direcciones, motivo in casos:
                for direccion in direcciones:
                    with self.subTest(direccion):
                        hallado = descarga.motivo_de_direccion(f"https://{direccion}")
                        self.assertIsNone(hallado) if motivo is None else self.assertIn(motivo, hallado or "")

    def test_por_duda_es_privada(self):
        opaco = "4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c"
        direcciones = {
            "https://drive.google.com/file/d/abc/view": "nube compartida",
            "https://docs.google.com/document/d/abc": "nube compartida",
            "https://empresa.sharepoint.com/sites/x": "nube compartida",
            "https://www.dropbox.com/s/abc/x.txt": "nube compartida",
            "https://equipo.notion.site/pagina": "nube compartida",
            # `urllib` se conecta a docs.google.com escrito de cualquiera de estas formas.
            "https://docs%2Egoogle%2Ecom/a": "nube compartida",
            "https://docs\u3002google\uff0ecom/a": "nube compartida",
            "https://ana@docs.example.com/a": "usuario",
            "https://docs.example.com/a?access_token=abc": "firma o clave",
            "https://docs.example.com/a?X-Amz-Signature=abc": "firma o clave",
            "https://docs.example.com/a#key=abc": "firma o clave",
            f"https://docs.example.com/a?v={opaco}": "firma o clave",
            "https://intranet.example.com/a": "red no pública",
            "https://local.example.com/a": "red no pública",
            "https://fantasma.example.com/a": "red no pública",
        }
        self.dns = {"intranet.example.com": "10.0.0.7", "local.example.com": "127.0.0.1", "fantasma.example.com": None}
        saltos = {
            "https://docs.example.com/salta-dentro": "https://intranet.example.com/dentro",
            "https://docs.example.com/salta-nube": "https://docs.google.com/x",
            "https://docs.example.com/salta-firmada": "https://docs.example.com/b?sig=abc",
        }
        for destino in saltos.values():
            self.pagina(destino, "", redirige=f"{PAGINA}-final")
        for origen, destino in saltos.items():
            self.pagina(origen, "", redirige=destino)
            direcciones[origen] = ""
        self.pagina(f"{PAGINA}-final")
        for url, motivo in direcciones.items():
            with self.subTest(url):
                if url not in saltos:
                    self.pagina(url)
                fuente = self.lee(url)
                self.assertEqual(self.decidido(fuente), "privado")
                self.assertIn(motivo, self.salida)

    def test_un_texto_con_algo_de_la_lista_o_una_clave_es_privado(self):
        clave = "AKIA" + "ABCDEFGHIJKLMNOP"
        nombre, apellido = PRIVADA.split()
        casos = {
            "lista": (html(articulo(f"<p>El {PRIVADA} llega.</p>")), "lista privada"),
            "partida": (html(articulo(f"<p>El {nombre}</p><h2>Otro</h2><p>{apellido} llega.</p>")), "lista privada"),
            "en-dos-celdas": (html(articulo(f"<table><tr><td>{nombre}</td><td>{apellido}</td></tr></table>")), "lista privada"),
            "con-celda-vacia": (html(articulo(f"<table><tr><td>{nombre}<td><td>{apellido}</table>")), "lista privada"),
            "en-el-titulo": (html(articulo(), titulo=f"Guía de {PRIVADA}"), "lista privada"),
            "partida-por-un-salto": (html(articulo(f"<p>El {nombre}\n{apellido} llega.</p>")), "lista privada"),
            "partida-en-un-pre": (html(articulo(f"<pre>El {nombre}\n{apellido} llega.</pre>")), "lista privada"),
            "clave": (html(articulo(f"<p>{clave}</p>")), "una clave"),
        }
        for nombre_caso, (cuerpo, motivo) in casos.items():
            with self.subTest(nombre_caso):
                self.pagina(f"{PAGINA}/{nombre_caso}", cuerpo)
                fuente = self.lee(f"{PAGINA}/{nombre_caso}")
                self.assertEqual(self.decidido(fuente), "privado")
                self.assertIn(motivo, self.salida)
                self.assertNotIn(clave, self.salida)

    def test_sin_la_lista_no_se_puede_decidir_y_es_privada(self):
        (self.datos / "privadas.txt").unlink()
        self.pagina()
        self.assertEqual(self.decidido(self.lee(PAGINA)), "privado")

    def test_el_destino_que_ya_habia_no_se_cambia(self):
        self.pagina()
        archivo = self.archivo("acta.txt", f"{RELLENO}\n")
        for original, puesto in ((PAGINA, "privado"), (archivo, "publico")):
            with self.subTest(puesto):
                fuente = self.lee(original)
                self.destino(fuente, f"{puesto}\n")
                (self.datos / "trabajo" / fuente / "documento.json").unlink()
                self.assertEqual(self.lee(original), fuente)
                self.assertEqual(self.decidido(fuente), puesto)
                self.assertIn(f"destino: {puesto}", self.salida)
        self.assertIn("ya estaba decidido", self.salida)

    def test_una_pagina_privada_sigue_privada_aunque_cambie_de_titulo(self):
        self.pagina()
        primera = self.lee(PAGINA)
        self.destino(primera)
        __import__("shutil").rmtree(self.datos / "trabajo" / primera)
        self.pagina(cuerpo=html(articulo(), titulo="Otro nombre"))
        segunda = self.lee(PAGINA)
        self.assertNotEqual(segunda, primera)
        self.assertEqual(self.decidido(segunda), "privado")

    def test_el_destino_se_escribe_antes_que_el_texto(self):
        archivo = self.archivo("acta.txt", f"{RELLENO}\n")
        fuente = self.lee(archivo)
        carpeta = self.datos / "trabajo" / fuente
        (self.datos / "destinos" / fuente).unlink()
        for nombre in ("documento.json", "texto.md"):
            (carpeta / nombre).unlink()
        (carpeta / "texto.md").mkdir()  # el texto no se puede escribir
        self.assertEqual(self.leer_fuente(archivo).returncode, 1)
        self.assertEqual(self.decidido(fuente), "privado")
        self.assertFalse((carpeta / "documento.json").exists())


class CambiarDestino(Leer):
    """`cerebro.py destino`: decirlo, cambiarlo y negarse a hacer público lo que no puede serlo."""

    def fuente(self, nombre="doc-acta-1a2b3c", texto=f"[p. 1] {RELLENO}\n", ficha=None):
        carpeta = self.datos / "trabajo" / nombre
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "texto.md").write_text(texto, encoding="utf-8")
        (carpeta / "ficha.json").write_text(json.dumps(ficha or {"title": "Acta"}), encoding="utf-8")
        return nombre

    def cambia(self, *args):
        resultado = self.cerebro("destino", *args)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout

    def se_niega(self, motivo, *args):
        resultado = self.cerebro("destino", *args)
        self.assertEqual(resultado.returncode, 1, resultado.stdout)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        return resultado.stderr

    def test_lo_dice_y_lo_cambia(self):
        fuente = self.fuente()
        self.assertEqual(self.cambia(fuente), "privado\n")
        for destino in ("publico", "privado"):
            with self.subTest(destino):
                self.assertIn(destino, self.cambia(fuente, destino))
                self.assertEqual((self.decidido(fuente), self.cambia(fuente)), (destino, f"{destino}\n"))
        self.assertEqual(self.cambia("vid-Ejemplo"), "publico\n")
        # Borrado lo extraído, la fuente sigue existiendo por su destino.
        __import__("shutil").rmtree(self.datos / "trabajo" / fuente)
        self.assertEqual(self.cambia(fuente), "privado\n")

    def test_un_id_que_no_existe_se_rechaza(self):
        for fuente in ("doc-no-existe-000000", "..", "a/b", ""):
            with self.subTest(fuente):
                self.se_niega("no hay ninguna fuente", fuente)
                self.se_niega("no hay ninguna fuente", fuente, "privado")
        self.assertFalse((self.datos / "destinos").exists())

    def test_no_se_hace_publico_algo_con_datos_privados(self):
        clave = "AKIA" + "ABCDEFGHIJKLMNOP"
        nombre, apellido = PRIVADA.split()
        casos = {
            "lista": ({"texto": f"[p. 1] El {PRIVADA} llega.\n"}, "lista privada"),
            "partida": ({"texto": f"[p. 1] El {nombre}\n## Otro\n[p. 2] {apellido} llega.\n"}, "lista privada"),
            "en-dos-celdas": ({"texto": f"[§ Turno] {nombre} | | {apellido}\n"}, "lista privada"),
            "en-dos-filas": ({"texto": f"[§ Turno] 9:00 | {nombre} |\n[§ Turno] | {apellido}\n"}, "lista privada"),
            "clave": ({"texto": f"[p. 1] {clave}\n"}, "una clave"),
            "correo": ({"texto": "[p. 1] escribir a ana@example.com\n"}, "un correo"),
            "en-la-ficha": ({"ficha": {"title": "Acta", "autor": PRIVADA}}, "lista privada"),
        }
        for caso, (cambios, motivo) in casos.items():
            with self.subTest(caso):
                fuente = self.fuente(f"doc-{caso}-1a2b3c", **cambios)
                error = self.se_niega(motivo, fuente, "publico")
                for valor in (PRIVADA, nombre, clave, "ana@"):
                    self.assertNotIn(valor, error)
                self.assertEqual(self.cambia(fuente), "privado\n")

    def test_en_un_video_el_minuto_no_parte_una_palabra_privada(self):
        nombre, apellido = PRIVADA.split()
        self.transcripcion("vid-Ejemplo", f"## Transcript\n\n[00:00] llega el {nombre}\n[00:09] {apellido} al turno\n")
        self.se_niega("lista privada", "vid-Ejemplo", "publico")

    def test_sin_texto_que_revisar_o_sin_lista_no_se_hace_publico(self):
        fuente = self.fuente()
        (self.datos / "trabajo" / fuente / "texto.md").unlink()
        self.se_niega("no hay texto", fuente, "publico")
        fuente = self.fuente()
        (self.datos / "privadas.txt").unlink()
        self.se_niega("privadas.txt", fuente, "publico")
        self.assertEqual(self.cambia(fuente), "privado\n")

    def test_avisa_de_lo_privado_que_lo_cita(self):
        fuente = self.fuente()
        self.escribir_privado("conocimientos/turno-de-noche.md", f"---\ntitle: a\n---\n\nVer [[{fuente}|p. 1]].\n")
        self.escribir_privado("borradores/otro-apunte.md", f"Ver [[{fuente}]].\n")
        self.escribir_privado("borradores/sin-relacion.md", "Nada.\n")
        salida = self.cambia(fuente, "publico")
        self.assertIn("seguirán siendo privados", salida)
        for nombre in ("privado/conocimientos/turno-de-noche.md", "privado/borradores/otro-apunte.md"):
            self.assertIn(nombre, salida)
        self.assertNotIn("sin-relacion", salida)
        self.assertNotIn("seguirán", self.cambia(fuente, "privado"))

    def test_lo_que_deja_leer_se_puede_publicar_y_volver(self):
        fuente = self.lee(self.archivo("folleto.txt", f"{RELLENO}\n"))
        self.cambia(fuente, "publico")
        self.assertIn("destino: privado", self.salida)
        self.assertEqual(self.lee(self.originales / "folleto.txt"), fuente)
        self.assertIn("destino: publico\nmotivo: ya estaba decidido", self.salida)


if __name__ == "__main__":
    unittest.main()
