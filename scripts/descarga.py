"""Lo que baja una página, la parte en texto y apartados y hace su índice y su recorte.

Lo usan `verificar.py`, `leer.py` y `destilar.py`.
"""

import html.parser
import http.client
import ipaddress
import posixpath
import re
import socket
import time
import urllib.request
from itertools import groupby
from typing import NamedTuple
from urllib.parse import parse_qsl, unquote, urlsplit

import cerebro
from extraer import Fallo

TIEMPO_DESCARGA = 60  # segundos
TOPE_DESCARGA = 5_000_000  # bytes por documento
MINIMO_PALABRAS = 50  # menos es una página que no sirve: casi siempre la pinta JavaScript
AGENTE = "Mozilla/5.0 (compatible; lector-de-documentacion)"
# Texto primero: el Markdown de una página de documentación pesa varias veces menos que su HTML.
ACEPTA = "text/markdown, text/plain;q=0.9, text/html;q=0.8, */*;q=0.1"

TROZO_MAXIMO = 3_000  # caracteres de un apartado antes de partirlo por líneas
# Sin nada perezoso detrás: una línea de una página ajena con miles de espacios no puede atascar la búsqueda.
TITULO = re.compile(r" {0,3}(#{1,6})[ \t](.*)")
# Las vallas pueden ir sangradas dentro de una lista o de un componente.
VALLA = re.compile(r"\s*(`{3,}|~{3,})(.*)")
# Lo que no se ve: las anclas de algunos sitios van delante del título y no son su texto.
SIN_TINTA = " \t\r\n\u200b\u200c\u200d\u2060\ufeff"


