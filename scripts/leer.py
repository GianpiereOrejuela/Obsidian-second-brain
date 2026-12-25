# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml", "pypdfium2>=5,<6"]
# ///
"""Convierte un documento o una página web en texto con lugares citables, en trabajo/<id>/. No lo imprime: son datos.

Sale con 0 si todo fue bien, 1 si algo falló (no está, no se pudo bajar) y 2 si no se puede leer: escaneado, cifrado, roto,
vacío o de otro tipo. Con 1 o 2 no queda ninguna lectura.
"""

import argparse
import datetime
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urldefrag, urlsplit
from xml.etree import ElementTree
from xml.parsers import expat

import cerebro
import descarga
import extraer
from extraer import Fallo
from raices import PRIVADO, PUBLICO, destino_de, ruta_de_destino

TOPE_ARCHIVO = 50_000_000  # bytes
TOPE_DESCOMPRIMIDO = 50_000_000  # bytes de un .docx
TOPE_PAGINAS = 1_000
TIEMPO_PDF = 120  # segundos
TOPE_MEMORIA_PDF = 2 * 1024**3
LETRAS_POR_PAGINA = 40  # menos es una página sin texto
LARGO_DE_NOMBRE = 40
LARGO_DE_TITULO = 200
LARGO_DE_DIRECCION = 2_000

EXTENSIONES = {".pdf": "pdf", ".docx": "word", ".md": "markdown", ".markdown": "markdown", ".txt": "texto", ".html": "web",
               ".htm": "web"}
NOMBRES_DE_TIPO = {"pdf": "PDF", "word": "Word", "markdown": "Markdown", "texto": "texto", "web": "página web"}
# Cómo sale el proceso que abre un PDF cuando no puede.
PDF_CIFRADO, PDF_ROTO, PDF_LARGO, SIN_BIBLIOTECA, SIN_LIMITE = 3, 4, 5, 6, 7
ELEMENTO_DE_LISTA = re.compile(r"\s*(?:[-*+]|\d+[.)])\s|\s*\|")
FIN_DE_FRASE = re.compile(r"[.!?:…][\"'»”)\]]*$")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# Lo que Word guarda repetido para programas antiguos: leerlo lo diría dos veces.
REPETIDO = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


class Bloque(NamedTuple):
    nivel: int  # 0 es un párrafo; de 1 a 6, un título
    texto: str
    pagina: int | None = None


class Documento(NamedTuple):
    tipo: str
    bloques: list
    titulo: str = ""
    autor: str = ""
    fecha: str = ""
    paginas: int = 0
    sitio: str = ""  # el nombre que se da una página: firma por ella solo si no la firma nadie


def ilegible(motivo):
    return Fallo(f"no se lee: {motivo}", 2)


def linea(texto):
    """Un párrafo o un título de fuera, en una línea y sin nada que no se vea."""
    texto = texto.encode(errors="ignore").decode().replace("\u00ad", "").replace("\ufffe", "")
    return extraer.limpiar(texto, None)


def parrafo(texto, pagina=None):
    return Bloque(0, linea(texto), pagina)


def fecha_de(texto):
    try:
        return datetime.date.fromisoformat(texto.strip()[:10]).isoformat()
    except ValueError:
        return ""


# Tablas