class Redireccion(urllib.request.HTTPRedirectHandler):
    """Una redirección tampoco puede sacar la descarga de https. Cada salto queda apuntado."""

    def __init__(self, saltos=None):
        self.saltos = [] if saltos is None else saltos

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not cerebro.es_url(newurl):
            raise Fallo("una redirección sale de https: no se baja")
        self.saltos.append(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def abrir(url, saltos):
    peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": ACEPTA})
    return urllib.request.build_opener(Redireccion(saltos)).open(peticion, timeout=TIEMPO_DESCARGA)


class Bajada(NamedTuple):
    tipo: str  # el tipo de contenido que dice el servidor
    texto: str
    datos: bytes
    saltos: tuple  # las direcciones pedidas, de la primera a la final

    @property
    def final(self):
        return self.saltos[-1]


def servidor_de(url):
    """Lo que un aviso dice de una dirección: entera puede llevar una firma."""
    try:
        return urlsplit(url).hostname or "esa dirección"
    except ValueError:
        return "esa dirección"


def bajar(url, tope=TOPE_DESCARGA):
    """La respuesta entera, con tope de tiempo y de tamaño."""
    limite = time.monotonic() + TIEMPO_DESCARGA
    datos, saltos = bytearray(), [url]
    try:
        with abrir(url, saltos) as respuesta:
            # `timeout` es por espera: un goteo lento solo lo corta el reloj de la descarga entera.
            while trozo := respuesta.read1(65536):
                datos += trozo
                if len(datos) > tope:
                    raise Fallo(f"la página de {servidor_de(url)} pesa demasiado (más de {tope} bytes)")
                if time.monotonic() > limite:
                    raise Fallo(f"la página de {servidor_de(url)} tardó demasiado (más de {TIEMPO_DESCARGA} s)")
            tipo = respuesta.headers.get_content_type()
            texto = datos.decode(respuesta.headers.get_content_charset() or "utf-8", errors="replace")
    except (OSError, ValueError, LookupError, http.client.HTTPException) as error:
        codigo = f" {error.code}" if hasattr(error, "code") else ""
        raise Fallo(f"no se pudo bajar la página de {servidor_de(url)} ({type(error).__name__}{codigo})") from error
    return Bajada(tipo, texto, bytes(datos), tuple(saltos))


class Texto(html.parser.HTMLParser):
    """El texto visible de una página, con un salto de línea en cada bloque.

    Con `titulos`, los `h1` a `h6` salen como `#` a `######` y lo de `<pre>`, entre vallas: es por donde se parte.
    """

    OCULTAS = ("script", "style")
    BLOQUES = frozenset(
        "address article aside blockquote br caption dd div dl dt figcaption footer h1 h2 h3 h4 h5 h6 header hr li"
        " main nav ol p pre section table td th tr ul".split()
    )
    TITULOS = {f"h{nivel}": "#" * nivel for nivel in range(1, 7)}
    # Las comillas invertidas salen en los ejemplos de una página de documentación; cinco virgulillas, no.
    PRE = "~~~~~\n"

    def __init__(self, titulos):
        super().__init__()
        self.titulos = titulos
        self.trozos, self.oculta = [], None
        self.marca, self.en_titulo, self.en_pre = "", False, False

    def saltar(self):
        self.trozos.append("\n")
        # Un bloque tras el texto del título lo da por terminado, aunque no se haya cerrado.
        if not self.marca:
            self.en_titulo = False

    def handle_starttag(self, tag, attrs):
        if tag in self.OCULTAS:
            self.oculta = tag
        elif tag in self.BLOQUES:
            self.saltar()
            if self.titulos and tag in self.TITULOS:
                self.marca, self.en_titulo = f"{self.TITULOS[tag]} ", True
            elif self.titulos and tag == "pre" and not self.en_pre:
                self.trozos.append(self.PRE)
                self.en_pre = True

    def handle_endtag(self, tag):
        if tag == self.oculta:
            self.oculta = None
        elif tag in self.BLOQUES:
            if tag in self.TITULOS:
                self.marca = ""
            self.saltar()
            if tag == "pre" and self.en_pre:
                self.trozos.append(self.PRE)
                self.en_pre = False

    def handle_data(self, data):
        if self.oculta:
            return
        if self.en_titulo:
            # Un título va en una sola línea, aunque el HTML lo parta.
            data = data.replace("\n", " ")
            if self.marca:
                if not (visible := data.lstrip(SIN_TINTA)):
                    return
                data, self.marca = self.marca + visible, ""
        self.trozos.append(data)


def es_html(tipo, texto):
    return "html" in tipo or texto.lstrip()[:100].lower().startswith(("<!doctype html", "<html"))


def a_texto(pagina, titulos=True, recorrido=None):
    """El texto de una página HTML, una línea por bloque. `recorrido` es un `Texto` propio, si quien llama lo quiere."""
    recorrido = recorrido or Texto(titulos)
    recorrido.feed(pagina)
    recorrido.close()
    lineas = (" ".join(linea.split()) for linea in "".join(recorrido.trozos).split("\n"))
    return "\n".join(linea for linea in lineas if linea)


# Qué direcciones son públicas (FORMATO.md). Ante la duda, no: una fuga no tiene arreglo.

# Servicios donde cada cual guarda lo suyo: que un enlace se abra sin sesión no lo hace público. Con ruta, solo lo que
# empieza por ella: el resto del sitio es del servicio.
NUBES = tuple(
    "drive.google.com docs.google.com forms.gle googleusercontent.com usercontent.google.com dropbox.com"
    " dropboxusercontent.com db.tt onedrive.com onedrive.live.com 1drv.com 1drv.ms sharepoint.com notion.so notion.site"
    " notion.com icloud.com wetransfer.com we.tl box.com mega.nz mega.io pcloud.com gist.github.com sites.google.com"
    " chatgpt.com chat.openai.com claude.ai gemini.google.com perplexity.ai airtable.com atlassian.net coda.io evernote.com"
    " loom.com typeform.com canva.com/design figma.com/file figma.com/design figma.com/proto figma.com/board"
    " figma.com/slides miro.com/app trello.com/b trello.com/c docsend.com forms.office.com forms.microsoft.com"
    " forms.cloud.microsoft slack-files.com zoom.us/rec pastebin.com hackmd.io".split()
)
# Lo que sí es del servicio dentro de una nube entera. Una lista y no una regla por `docs.` o `help.`: en varias nubes el
# subdominio lo elige el cliente.
DOCUMENTACION = tuple(
    "notion.com/help notion.com/integrations developers.notion.com docs.perplexity.ai developer.box.com support.box.com"
    " help.dropbox.com dropbox.com/developers airtable.com/developers support.airtable.com support.loom.com"
    " help.typeform.com typeform.com/developers help.evernote.com coda.io/developers help.coda.io docs.pcloud.com"
    " mega.io/developers".split()
)
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)
LARGO_DE_CODIGO = 16
# Aquí 40 cifras hexadecimales son un commit, que es público si lo es el repositorio.
CON_COMMITS = ("github.com", "www.github.com", "raw.githubusercontent.com")
NOMBRE_SECRETO = re.compile(r"sig|token|key|auth|secret|pass|pwd|credential|session|ticket|jwt|code|invite|share|hmac|otp", re.I)
# Largo y con letras y cifras: es más probable un testigo que una palabra.
VALOR_OPACO = re.compile(r"(?=[^0-9]*[0-9])(?=[^A-Za-z]*[A-Za-z])[A-Za-z0-9+/=._~-]{24,}")