class Lectura:
    """Los bloques de un documento en orden, con cada fila de tabla en una línea.

    Una tabla es una lista de filas; una fila, de celdas; una celda, de bloques y de tablas ya cerradas, que son listas.
    Las listas no se copian al cerrar ni se recorren con recursión: miles de tablas anidadas no pueden atascar la lectura.
    """

    def __init__(self):
        self.leido, self.abiertas = [], []

    def abrir_tabla(self):
        self.abiertas.append([])

    def abrir_fila(self):
        if self.abiertas:
            self.abiertas[-1].append([])

    def abrir_celda(self):
        if self.abiertas:
            if not self.abiertas[-1]:
                self.abrir_fila()
            self.abiertas[-1][-1].append([])

    def poner(self, bloque):
        if not self.abiertas:
            self.leido.append(bloque)
            return
        if not (self.abiertas[-1] and self.abiertas[-1][-1]):  # la leyenda, o texto suelto entre filas
            self.abrir_celda()
        self.abiertas[-1][-1][-1].append(bloque)

    def cerrar_tabla(self):
        if self.abiertas and (cerrada := lineas_de_tabla(self.abiertas.pop())):
            self.poner(cerrada)

    def bloques(self):
        while self.abiertas:
            self.cerrar_tabla()
        planos, pendientes = [], self.leido[::-1]
        while pendientes:
            uno = pendientes.pop()
            if isinstance(uno, list):
                pendientes.extend(reversed(uno))
            else:
                planos.append(uno)
        return planos


def lineas_de_tabla(filas):
    # Sin dos celdas con texto en ninguna fila no hay nada que emparejar: es maquetación.
    empareja = any(sum(map(bool, fila)) > 1 for fila in filas)
    salida = []
    for fila in filas:
        dentro = [uno for celda in fila for uno in celda]
        if empareja and dentro and not any(isinstance(uno, list) or uno.nivel for uno in dentro):
            celdas = (" ".join(uno.texto for uno in celda) for celda in fila)
            dentro = [Bloque(0, " ".join(" | ".join(celdas).split()))]
        salida += dentro
    return salida


# PDF


def abrir_pdf(ruta):
    """En un proceso aparte, que se puede matar y no puede crecer sin fin: un PDF ajeno no es de fiar."""
    import resource

    try:
        import pypdfium2
    except ImportError:
        sys.exit(SIN_BIBLIOTECA)

    try:
        # Un tope duro no se puede subir: si ya hay uno menor, vale ese.
        _, duro = resource.getrlimit(resource.RLIMIT_AS)
        tope = TOPE_MEMORIA_PDF if duro == resource.RLIM_INFINITY else min(TOPE_MEMORIA_PDF, duro)
        resource.setrlimit(resource.RLIMIT_AS, (tope, tope))
    except (ValueError, OSError):
        sys.exit(SIN_LIMITE)
    try:
        pdf = pypdfium2.PdfDocument(ruta)
    except pypdfium2.PdfiumError as error:
        sys.exit(PDF_CIFRADO if "password" in str(error).lower() else PDF_ROTO)
    if len(pdf) > TOPE_PAGINAS:
        sys.exit(PDF_LARGO)
    marcadores = []
    for marcador in pdf.get_toc():
        destino = marcador.get_dest()
        if destino and (pagina := destino.get_index()) is not None:
            marcadores.append([marcador.level, marcador.get_title(), pagina])
    paginas = [pdf[n].get_textpage().get_text_range() for n in range(len(pdf))]
    json.dump({"paginas": paginas, "marcadores": marcadores, "datos": pdf.get_metadata_dict(skip_empty=True)}, sys.stdout)


def leer_pdf(datos):
    carpeta = cerebro.carpeta_de_datos()
    carpeta.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=carpeta, prefix=".pdf-") as temporal:
        ruta = Path(temporal) / "original.pdf"
        ruta.write_bytes(datos)
        comando = [sys.executable, str(Path(__file__).resolve()), "--abrir-pdf", str(ruta)]
        try:
            codigo, salida, _ = extraer.ejecutar(comando, "la lectura del PDF", TIEMPO_PDF)
        except Fallo as fallo:
            raise ilegible(str(fallo)) from fallo
    motivos = {PDF_CIFRADO: "el PDF está cifrado", PDF_LARGO: f"el PDF tiene más de {TOPE_PAGINAS:,} páginas".replace(",", ".")}
    if codigo == SIN_BIBLIOTECA:
        raise Fallo("falta la biblioteca pypdfium2, que abre los PDF: usa `uv run scripts/leer.py`, que la trae")
    if codigo == SIN_LIMITE:
        raise Fallo("no se pudo acotar la memoria del proceso que abre el PDF, y sin ese límite no se abre")
    if codigo:
        raise ilegible(motivos.get(codigo, "el PDF está roto"))
    return json.loads(salida)