def es_red_publica(host):
    """Si todas las direcciones de `host` son de internet. Lo que no se resuelve no se sabe."""
    try:
        halladas = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        direcciones = [ipaddress.ip_address(hallada[4][0].split("%")[0]) for hallada in halladas]
    except (OSError, ValueError):
        return False
    direcciones = [getattr(ip, "ipv4_mapped", None) or ip for ip in direcciones]
    return bool(direcciones) and all(ip.is_global and not ip.is_multicast for ip in direcciones)


def empieza_por(ruta, comienzo):
    return not comienzo or f"{ruta}/".startswith(f"{comienzo}/")


def es_documentacion(host, ruta):
    entera = f"{host.removeprefix('www.')}/{ruta}"
    return any(empieza_por(entera, documentacion) for documentacion in DOCUMENTACION)


def es_nube(host, camino):
    # Como la entiende el servidor: sin `..` ni barras repetidas.
    ruta = posixpath.normpath(f"/{camino}").strip("/").lower()
    if es_documentacion(host, ruta):
        return False
    for nube in NUBES:
        servidor, _, comienzo = nube.partition("/")
        if (host == servidor or host.endswith(f".{servidor}")) and empieza_por(ruta, comienzo):
            return True
    return False


def lleva_codigo(host, camino):
    """Si la ruta trae algo imposible de adivinar: la página es de quien tenga el enlace."""
    if UUID.search(camino):
        return True
    return any(
        len(trozo) >= LARGO_DE_CODIGO
        and any(map(str.isdigit, trozo))
        and any(map(str.isalpha, trozo))
        and not (host in CON_COMMITS and re.fullmatch(r"[0-9a-f]{40}", trozo))
        for trozo in re.findall(r"[^\W_]+", camino)
    )