def parrafos_de_pagina(texto):
    """Las líneas de una página juntas en párrafos: uno acaba en una línea corta que cierra una frase."""
    lineas = [limpia for cruda in texto.replace("\ufffe", "").split("\n") if (limpia := linea(cruda))]
    ancho = sorted(map(len, lineas))[len(lineas) // 2] if lineas else 0
    parrafos, abierto = [], []
    for una in lineas:
        abierto.append(una)
        if len(una) < 0.85 * ancho and FIN_DE_FRASE.search(una):
            parrafos.append(" ".join(abierto))
            abierto = []
    return parrafos + ([" ".join(abierto)] if abierto else [])


def de_pdf(datos):
    leido = leer_pdf(datos)
    paginas = leido["paginas"]
    con_texto = sum(sum(map(str.isalpha, pagina)) >= LETRAS_POR_PAGINA for pagina in paginas)
    if 2 * con_texto < len(paginas):
        raise ilegible(
            f"parece escaneado: solo {con_texto} de {len(paginas)} páginas tienen texto ({LETRAS_POR_PAGINA} letras o más)"
            " y no hay OCR"
        )
    titulos = {}
    for nivel, titulo, pagina in leido["marcadores"]:
        titulos.setdefault(pagina, []).append(Bloque(min(nivel + 1, 6), linea(titulo), pagina + 1))
    bloques = []
    for n, texto in enumerate(paginas):
        bloques += titulos.get(n, []) + [Bloque(0, uno, n + 1) for uno in parrafos_de_pagina(texto)]
    meta = leido["datos"]
    creado = re.match(r"D:(\d{4})(\d\d)(\d\d)", meta.get("CreationDate", ""))
    fecha = fecha_de("-".join(creado.groups())) if creado else ""
    return Documento("pdf", bloques, meta.get("Title", ""), meta.get("Author", ""), fecha, len(paginas))


# Word


def xml(datos):
    """El árbol de una parte del .docx. Word no declara DTD: una que la traiga puede definir entidades."""

    def prohibir(*_):
        raise ilegible("el .docx declara una DTD")

    vigia = expat.ParserCreate()
    vigia.StartDoctypeDeclHandler = prohibir
    vigia.Parse(datos, True)
    return ElementTree.fromstring(datos)


def recorrer(elemento):
    """El elemento y lo que lleva dentro, en orden de lectura."""
    pendientes = [elemento]
    while pendientes:
        actual = pendientes.pop()
        if actual.tag != REPETIDO:
            yield actual
            pendientes.extend(reversed(actual))


def valor_de(elemento, nombre):
    hijo = elemento.find(f"{W}{nombre}") if elemento is not None else None
    return "" if hijo is None else hijo.get(f"{W}val", "")


def nivel_de_esquema(propiedades):
    """El nivel de título de unas propiedades de párrafo: 0 es cuerpo y None, que no dicen nada."""
    valor = valor_de(propiedades, "outlineLvl")
    if not valor.isdecimal():
        return None
    return min(int(valor) + 1, 6) if int(valor) < 9 else 0


def nivel_de_estilo(estilos, nombre):
    vistos = set()
    while nombre in estilos and nombre not in vistos:
        vistos.add(nombre)
        estilo = estilos[nombre]
        visible = valor_de(estilo, "name").lower()
        if titulo := re.fullmatch(r"heading ([1-9])", visible):
            return min(int(titulo[1]), 6)
        if visible == "title":
            return 1
        if (nivel := nivel_de_esquema(estilo.find(f"{W}pPr"))) is not None:
            return nivel
        nombre = valor_de(estilo, "basedOn")
    return 0


def bloque_de_word(parrafo_xml, estilos):
    propiedades = parrafo_xml.find(f"{W}pPr")
    nivel = nivel_de_esquema(propiedades)
    if nivel is None:
        nivel = nivel_de_estilo(estilos, valor_de(propiedades, "pStyle"))
    huecos = {f"{W}tab", f"{W}br", f"{W}cr"}
    texto = "".join(
        hijo.text or "" if hijo.tag == f"{W}t" else " " if hijo.tag in huecos else "" for hijo in recorrer(parrafo_xml)
    )
    return Bloque(nivel, linea(texto))


def bloques_de_word(documento, estilos):
    lectura, pendientes = Lectura(), [documento]
    while pendientes:
        actual = pendientes.pop()
        if actual is None:  # lo que quedó puesto detrás de una tabla
            lectura.cerrar_tabla()
        elif actual.tag == f"{W}p":
            if (bloque := bloque_de_word(actual, estilos)).texto:
                lectura.poner(bloque)
        elif actual.tag != REPETIDO:
            if actual.tag == f"{W}tbl":
                lectura.abrir_tabla()
                pendientes.append(None)
            elif actual.tag == f"{W}tr":
                lectura.abrir_fila()
            elif actual.tag == f"{W}tc":
                lectura.abrir_celda()
            pendientes.extend(reversed(actual))
    return lectura.bloques()


def partes_de_word(datos):
    """{nombre: árbol} de lo que se lee de un .docx."""
    if datos.startswith(b"\xd0\xcf\x11\xe0"):
        raise ilegible("está cifrado, o es un .doc antiguo")
    with zipfile.ZipFile(io.BytesIO(datos)) as archivo:
        entradas = archivo.infolist()
        if any(entrada.flag_bits & 1 for entrada in entradas):
            raise ilegible("está cifrado")
        # Lo que declara cada entrada es también lo más que `zipfile` llega a sacar de ella.
        if sum(entrada.file_size for entrada in entradas) > TOPE_DESCOMPRIMIDO:
            raise ilegible(f"el .docx ya descomprimido pasa de {TOPE_DESCOMPRIMIDO // 10**6} MB")
        nombres = {entrada.filename for entrada in entradas}
        if "word/document.xml" not in nombres:
            raise ilegible("de ese tipo no se lee: no es un documento de Word")
        buscadas = ("word/document.xml", "word/styles.xml", "docProps/core.xml")
        return {nombre: xml(archivo.read(nombre)) for nombre in buscadas if nombre in nombres}


def de_word(datos):
    try:
        partes = partes_de_word(datos)
    except (zipfile.BadZipFile, ElementTree.ParseError, expat.ExpatError, ValueError, LookupError, EOFError,
            NotImplementedError, OSError, RuntimeError) as error:
        raise ilegible(f"el .docx está roto ({type(error).__name__})") from error
    estilos = partes.get("word/styles.xml")
    estilos = {} if estilos is None else {estilo.get(f"{W}styleId"): estilo for estilo in estilos.iter(f"{W}style")}
    bloques = bloques_de_word(partes["word/document.xml"], estilos)
    meta = {hijo.tag.rpartition("}")[2]: hijo.text or "" for hijo in partes.get("docProps/core.xml", [])}
    fecha = fecha_de(meta.get("created", ""))
    return Documento("word", bloques, meta.get("title", ""), meta.get("creator", ""), fecha)


# Markdown y texto


def de_markdown(texto):
    bloques, abierto, valla = [], [], ""

    def cerrar():
        if abierto:
            bloques.append(parrafo(" ".join(abierto)))
            abierto.clear()

    for cruda in texto.split("\n"):
        marca = descarga.VALLA.match(cruda)
        if valla:
            if marca and marca[1].startswith(valla) and not marca[2].strip():
                valla = ""
                cerrar()
            else:
                abierto.append(cruda)
        elif marca and not (marca[1][0] == "`" and "`" in marca[2]):
            cerrar()
            valla = marca[1]
        elif titulo := descarga.TITULO.match(cruda):
            cerrar()
            bloques.append(Bloque(len(titulo[1]), linea(re.sub(r"[ \t]+#+[ \t]*$", "", titulo[2]))))
        else:
            if not cruda.strip() or ELEMENTO_DE_LISTA.match(cruda):
                cerrar()
            if cruda.strip():
                abierto.append(cruda)
    cerrar()
    primero = next((bloque.texto for bloque in bloques if bloque.nivel == 1), "")
    return Documento("markdown", bloques, primero)


def de_texto(texto):
    return Documento("texto", [parrafo(trozo) for trozo in re.split(r"\n[ \t]*\n", texto)])


# Páginas


class Visible(descarga.Texto):
    """Como `Texto`, pero solo con lo que se ve, los títulos marcados aparte y los datos de la cabecera a mano."""

    # Con un carácter que el texto no trae: así una línea de `<pre>` que empiece por «#» no parece un título.
    TITULOS = {f"h{nivel}": f"\x01{nivel}" for nivel in range(1, 7)}
    PRE = ""
    # Lo que `de_html` hace con cada marca de tabla, que va sola en su línea detrás de un \x02.
    TABLAS = {"table": Lectura.abrir_tabla, "tr": Lectura.abrir_fila, "td": Lectura.abrir_celda, "th": Lectura.abrir_celda,
              "/table": Lectura.cerrar_tabla}
    NO_SE_VE = frozenset("head title script style noscript template svg iframe".split())
    SIN_CIERRE = frozenset("area base br col embed hr img input link meta source track wbr".split())
    ESTILO_OCULTO = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)

    def __init__(self):
        super().__init__(titulos=True)
        self.dentro, self.cuantas = [], Counter()  # lo abierto desde la primera etiqueta que no se ve
        self.titulo, self.en_titulo_de_pagina, self.metas = "", False, {}

    def handle_starttag(self, tag, attrs):
        atributos = {nombre: valor or "" for nombre, valor in attrs}
        if tag == "meta":
            nombre = atributos.get("property") or atributos.get("name") or atributos.get("itemprop")
            if nombre:
                self.metas.setdefault(nombre.lower(), atributos.get("content", ""))
            return
        if tag == "body":
            self.destapar()
        if tag == "title" and not self.titulo:
            self.en_titulo_de_pagina = True
        oculta = tag in self.NO_SE_VE or "hidden" in atributos or self.ESTILO_OCULTO.search(atributos.get("style", ""))
        if not (self.dentro or oculta):
            super().handle_starttag(tag, attrs)
            self.marcar_tabla(tag)
        elif tag not in self.SIN_CIERRE:
            self.dentro.append(tag)
            self.cuantas[tag] += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.en_titulo_de_pagina = False
        if not self.dentro:
            self.cerrar(tag)
        elif self.cuantas[tag]:
            while True:
                cerrada = self.dentro.pop()
                self.cuantas[cerrada] -= 1
                if cerrada == tag:
                    break
        elif tag in self.BLOQUES:  # cierra algo abierto antes: lo oculto terminó con ello
            self.destapar()
            self.cerrar(tag)

    def cerrar(self, tag):
        super().handle_endtag(tag)
        self.marcar_tabla(f"/{tag}")

    def marcar_tabla(self, marca):
        if marca in self.TABLAS:
            self.trozos.append(f"\n\x02{marca}\n")

    def destapar(self):
        self.dentro.clear()
        self.cuantas.clear()

    def handle_data(self, data):
        if self.en_titulo_de_pagina:
            self.titulo += data
        elif not self.dentro:
            data = data.replace("\x01", "").replace("\x02", "")
            # Como en el navegador: fuera de `<pre>`, un salto del código es un espacio. Aquí y no en `Texto`, del que
            # salen las peticiones de documentación ya medidas.
            super().handle_data(data if self.en_pre else data.replace("\n", " "))


def de_html(pagina):
    recorrido, lectura = Visible(), Lectura()
    for una in descarga.a_texto(pagina, recorrido=recorrido).split("\n"):
        if una.startswith("\x02"):
            Visible.TABLAS[una[1:]](lectura)
        elif (bloque := Bloque(int(una[1]), linea(una[3:])) if una.startswith("\x01") else parrafo(una)).texto:
            lectura.poner(bloque)
    metas = recorrido.metas
    fecha = next(filter(None, (fecha_de(metas.get(clave, "")) for clave in
                               ("article:published_time", "datepublished", "date"))), "")
    titulo = linea(recorrido.titulo) or metas.get("og:title", "")
    autor, sitio = metas.get("author", ""), metas.get("og:site_name", "")
    return Documento("web", lectura.bloques(), titulo, autor, fecha, sitio=sitio)


# El original


def texto_de(datos):
    try:
        texto = datos.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ilegible("no es texto UTF-8") from error
    if "\0" in texto:
        raise ilegible("no es texto")
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def documento_de_archivo(tipo, datos):
    if not datos:
        raise ilegible("está vacío")
    if tipo == "pdf":
        return de_pdf(datos)
    if tipo == "word":
        return de_word(datos)
    return {"markdown": de_markdown, "texto": de_texto, "web": de_html}[tipo](texto_de(datos))