def motivo_de_direccion(url):
    """Por qué esa dirección no es pública, o None. El motivo nunca la repite."""
    try:
        partes = urlsplit(url)
        # Como lo lee quien conecta: `urllib` descifra los `%XX` e IDNA toma los puntos anchos por puntos.
        host = unquote(partes.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
    except ValueError:  # también un nombre que IDNA no admite
        return "la dirección no se entiende"
    if partes.scheme != "https" or not host:
        return "la dirección no es https"
    if "@" in partes.netloc:
        return "la dirección lleva usuario"
    camino = unquote(partes.path)
    if es_nube(host, camino):
        return "es de una nube compartida"
    parametros = parse_qsl(partes.query, keep_blank_values=True) + parse_qsl(partes.fragment)
    if any(NOMBRE_SECRETO.search(nombre) or VALOR_OPACO.fullmatch(valor) for nombre, valor in parametros):
        return "la dirección lleva firma o clave"
    if lleva_codigo(host, camino):
        return "la dirección lleva un código que no se puede adivinar"
    if not es_red_publica(host):
        return "resuelve a una red no pública, o no se puede resolver"
    return None


def se_lee(texto):
    """Una codificación mal declarada llena el texto de sustitutos: no se sabe qué dice."""
    return "\0" not in texto and texto.count("\ufffd") <= len(texto) // 200


def motivo_privado(saltos, textos):
    """Por qué lo bajado por esas direcciones no puede tratarse como público, o None.

    Cada texto se mira tal cual y como se leía seguido: un título o una celda en medio no esconden un nombre.
    """
    if motivo := next(filter(None, map(motivo_de_direccion, saltos)), None):
        return motivo
    try:
        terminos = cerebro.Terminos(tuple(cerebro.cargar_privadas()), personales=False)
    except cerebro.Rechazo:
        return "privadas.txt no se puede leer"
    for texto in (*map(unquote, saltos), *(forma for uno in textos for forma in (uno, *cerebro.corrido(uno)))):
        if motivos := cerebro.privado(texto, terminos):
            return f"la dirección o el texto {motivos[0]}"
    return None


# Los apartados de una página larga


class Trozo(NamedTuple):
    titulos: tuple  # del más general al suyo
    texto: str
    abre: bool  # es el primero de su apartado: trae su propia línea de título


def apartados_de(texto):
    """[(títulos, líneas)]: lo que va bajo cada título, también lo que va antes del primero."""
    apartados, abiertos, valla = [((), [])], {}, ""
    for linea in texto.splitlines(keepends=True):
        marca = VALLA.match(linea)
        if valla:
            # La cierra la misma marca, igual de larga o más y sin nada detrás.
            if marca and marca[1].startswith(valla) and not marca[2].strip():
                valla = ""
        elif marca and not (marca[1][0] == "`" and "`" in marca[2]):
            valla = marca[1]
        elif titulo := TITULO.match(linea):
            nivel = len(titulo[1])
            abiertos = {otro: nombre for otro, nombre in abiertos.items() if otro < nivel} | {nivel: titulo[2].strip()}
            # Unas líneas en blanco sueltas no son un apartado: se van con el que empieza aquí.
            if "".join(apartados[-1][1]).strip():
                apartados.append((tuple(abiertos.values()), []))
            else:
                apartados[-1] = (tuple(abiertos.values()), apartados[-1][1])
        apartados[-1][1].append(linea)
    return apartados


def por_lineas(lineas):
    """Junta líneas enteras sin pasar de TROZO_MAXIMO, salvo que una sola ya lo pase."""
    trozo = ""
    for linea in lineas:
        if trozo.strip() and len(trozo) + len(linea) > TROZO_MAXIMO:
            yield trozo
            trozo = ""
        trozo += linea
    if trozo:
        yield trozo


def trozos_de(texto):
    """La página en trozos que, juntos, dan su texto."""
    return [
        Trozo(titulos, parte, orden == 0)
        for titulos, lineas in apartados_de(texto)
        for orden, parte in enumerate(por_lineas(lineas))
    ]


# Índice y recorte: de lo largo se enseña primero qué hay y después solo lo elegido

OMITIDO = "[…]"  # lo que se pone donde no va el texto


def indice_de(trozos, describir, numero=1, primer_titulo=0, abreviar=False):
    """Una línea por trozo, numeradas desde `numero`: `[n] <títulos> — <lo que dé describir(trozo)>`.

    `primer_titulo` es cuántos de los más generales se callan. Con `abreviar`, los mismos que el anterior son «(sigue)».
    """
    lineas, anteriores = [], None
    for n, trozo in enumerate(trozos, numero):
        titulos = "(sigue)" if abreviar and trozo.titulos == anteriores else " > ".join(trozo.titulos[primer_titulo:])
        lineas.append(" ".join(parte for parte in (f"[{n}]", titulos, "—", describir(trozo)) if parte))
        anteriores = trozo.titulos
    return lineas


def encabezado(trozo):
    """Los títulos que le faltan delante a un trozo suelto."""
    return " > ".join(trozo.titulos[:-1] if trozo.abre else trozo.titulos)


def recorte(trozos, elegidos, marca=""):
    """(el texto con solo los trozos de las posiciones `elegidos`, sus tramos seguidos).

    Delante de cada tramo van, tras `marca`, los títulos que le faltan. Ni esos títulos ni los huecos están en los tramos.
    """
    partes, tramos = [], []
    for elegido, grupo in groupby(enumerate(trozos), lambda par: par[0] in elegidos):
        if not elegido:
            partes.append(OMITIDO)
            continue
        seguidos = [trozo for _, trozo in grupo]
        tramos.append("".join(trozo.texto for trozo in seguidos))
        titulos = encabezado(seguidos[0])
        partes += filter(None, [titulos and marca + titulos, tramos[-1].strip("\n")])
    return "\n".join(partes), tramos