def documento_de_bajada(bajada):
    if bajada.datos.startswith(b"%PDF-"):
        return de_pdf(bajada.datos)
    if len(bajada.datos) > descarga.TOPE_DESCARGA:
        raise ilegible(f"la página pesa más de {descarga.TOPE_DESCARGA // 10**6} MB")
    if bajada.datos.startswith(b"PK\x03\x04"):
        return de_word(bajada.datos)
    tipo, texto = bajada.tipo, bajada.texto
    es_html = descarga.es_html(tipo, texto)
    if not (es_html or tipo.startswith("text/") or tipo == "application/markdown"):
        raise ilegible("de ese tipo no se lee")
    if not descarga.se_lee(texto):
        raise ilegible("no se puede leer el texto (¿otra codificación?)")
    texto = texto.removeprefix("\ufeff").replace("\r\n", "\n")
    if es_html:
        documento = de_html(texto)
    elif "markdown" in tipo or urlsplit(bajada.final).path.endswith(".md"):
        documento = de_markdown(texto)
    else:
        documento = de_texto(texto)
    halladas = sum(palabra != "|" for bloque in documento.bloques for palabra in bloque.texto.split())
    if halladas < descarga.MINIMO_PALABRAS:
        raise ilegible(
            f"la página queda casi vacía: {halladas} palabras y hacen falta {descarga.MINIMO_PALABRAS} (¿necesita JavaScript?)"
        )
    return documento


# Lo que se guarda


def componer(bloques):
    """(texto.md, cuántos apartados): un párrafo por línea, con su lugar delante."""
    lineas, veces, lugar, numero = [], Counter(), "", 0
    for bloque in bloques:
        if not bloque.texto:
            continue
        if bloque.nivel:
            lineas.append(f"{'#' * bloque.nivel} {bloque.texto}")
            nombre = bloque.texto.replace("[", "(").replace("]", ")")[:LARGO_DE_TITULO]
            veces[nombre] += 1
            lugar = f"[§ {nombre}]" if veces[nombre] == 1 else f"[§ {nombre} ({veces[nombre]})]"
        else:
            numero += 1
            donde = f"[p. {bloque.pagina}]" if bloque.pagina else lugar or f"[párr. {numero}]"
            lineas.append(f"{donde} {bloque.texto}")
    if not any(letra.isalnum() for bloque in bloques for letra in bloque.texto):
        raise ilegible("está vacío")
    return "".join(f"{una}\n" for una in lineas), sum(veces.values())


def nombre_corto(texto, defecto):
    nombre = re.sub(r"[^a-z0-9]+", "-", cerebro.sin_acentos(texto)).strip("-")
    return nombre[:LARGO_DE_NOMBRE].rstrip("-") or defecto


def ficha_de(documento, titulo, autor, origen):
    ficha = {"title": extraer.limpiar(documento.titulo) or extraer.limpiar(titulo)}
    if autor := extraer.limpiar(documento.autor) or extraer.limpiar(documento.sitio) or autor:
        ficha["autor"] = autor
    if documento.fecha:
        ficha["fecha"] = documento.fecha
    return ficha | {"consultado": datetime.date.today().isoformat()} | origen


def leido(carpeta, campo, huella):
    """El resumen de una lectura que terminó y es de ese mismo original, o None."""
    try:
        resumen = json.loads((carpeta / "documento.json").read_text(encoding="utf-8"))
        terminada = resumen["terminado"] is True and resumen[campo] == huella and (carpeta / "texto.md").is_file()
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return resumen if terminada else None


def guardar(fuente, documento, ficha, huellas, destino, motivo, texto, apartados):
    carpeta = cerebro.carpeta_de_datos().resolve() / "trabajo" / fuente
    cuanto = {"paginas": documento.paginas} if documento.tipo == "pdf" else {"apartados": apartados}
    resumen = {"tipo": documento.tipo, **cuanto, "caracteres": len(texto), **huellas}
    resumen |= {"destino": destino, "motivo": motivo, "terminado": True}
    # `documento.json` dice que la lectura terminó: se quita antes de tocar lo demás y se escribe el último.
    (carpeta / "documento.json").unlink(missing_ok=True)
    # El destino, antes que el texto: que nunca haya texto sin saber adónde puede ir. Si ya había uno, se respeta.
    if not (ruta := ruta_de_destino(fuente)).exists() and not ruta.is_symlink():
        extraer.escribir(ruta, f"{destino}\n")
    extraer.escribir(carpeta / "texto.md", texto)
    extraer.escribir(carpeta / "ficha.json", json.dumps(ficha, ensure_ascii=False, indent=2) + "\n")
    extraer.escribir(carpeta / "documento.json", json.dumps(resumen, ensure_ascii=False) + "\n")
    return resumen


def leer_archivo(ruta):
    """(id, resumen) de un archivo de este equipo, que es privado siempre."""
    if not (tipo := EXTENSIONES.get(ruta.suffix.lower())):
        raise ilegible("de ese tipo no se lee: PDF, .docx, Markdown, texto o HTML")
    if not ruta.is_file():
        raise Fallo("eso no es un archivo que exista")
    with ruta.open("rb") as archivo:
        datos = archivo.read(TOPE_ARCHIVO + 1)
    if len(datos) > TOPE_ARCHIVO:
        raise ilegible(f"el archivo pesa más de {TOPE_ARCHIVO // 10**6} MB")
    huella = hashlib.sha256(datos).hexdigest()
    fuente = f"doc-{nombre_corto(ruta.stem, 'documento')}-{huella[:6]}"
    if resumen := leido(cerebro.carpeta_de_datos() / "trabajo" / fuente, "huella", huella):
        return fuente, resumen
    documento = documento_de_archivo(tipo, datos)
    texto, apartados = componer(documento.bloques)
    ficha = ficha_de(documento, ruta.stem, "", {"archivo": extraer.limpiar(ruta.name)})
    motivo = "es un archivo de este equipo"
    return fuente, guardar(fuente, documento, ficha, {"huella": huella}, PRIVADO, motivo, texto, apartados)


def decidir(bajada, ficha, texto, anteriores):
    """(destino, por qué) de lo bajado de una dirección (FORMATO.md). `anteriores`, los ids ya leídos de ella."""
    if any(destino_de(anterior) == PRIVADO for anterior in anteriores):
        return PRIVADO, "esa dirección ya era privada"
    if motivo := descarga.motivo_privado(bajada.saltos, [texto, *ficha.values()]):
        return PRIVADO, motivo
    return PUBLICO, "es de un servidor público, sin firma ni clave, y su texto no trae nada de privadas.txt ni claves"


def dueno_del_repo(documento, partes):
    """El dueño, como lo escribe el título, de una página sin firma de un repo de github.com; de otra, None."""
    tramos = partes.path.strip("/").split("/")
    if documento.tipo != "web" or documento.autor or partes.hostname != "github.com" or len(tramos) < 2:
        return None
    hallado = re.search(re.escape(f"{tramos[0]}/{tramos[1]}"), documento.titulo, re.I)
    return hallado and hallado[0].split("/")[0]


def leer_direccion(url):
    """(id, resumen) de una página o de lo que sirva esa dirección."""
    huella = hashlib.sha256(urldefrag(url).url.encode()).hexdigest()
    datos = cerebro.carpeta_de_datos()
    for carpeta in sorted((datos / "trabajo").glob(f"web-*-{huella[:6]}")):
        if resumen := leido(carpeta, "direccion", huella):
            return carpeta.name, resumen
    bajada = descarga.bajar(url, tope=TOPE_ARCHIVO)
    documento = documento_de_bajada(bajada)
    texto, apartados = componer(documento.bloques)
    partes = urlsplit(bajada.final)
    ultimo = Path(partes.path).stem
    nombre = nombre_corto(documento.titulo or ultimo, "pagina")
    fuente = f"web-{nombre}-{huella[:6]}"
    final = extraer.limpiar(urldefrag(bajada.final).url, LARGO_DE_DIRECCION)
    sitio = extraer.limpiar(partes.hostname)
    respaldo = sitio
    if dueno := dueno_del_repo(documento, partes):
        # La portada, los archivos, la wiki y las versiones son del dueño; un issue o una discusión, de quien lo escribió.
        del_dueno = partes.path.strip("/").split("/")[2:3] in ([], ["blob"], ["tree"], ["wiki"], ["releases"])
        documento = documento._replace(autor=dueno if del_dueno else "", sitio="")
        respaldo = ""
    ficha = ficha_de(documento, ultimo or sitio, respaldo, {"url": final})
    anteriores = [ruta.name for ruta in (datos / "destinos").glob(f"web-*-{huella[:6]}")]
    destino, motivo = decidir(bajada, ficha, texto, anteriores)
    huellas = {"huella": hashlib.sha256(bajada.datos).hexdigest(), "direccion": huella}
    return fuente, guardar(fuente, documento, ficha, huellas, destino, motivo, texto, apartados)


def informar(fuente, resumen):
    """Nunca el texto: solo de qué tamaño es y adónde pueden ir sus notas."""
    destino = destino_de(fuente)
    paginas, apartados = resumen.get("paginas"), resumen.get("apartados")
    cuanto = [f"{paginas} {'página' if paginas == 1 else 'páginas'}"] if paginas else []
    cuanto += [f"{apartados} {'apartado' if apartados == 1 else 'apartados'}"] if apartados else []
    cuanto.append(f"{resumen['caracteres']:,} caracteres".replace(",", "."))
    otro = PRIVADO if destino == PUBLICO else PUBLICO
    print(f"id: {fuente}")
    print(f"tipo: {NOMBRES_DE_TIPO[resumen['tipo']]}")
    print(f"leído: {', '.join(cuanto)}")
    print(f"destino: {destino}")
    print(f"motivo: {resumen['motivo'] if destino == resumen['destino'] else 'ya estaba decidido'}")
    print(f"para cambiarlo: uv run scripts/cerebro.py destino {fuente} {otro}")


def correr(fuente):
    if cerebro.es_url(fuente):
        informar(*leer_direccion(fuente))
    elif "://" in fuente:
        raise ilegible("solo se baja por https://")
    else:
        informar(*leer_archivo(Path(fuente).expanduser()))


def main():
    if sys.argv[1:2] == ["--abrir-pdf"]:  # el otro proceso de `leer_pdf`
        abrir_pdf(sys.argv[2])
        return
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("fuente", help="un PDF, .docx, Markdown, texto o HTML, o una dirección https://")
    args = analizador.parse_args()
    extraer.parar_en_orden()
    try:
        correr(args.fuente)
    except Fallo as fallo:
        print(fallo, file=sys.stderr)
        sys.exit(fallo.codigo)
    except Exception as error:  # el mensaje de un fallo imprevisto puede citar el documento: solo se dice su tipo
        print(f"no se pudo completar ({type(error).__name__})", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
