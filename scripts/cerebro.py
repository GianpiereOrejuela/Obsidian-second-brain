# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Valida, enseña, aprueba, clasifica y quita las notas del segundo cerebro. El contrato de una nota está en FORMATO.md."""

import argparse
import calendar
import datetime
import difflib
import functools
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

import yaml

from raices import ID_DOCUMENTO, ID_VIDEO, PRIVADO, PUBLICO, Rechazo, cambios, carpeta_de_datos, destino_de, git
from raices import material_privado, objetos, raiz_privada, raiz_publica, ruta_de_destino, valores

# El código y CATALOGO.md, comunes a las dos raíces. Las notas están donde diga la raíz que se pase.
RAIZ = Path(__file__).resolve().parent.parent
CARPETAS = ("borradores", "conocimientos", "fuentes")
MAX_LINEAS = 80
TRAMO_COPIADO = 12
TRAMO_PRIVADO = 8  # de lo privado se repite menos: una fuga no tiene arreglo
PUBLICADO = ("conocimientos", "fuentes", "INDICE.md")  # lo que en una raíz lleva notas publicadas
URL = re.compile(r"(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)[^\s<>\"'\])]+", re.I)
PALABRAS_ENTRE = 4  # las que caben entre «según» y el canal en una atribución
# Lo que puede separar dos palabras de una atribución: un signo que corta la frase, no. El guion bajo es cursiva en Markdown.
SIN_CORTE = r"(?:[^\w.,;:!?]|_)"
# Lo único que puede ir pegado al nombre del canal: cualquier otro signo sería parte de otro nombre («C» no es «C++»).
ABRE_NOMBRE = r"[ |][\[(«“‘\"'*_`¿¡—–]*"
CIERRA_NOMBRE = r"[\])»”’\"'*_`.,;:!?—–]*(?: |\]\(|$)"
SEPARA_LEMA = re.compile(r" [|\-–—·] ")
MINIMO_FORMA_CORTA = 3  # letras o cifras
# La sección donde `destilar.py` deja lo nuevo de una ampliación: mientras siga ahí, la nota está sin unir.
TITULO_POR_UNIR = "Por unir"
POR_UNIR = re.compile(rf"^ {{0,3}}#{{1,6}}[ \t]+{TITULO_POR_UNIR}[ \t]*#*[ \t]*$", re.M | re.I)

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
ENTRADA_DE_CATALOGO = re.compile(rf"^- `({SLUG})`:", re.M)
# Una cita de `fuentes` lleva el minuto de un video o, de un documento, el lugar que `leer.py` pone delante de sus párrafos.
MINUTO = r"(?:\d{2}|\d{1,2}:[0-5]\d):[0-5]\d"
APARTADO = r"p\. \d+|párr\. \d+|§ [^\[\]\n]+"
FUENTE = re.compile(rf"\[\[(?:(?P<video>{ID_VIDEO})\|{MINUTO}|(?P<documento>{ID_DOCUMENTO})\|(?P<lugar>{APARTADO}))\]\]")
ENLACE = re.compile(r"\[\[(.*?)\]\]")
# Un bloque de código puede ir en una cita o en una lista. El código en línea se mira línea a línea: ante la duda, es un enlace.
ABRE_BLOQUE = re.compile(r"[ \t]*((?:>[ \t]*)*)(?:(?:[-*+]|\d+[.)])[ \t]+)?(`{3,}(?=[^`]*$)|~{3,})")
CODIGO_EN_LINEA = re.compile(r"(?<![`\\])(`+)(?!`).*?(?<!`)\1(?!`)")
PARTES = re.compile(r"\A---\n(.*?\n)---[ \t]*(?:\n|\Z)(.*)\Z", re.S)
# Lo mismo sobre el archivo sin normalizar (con BOM o saltos de Windows), para reescribir solo parte de él.
CABECERA_CRUDA = re.compile(r"\A\ufeff?---\r?\n.*?\r?\n(?=---[ \t]*\r?(?:\n|\Z))", re.S)
SELLOS = re.compile(r"^(?:aprobado|revisar)[ \t]*:.*\n(?:[ \t]+.*\n)*", re.M)
LISTA_DE_FICHA = re.compile(rf"\s*(?:## Notas\s*(?:- \[\[{SLUG}\]\]\s*)*)?")
MARCA_DE_TIEMPO = re.compile(r"\b\d{1,3}(?::\d{2}){1,2}\b")
# Lo que separa las celdas de una fila de tabla: tampoco es texto.
BARRA_DE_CELDA = re.compile(r"(?<!\S)\|(?!\S)")
# El lugar que `leer.py` pone delante de cada párrafo. No es texto: una frase que cruza de página sigue siendo una.
LUGAR = re.compile(r"^\[(p\. \d+|p[aá]rr\. \d+|§ [^\]\n]*)\] ", re.M)
CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
RUTA_HOME = re.compile(r"(?<![\w.-])/home/(\w[\w.-]*)")
HOME_GENERICOS = {"usuario", "user", "username", "node"}
CLAVES = {
    "llave privada PEM": re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
    "clave de AWS": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "token de GitHub": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{22,})"),
    "clave de OpenAI o Anthropic": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    "token de Slack": re.compile(r"\b(?:xox[abposr]|xapp)-[A-Za-z0-9-]{10,}|hooks\.slack\.com/services/T\w+/B\w+/\w+"),
    "clave de Google": re.compile(r"\b(?:AIza[A-Za-z0-9_-]{35}|GOCSPX-[A-Za-z0-9_-]{20,})"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{2,}\.[A-Za-z0-9_-]{8,}"),
}


# Qué es privado


class Terminos(NamedTuple):
    """Lo que no puede aparecer en las notas de una raíz."""

    lista: tuple = ()  # (línea, texto aplanado) de privadas.txt
    personales: bool = True  # correos y rutas de /home: en la raíz privada pueden estar
    nombres: re.Pattern | None = None  # los de la raíz privada, como palabra entera
    tramos: frozenset = frozenset()  # palabras seguidas de lo privado que aún no son públicas


EN_PRIVADA = Terminos(personales=False)


def sin_acentos(texto):
    separado = unicodedata.normalize("NFKD", texto.casefold())
    # «Cf» son caracteres invisibles (como el guion opcional) que partirían una palabra sin que se vea.
    return "".join(letra for letra in separado if unicodedata.category(letra) not in ("Mn", "Cf"))


def aplanar(texto):
    return " ".join(sin_acentos(texto).split())


def cargar_privadas():
    """Las palabras privadas como (línea, texto aplanado). Sin una lista utilizable no se puede publicar."""
    try:
        texto = leer(carpeta_de_datos() / "privadas.txt")
    except (OSError, UnicodeDecodeError) as error:
        raise Rechazo(f"privadas.txt no se puede leer ({type(error).__name__}): no se publica nada") from error
    terminos = [(n, aplanar(re.sub(r"(?:^|(?<=\s))#.*", "", linea))) for n, linea in enumerate(texto.splitlines(), 1)]
    terminos = [(n, termino) for n, termino in terminos if termino]
    if not terminos or "\0" in texto:
        raise Rechazo("privadas.txt no tiene entradas utilizables: no se publica nada")
    return terminos


def privado(texto, terminos):
    """Por qué `texto` no puede estar en una nota de esa raíz. Los motivos nunca incluyen el valor hallado."""
    motivos = [f"contiene una clave ({nombre})" for nombre, patron in CLAVES.items() if patron.search(texto)]
    if terminos.personales and any(nombre.rstrip(".-") not in HOME_GENERICOS for nombre in RUTA_HOME.findall(texto)):
        motivos.append("contiene una ruta de /home con un nombre real")
    plano = aplanar(texto)
    motivos += [
        f"contiene una palabra de la lista privada (línea {n} de privadas.txt)"
        for n, termino in terminos.lista
        if termino in plano
    ]
    if terminos.nombres:
        lineas = sin_acentos(texto).split("\n")
        if donde := next((n for n, linea in enumerate(lineas, 1) if terminos.nombres.search(linea)), None):
            sufijo = f" (línea {donde})" if len(lineas) > 1 else ""
            motivos.append(f"nombra una nota o una fuente privada{sufijo}")
    if terminos.tramos and any(tramos(parte, TRAMO_PRIVADO) & terminos.tramos for parte in partes_de(texto)):
        motivos.append(f"copia {TRAMO_PRIVADO} o más palabras seguidas de algo privado")
    return motivos


def es_oculto(letra):
    """Control (Cc), ancho cero y dirección del texto (Cf), y los otros saltos de línea de Unicode (Zl, Zp)."""
    return letra not in "\n\t" and unicodedata.category(letra) in ("Cc", "Cf", "Zl", "Zp")


def nombrar(valor, terminos):
    """Para los mensajes: un nombre o destino privado, o con caracteres ocultos, no se repite."""
    correo = terminos.personales and CORREO.search(valor)
    callar = privado(valor, terminos) or correo or any(map(es_oculto, valor))
    return "«oculto»" if callar else valor


# Lectura y campos


def decodificar(datos):
    return datos.decode("utf-8-sig").replace("\r\n", "\n")


def leer(ruta):
    return decodificar(ruta.read_bytes())


def leer_bytes(ruta):
    return ruta.read_bytes() if ruta.is_file() else None


def partir(texto):
    partes = PARTES.match(texto)
    return partes.groups() if partes else (None, texto)


def leer_cabecera(texto):
    """(campos, None) o (None, motivo)."""
    cruda = partir(texto)[0]
    if cruda is None:
        return None, "no tiene cabecera YAML entre dos líneas ---"
    try:
        arbol = yaml.compose(cruda, Loader=yaml.SafeLoader)
        campos = yaml.safe_load(cruda)
    except (yaml.YAMLError, ValueError) as error:
        # El mensaje de PyYAML cita la línea culpable, que podría ser privada: solo se da su número.
        marca = getattr(error, "problem_mark", None)
        return None, "YAML inválido" + (f" (línea {marca.line + 2})" if marca else "")
    if not isinstance(campos, dict):
        return None, "la cabecera no es una lista de campos"
    claves = [clave.value for clave, _ in arbol.value]
    if len(claves) != len(set(claves)):
        return None, "campo repetido en la cabecera"
    return campos, None


def textos_de_cabecera(texto):
    """Cada texto de la cabecera ya interpretado, o None si no se puede interpretar. Sin cabecera, ninguno.

    Salen de los sucesos de YAML y no de los campos montados: así no se escapa ningún tipo, etiqueta ni campo repetido.
    """
    try:
        sucesos = list(yaml.parse(partir(texto)[0] or "", Loader=yaml.SafeLoader))
    except (yaml.YAMLError, ValueError, OverflowError):  # los dos últimos, por un escape fuera de Unicode
        return None
    return [suceso.value for suceso in sucesos if isinstance(suceso, yaml.ScalarEvent)]


def es_linea(valor):
    return isinstance(valor, str) and bool(valor.strip()) and "\n" not in valor.strip()


def es_lista_de(valor, vale):
    return isinstance(valor, list) and all(isinstance(elemento, str) and vale(elemento) for elemento in valor)


def es_tema(tema):
    return tema == tema.lower() and bool(re.fullmatch(r"[\w/-]+", tema)) and any(letra.isalpha() for letra in tema)


def es_relacion(valor):
    return valor is None or es_lista_de(valor, re.compile(rf"\[\[{SLUG}\]\]").fullmatch)


def es_url(valor):
    return isinstance(valor, str) and bool(re.fullmatch(r"https://[^\s/?#]+\S*", valor))


def es_fecha(valor):
    return type(valor) is datetime.date


def es_nombre_de_archivo(valor):
    """Solo el nombre: una ruta diría dónde guarda las cosas quien lo leyó."""
    return es_linea(valor) and not re.search(r"[/\\]", valor)


def leer_catalogo(seccion):
    """Los nombres de una lista de CATALOGO.md: `Áreas` o `Tipos`."""
    try:
        texto = leer(RAIZ / "CATALOGO.md")
    except (OSError, UnicodeDecodeError) as error:
        raise Rechazo(f"CATALOGO.md no se puede leer ({type(error).__name__}): sin él no se sabe qué áreas valen") from error
    partes = re.split(rf"^## {seccion}[ \t]*$", texto, maxsplit=1, flags=re.M)
    lista = re.split(r"^## ", partes[1], maxsplit=1, flags=re.M)[0] if len(partes) == 2 else ""
    if not (entradas := ENTRADA_DE_CATALOGO.findall(lista)):
        raise Rechazo(f"CATALOGO.md no trae ninguna entrada en «## {seccion}» (una por línea: - `nombre`: qué es)")
    return entradas


RELACIONES = ("requiere", "complementa", "alternativa_a")
SELLADOS = ("aprobado", "revisar")
# Los tipos son del código; las áreas, del catálogo, para que añadir una sea editarlo.
TIPOS = ("herramienta", "tecnica", "practica", "concepto", "advertencia")
# `solo-fuente` es el único respaldo sin una página con la que se comparó la nota.
SOLO_FUENTE = "solo-fuente"
RESPALDOS = ("oficial", "corroborado", SOLO_FUENTE)
CAMPOS_NOTA = {
    "title": es_linea,
    "area": lambda valor: valor in leer_catalogo("Áreas"),
    "tipo": lambda valor: valor in TIPOS,
    "tags": lambda valor: es_lista_de(valor, es_tema),
    "para_que": es_linea,
    "cuando_usar": es_linea,
    "cuando_no": es_linea,
    **dict.fromkeys(RELACIONES, es_relacion),
    "fuentes": lambda valor: es_lista_de(valor, FUENTE.fullmatch),
    "respaldo": lambda valor: valor in RESPALDOS,
    "contrastado": lambda valor: valor == SOLO_FUENTE or es_url(valor),
    **dict.fromkeys(SELLADOS, es_fecha),
}
CAMPOS_FICHA = {"title": es_linea, "canal": es_linea, "fecha": es_fecha, "url": es_url}
# Los que comparten las fichas de un documento y de una página: a una se le suma `archivo` y a la otra, `url`.
CAMPOS_DE_DOCUMENTO = {"title": es_linea, "autor": es_linea, "fecha": es_fecha, "consultado": es_fecha}


def revisar_campos(campos, reglas, terminos, opcionales=()):
    motivos = [f"campo «{nombrar(str(clave), terminos)}» no permitido" for clave in campos if clave not in reglas]
    for clave, vale in reglas.items():
        valor = campos.get(clave)
        if valor is None and clave in opcionales:
            continue
        if clave not in campos:
            motivos.append(f"falta el campo «{clave}»")
        elif clave not in RELACIONES and (valor in (None, []) or (isinstance(valor, str) and not valor.strip())):
            motivos.append(f"campo «{clave}» vacío")
        elif not vale(valor):
            motivos.append(f"campo «{clave}» con tipo o valor no permitido (ver FORMATO.md)")
    return motivos


def revisar_nota(campos, terminos, borrador=False):
    motivos = revisar_campos(campos, CAMPOS_NOTA, terminos, SELLADOS if borrador else ())
    if [clave for clave in campos if clave in CAMPOS_NOTA] != [clave for clave in CAMPOS_NOTA if clave in campos]:
        motivos.append("los campos no van en el orden de FORMATO.md")
    respaldo, contrastado = campos.get("respaldo"), campos.get("contrastado")
    if respaldo in RESPALDOS and CAMPOS_NOTA["contrastado"](contrastado):
        if (respaldo == SOLO_FUENTE) != (contrastado == SOLO_FUENTE):
            motivos.append(f"«respaldo» y «contrastado» no concuerdan: {SOLO_FUENTE} va en los dos o en ninguno")
    return motivos


def forma_corta(canal):
    """El canal sin su lema («Ana Inventada | Recetas»), o entero si no lleva o si lo que queda es demasiado corto."""
    canal = " ".join(canal.split())
    corta = SEPARA_LEMA.split(canal, maxsplit=1)[0]
    return corta if len(re.findall(r"[^\W_]", corta)) >= MINIMO_FORMA_CORTA else canal


def atribuye(parrafo, canal):
    """Si el párrafo dice «según <canal>», entero o en su forma corta, sin mirar mayúsculas, acentos ni espacios repetidos."""
    nombres = "|".join(re.escape(nombre) for nombre in map(aplanar, (canal, forma_corta(canal))) if nombre)
    entre = rf"(?:{SIN_CORTE}+[^\W_]+){{0,{PALABRAS_ENTRE}}}?{SIN_CORTE}*?"
    frase = rf"(?<![^\W_])segun{entre}{ABRE_NOMBRE}(?:{nombres}){CIERRA_NOMBRE}"
    return bool(nombres and re.search(frase, aplanar(parrafo)))


def revisar_atribucion(texto, campos, autores, terminos):
    """Una nota `solo-fuente` dice en su primer párrafo de quién es lo que cuenta: uno de `autores`, los de sus fichas."""
    if campos.get("respaldo") != SOLO_FUENTE:
        return []
    idea = re.split(r"\n[ \t]*\n", partir(texto)[1].strip(), maxsplit=1)[0]
    if any(atribuye(idea, autor) for autor in autores):
        return []
    # Primero se calla y luego se acorta: si el lema es privado, tampoco se dice el resto.
    frases = dict.fromkeys(f"«según {forma_corta(nombrar(autor, terminos))}»" for autor in autores)
    solo_documentos = fuentes_citadas(campos) and not videos_citados(campos)
    sin_nombre = "«según» y " + ("el autor o el título" if solo_documentos else "el canal") + " de su ficha"
    quien = " o ".join(frases) or sin_nombre
    return [f"la nota es {SOLO_FUENTE}: su primer párrafo tiene que decir {quien}"]


def citas_de(campos):
    """La coincidencia de cada cita bien escrita de `fuentes`."""
    fuentes = campos.get("fuentes")
    coincidencias = [FUENTE.fullmatch(str(fuente)) for fuente in fuentes] if isinstance(fuentes, list) else []
    return [coincidencia for coincidencia in coincidencias if coincidencia]


def fuentes_citadas(campos):
    return {cita["video"] or cita["documento"] for cita in citas_de(campos)}


def videos_citados(campos):
    return {cita["video"] for cita in citas_de(campos) if cita["video"]}


def es_video(fuente):
    return bool(re.fullmatch(ID_VIDEO, fuente))


def revisar_slug(slug):
    """Con esa forma, un [[…]] no diría si lleva a una nota o a un documento."""
    if re.fullmatch(ID_DOCUMENTO, slug):
        return ["el nombre de una nota no puede tener la forma del id de un documento (doc-… o web-…)"]
    return []


# Contenido: privacidad, enlaces y copia


def palabras(texto):
    limpio = MARCA_DE_TIEMPO.sub(" ", LUGAR.sub("", sin_acentos(texto))).replace("'", "").replace("’", "")
    return re.findall(r"[^\W_]+", limpio)


def corrido(texto):
    """El texto de una fuente como se leía en el original: sin lugares, minutos ni barras, y con y sin sus títulos."""
    sin_lugares = re.sub(r"^\[\d{1,3}(?::\d\d){1,2}\] ", "", LUGAR.sub("", texto), flags=re.M)
    seguido = BARRA_DE_CELDA.sub("", sin_lugares)
    return [seguido, re.sub(r"^#.*\n?", "", seguido, flags=re.M)]


def tramos(texto, largo):
    lista = palabras(texto)
    return {tuple(lista[i : i + largo]) for i in range(len(lista) - largo + 1)}


def alias_de(enlace):
    """Lo que se lee de un [[…]]: lo que va tras `|`, o nada."""
    return " " + " ".join(re.split(r"\\?\|", enlace[1], maxsplit=1)[1:]) + " "


def escrito_en(enlace):
    """Todo lo de un [[…]], sin el destino si es una nota o una fuente: enlazar lo mismo no es copiar."""
    destino = re.split(r"\\?[|#]", enlace[1], maxsplit=1)[0]
    es_nombre = re.fullmatch(rf"{SLUG}|{ID_VIDEO}", destino.strip())
    return f" {enlace[1].removeprefix(destino) if es_nombre else enlace[1]} "


def lecturas(texto):
    """El texto sin URL, con lo que se lee de sus enlaces y con todo lo escrito en ellos.

    Hacen falta las dos: lo que no se ve, metido en medio, partiría una frase que sí se lee.
    """
    return dict.fromkeys(URL.sub(" ", ENLACE.sub(texto_de, texto)) for texto_de in (alias_de, escrito_en))


def partes_de(texto):
    """Lo que se compara por separado con lo privado: el cuerpo, cada texto de la cabecera y sus comentarios."""
    texto = texto.removeprefix("\ufeff").replace("\r\n", "\n")
    cabecera, cuerpo = partir(texto)
    sueltas = [cuerpo]
    if cabecera is not None:
        textos = textos_de_cabecera(texto)
        if textos is None:
            sueltas.append(cabecera)
        else:
            # Los nombres de campo no son texto; una clave inventada, sí.
            sueltas += [parte for parte in textos if parte not in CAMPOS_NOTA and parte not in CAMPOS_FICHA]
            sueltas += re.findall(r"(?:^|\s)#(.*)", cabecera)
    return [lectura for parte in sueltas for lectura in lecturas(parte)]


def transcripcion(video):
    """El texto hablado del video, sin los títulos de capítulo, o None si no está disponible."""
    try:
        texto = leer(carpeta_de_datos() / "trabajo" / video / "transcript.md")
    except (OSError, UnicodeDecodeError):
        return None
    partes = re.split(r"^## Transcript[ \t]*$", texto, maxsplit=1, flags=re.M)
    hablado = "\n".join(linea for linea in partes[-1].split("\n") if not linea.startswith("#"))
    return hablado if len(partes) == 2 and palabras(hablado) else None


def revisar_ocultos(texto):
    """Dónde hay caracteres que no se ven, escritos tal cual o como escape de YAML (`\\e`, `\\u202E`)."""
    hallados = [(n, letra) for n, linea in enumerate(texto.split("\n"), 1) for letra in linea if es_oculto(letra)]
    try:
        for token in yaml.scan(partir(texto)[0] or "", Loader=yaml.SafeLoader):
            if isinstance(token, yaml.ScalarToken):
                linea = token.start_mark.line + 2
                hallados += [(linea, letra) for letra in token.value if es_oculto(letra)]
    except (yaml.YAMLError, ValueError):
        pass  # `leer_cabecera` ya rechaza ese YAML; las líneas tal cual están miradas arriba.
    return [f"línea {n}: carácter oculto U+{ord(letra):04X}" for n, letra in dict.fromkeys(hallados)]


def revisar_textos(texto, terminos, sin_correos, ruta=""):
    """Lo que no puede estar en un archivo: ni en su nombre, ni tal como está escrito, ni en su cabecera ya interpretada."""
    textos = [ruta, texto, *(textos_de_cabecera(texto) or [])]
    motivos = [motivo for parte in textos for motivo in privado(parte, terminos)]
    if sin_correos and any(CORREO.search(parte) for parte in textos):
        motivos.append("contiene un correo")
    return list(dict.fromkeys(motivos))


def revisar_contenido(ruta, texto, terminos, original=None):
    """`original` es el archivo tal como está escrito, si `texto` ya no tiene sus mismas líneas."""
    return revisar_ocultos(original or texto) + revisar_textos(texto, terminos, terminos.personales, ruta)


def sin_codigo(texto):
    """El texto sin sus bloques ni tramos de código: ahí un [[…]] no es un enlace, como en Obsidian."""
    fuera, bloque = [], None
    for linea in texto.split("\n"):
        if bloque:
            cierre, en_cita = bloque
            if not en_cita or linea.lstrip().startswith(">"):
                if cierre.fullmatch(linea):
                    bloque = None
                continue
            bloque = None  # se acabó la cita, y con ella su bloque
        if apertura := ABRE_BLOQUE.match(linea):
            cita, marca = apertura.groups()
            margen = r"[ \t]*(?:>[ \t]*)+" if cita else r"[ \t]*"
            bloque = re.compile(rf"{margen}{marca[0]}{{{len(marca)},}}[ \t]*"), bool(cita)
        else:
            fuera.append(CODIGO_EN_LINEA.sub(" ", linea))
    return "\n".join(fuera)


def enlazados(texto, campos):
    """El destino de cada [[…]] de una nota o una ficha."""
    cabecera, cuerpo = partir(texto)
    # Por separado: un bloque abierto en la cabecera no puede tapar el cuerpo.
    for parte in [cabecera or "", cuerpo, *valores(campos)]:
        for enlace in ENLACE.findall(sin_codigo(parte)):
            yield re.split(r"\\?[|#]", enlace, maxsplit=1)[0].strip()


def revisar_enlaces(texto, campos, destinos, borradores, terminos):
    motivos = []
    for destino in enlazados(texto, campos):
        if destino in destinos:
            continue
        oculto = nombrar(destino, terminos)
        if destino in borradores:
            motivos.append(f"el enlace [[{oculto}]] apunta a un borrador")
        else:
            motivos.append(f"enlace roto [[{oculto}]]")
    return list(dict.fromkeys(motivos))


def lectura_terminada(fuente):
    """El `texto.md` de una lectura de `leer.py` que terminó, o None."""
    carpeta = carpeta_de_datos() / "trabajo" / fuente
    try:
        if json.loads(leer(carpeta / "documento.json"))["terminado"] is not True:
            return None
        return leer(carpeta / "texto.md")
    except (OSError, ValueError, KeyError, TypeError):
        return None


def texto_de_fuente(fuente):
    """Con lo que se compara la copia: lo hablado de un video o los párrafos de un documento. None si no está."""
    if es_video(fuente):
        return transcripcion(fuente)
    if (texto := lectura_terminada(fuente)) is None:
        return None
    # Los títulos, antes que los lugares: un párrafo puede empezar por «#» y, ya sin su lugar, parecería uno.
    sin_titulos = re.sub(r"^#.*\n?", "", texto, flags=re.M)
    return BARRA_DE_CELDA.sub("", LUGAR.sub("", sin_titulos))


class Clase(NamedTuple):
    """Lo que cambia entre un video, un archivo y una página al citarlos. En los avisos, `{}` es su id."""

    que: str  # cómo se llama
    ficha: dict  # sus campos y lo que vale en cada uno
    opcionales: tuple
    para_segun: tuple  # los campos de la ficha que pueden nombrarlo en «según», por preferencia
    copiada: str  # de dónde salen las palabras copiadas
    falta: str  # lo que no está y un borrador necesita
    sin_comprobar: str  # lo que no se pudo mirar en lo ya publicado
    titulo_citable: bool = False  # repetir su título entero no es copiar


VIDEO = Clase(
    "video",
    CAMPOS_FICHA,
    (),
    ("canal",),
    "de la transcripción del video {}",
    "la transcripción del video {}",
    "sin transcripción del video {}, no se comprobó la copia",
)
ARCHIVO = Clase(
    "documento",
    {**CAMPOS_DE_DOCUMENTO, "archivo": es_nombre_de_archivo},
    ("autor", "fecha"),
    ("autor", "title"),
    "del documento {}",
    "el texto del documento {}",
    "sin el texto del documento {}, no se comprobó la copia ni los lugares",
    titulo_citable=True,
)
PAGINA = ARCHIVO._replace(ficha={**CAMPOS_DE_DOCUMENTO, "url": es_url})


def clase_de(fuente):
    """La forma del id decide."""
    if es_video(fuente):
        return VIDEO
    return ARCHIVO if fuente.startswith("doc-") else PAGINA


def nombre_para_segun(fuente, ficha):
    """Cómo lo nombra una nota `solo-fuente`, según su ficha. None si no lo dice."""
    for campo in clase_de(fuente).para_segun:
        if es_linea(valor := (ficha or {}).get(campo)):
            return valor.strip()
    return None


def mencion(fuente, terminos):
    """El id de una fuente en un aviso: el de un documento lleva el nombre de su archivo o su título."""
    return fuente if es_video(fuente) else nombrar(fuente, terminos)


def sin_citas(texto, vale):
    """El texto sin las citas a un documento de su campo `fuentes` para las que `vale(cita)`.

    Cuenta el campo y no lo escrito: la misma cita en otro campo o en el cuerpo se queda.
    """
    if (partes := PARTES.match(texto)) is None:
        return texto
    cabecera = partes[1]
    try:
        arbol = yaml.compose(cabecera, Loader=yaml.SafeLoader)
        con_alias = any(isinstance(token, yaml.AliasToken) for token in yaml.scan(cabecera, Loader=yaml.SafeLoader))
    except (yaml.YAMLError, ValueError, OverflowError):
        return texto
    # Con un alias, lo escrito en `fuentes` puede ser también el valor de otro campo: no se quita nada.
    if con_alias or not isinstance(arbol, yaml.MappingNode):
        return texto
    listas = [valor for clave, valor in arbol.value if clave.value == "fuentes" and isinstance(valor, yaml.SequenceNode)]
    # De atrás adelante, para no mover las posiciones que dio YAML.
    for nodo in reversed([nodo for lista in listas for nodo in lista.value if isinstance(nodo, yaml.ScalarNode)]):
        cita = FUENTE.fullmatch(nodo.value)
        if cita and cita["documento"] and vale(cita):
            inicio, fin = nodo.start_mark.index, nodo.end_mark.index
            # Queda una cadena vacía, para que siga siendo YAML. Un bloque (`|-`) acaba en su salto de línea.
            salto = "\n" if cabecera[inicio:fin].endswith("\n") else ""
            cabecera = f"{cabecera[:inicio]}''{salto}{cabecera[fin:]}"
    return texto[: partes.start(1)] + cabecera + texto[partes.end(1) :]


def comparable(texto):
    """Lo de una nota o una ficha que se compara con sus fuentes: tal como está escrito y cada valor de su cabecera.

    El lugar de un documento citado en `fuentes` es un título suyo: escribirlo ahí no es copiar.
    """
    propio = sin_citas(texto, lambda cita: True)
    return [propio, *valores(leer_cabecera(propio)[0])]


def tramos_del_titulo(fuente):
    """Los tramos que caben enteros en el título que `leer.py` sacó del documento: repetirlos no es copiar."""
    if not clase_de(fuente).titulo_citable:
        return set()
    try:
        titulo = json.loads(leer(carpeta_de_datos() / "trabajo" / fuente / "ficha.json"))["title"]
    except (OSError, ValueError, KeyError, TypeError):
        return set()  # sin saber cuál es, se compara todo
    return tramos(titulo, TRAMO_COPIADO) if es_linea(titulo) else set()


def revisar_copia(texto, fuentes, terminos):
    """(motivos de copia, fuentes sin texto con el que comparar)."""
    propios = [tramos(parte, TRAMO_COPIADO) for parte in comparable(texto)]
    motivos, sin_texto = [], []
    for fuente in sorted(fuentes):
        original = texto_de_fuente(fuente)
        if original is None:
            sin_texto.append(fuente)
        else:
            suyos = tramos(original, TRAMO_COPIADO) - tramos_del_titulo(fuente)
            if any(propio & suyos for propio in propios):
                copiada = clase_de(fuente).copiada.format(mencion(fuente, terminos))
                motivos.append(f"copia {TRAMO_COPIADO} o más palabras seguidas {copiada}")
    return motivos, sin_texto


def tiene_lugar(texto, lugar):
    """Si ese lugar encabeza algún párrafo del documento."""
    return lugar in LUGAR.findall(texto)


def revisar_lugares(raiz, campos, terminos):
    """Un lugar citado tiene que encabezar un párrafo de su documento. Sin el texto no se mira: lo dice `revisar_copia`."""
    motivos = []
    for cita in citas_de(campos):
        if (fuente := cita["documento"]) is None or (texto := lectura_terminada(fuente)) is None:
            continue
        lugar = cita["lugar"]
        if tiene_lugar(texto, lugar):
            continue
        # De una fuente privada, en la raíz pública no se enseña ni el id ni el lugar.
        callar = not raiz.privada and destino_de(fuente, raiz.repo) == PRIVADO
        dicho = "«oculto»" if callar or nombrar(lugar, terminos) != lugar else f"«{lugar}»"
        quien = "«oculto»" if callar else nombrar(fuente, terminos)
        motivos.append(f"el lugar {dicho} no está en el documento {quien}")
    return motivos


def revisar_largo(texto):
    lineas = len(texto.splitlines())
    return [f"tiene {lineas} líneas; el tope es {MAX_LINEAS}"] if lineas > MAX_LINEAS else []


def revisar_ficha(fuente, texto, campos, motivo, terminos):
    if campos is None:
        return [motivo, *revisar_contenido("", texto, terminos)]
    clase = clase_de(fuente)
    motivos = revisar_campos(campos, clase.ficha, terminos, clase.opcionales)
    if not LISTA_DE_FICHA.fullmatch(partir(texto)[1]):
        motivos.append("la ficha solo lleva cabecera: la lista de notas la escribe cerebro.py")
    return motivos + revisar_contenido("", texto, terminos)


# Las dos raíces


def las_raices():
    """La pública y la privada. Cada orden las resuelve una vez y pasa la suya como argumento."""
    return raiz_publica(RAIZ), raiz_privada(RAIZ)


def terminos_de(raiz, privada):
    """Lo que no puede aparecer en las notas de `raiz`. En la privada no se mira `privadas.txt` ni ella misma."""
    if raiz.privada:
        return EN_PRIVADA
    lista = tuple(cargar_privadas())
    material = material_privado(privada)

    @functools.cache  # el historial privado repite las mismas citas
    def es_publico(fuente, lugar):
        """El título de un apartado de una página pública no es privado porque una nota privada lo cite."""
        if destino_de(fuente, raiz.repo) != PUBLICO:
            return False
        return (texto := lectura_terminada(fuente)) is not None and tiene_lugar(texto, lugar)

    textos = [sin_citas(texto, lambda cita: es_publico(cita["documento"], cita["lugar"])) for texto in material.textos]
    privados = {tramo for texto in textos for parte in partes_de(texto) for tramo in tramos(parte, TRAMO_PRIVADO)}
    return Terminos(
        lista,
        nombres=como_palabra(material.nombres) if material.nombres else None,
        tramos=sin_lo_publicado(raiz, privados),
    )


def sin_lo_publicado(publica, privados):
    """Quita los tramos que ya están en alguna rama remota conocida: eso ya era público."""
    if not privados:
        return frozenset()
    conocidos = git(publica, "rev-list", "--objects", "--remotes").decode(errors="replace")
    for tipo, datos in objetos(publica, [linea.split()[0] for linea in conocidos.splitlines()]):
        if tipo == "tree":
            continue
        texto = datos.decode(errors="replace")
        if tipo != "blob":  # de un commit o una etiqueta, el mensaje
            texto = texto.partition("\n\n")[2]
        for parte in partes_de(texto):
            privados -= tramos(parte, TRAMO_PRIVADO)
        if not privados:
            break
    return frozenset(privados)


def nombres_en(raiz):
    """Los nombres de sus notas y sus borradores."""
    return {ruta.stem for carpeta in ("conocimientos", "borradores") for ruta in (raiz.carpeta / carpeta).glob("*.md")}


def exigir_sin_repetir(publica, privada, slugs=None):
    """Un nombre en las dos raíces es un fallo: no se sabría cuál es cuál. Con `slugs`, solo se miran esos."""
    repetidos = nombres_en(publica) & nombres_en(privada)
    if slugs is not None:
        repetidos &= set(slugs)
    if repetidos:
        raise Rechazo(
            *(
                f"{nombrar(nombre, EN_PRIVADA)}: está en las dos raíces, la pública y la privada: cambia uno"
                for nombre in sorted(repetidos)
            )
        )


def raiz_de_fuente(publica, privada, fuente):
    """La raíz de lo que sale de una fuente, según su destino de ahora. Ante la duda, la privada."""
    return privada if destino_de(fuente, publica.repo) == PRIVADO else publica


def raiz_de(publica, privada, carpeta, slug):
    """La raíz donde está `carpeta/slug.md`. Si no está en ninguna, no se elige una por defecto."""
    if not re.fullmatch(SLUG, slug):
        raise Rechazo(f"slug mal formado: {nombrar(slug, Terminos())}")
    exigir_sin_repetir(publica, privada, [slug])
    for raiz in (publica, privada):
        if (raiz.carpeta / carpeta / f"{slug}.md").is_file():
            return raiz
    que = "el borrador" if carpeta == "borradores" else "la nota"
    raise Rechazo(f"{carpeta}/{nombrar(slug, Terminos())}.md: no existe {que}")


def aparece_en_el_ultimo_commit(repo, nombre):
    """Si `nombre` está ya, como palabra entera, en una ruta o un archivo del último commit público."""
    publica = raiz_publica(repo)
    entradas = [entrada for entrada in git(publica, "ls-tree", "-r", "-z", "HEAD").split(b"\0") if entrada]
    rutas = [entrada.split(b"\t", 1)[1] for entrada in entradas]
    blobs = [campos[2] for campos in (entrada.split(b"\t", 1)[0].decode().split() for entrada in entradas) if campos[1] == "blob"]
    patron = como_palabra([nombre])
    textos = [*rutas, *(datos for _, datos in objetos(publica, blobs))]
    return any(patron.search(sin_acentos(texto.decode(errors="replace"))) for texto in textos)


def como_palabra(nombres):
    """El patrón que halla cualquiera de esos nombres como palabra entera: con `[\\w-]` pegado es otra palabra."""
    alternativas = "|".join(sorted((re.escape(sin_acentos(nombre)) for nombre in nombres), key=len, reverse=True))
    return re.compile(rf"(?<![\w-])(?:{alternativas})(?![\w-])")


def enlazables_de_fuera(raiz):
    """Las notas de la otra raíz a las que puede enlazar: una privada, a las públicas; una pública, a ninguna."""
    return {ruta.stem for ruta in (raiz.repo / "conocimientos").glob("*.md")} if raiz.privada else set()


def revisar_fuentes(raiz, fuentes):
    """Lo que sale de una fuente privada no puede acabar en la raíz pública."""
    if raiz.privada or all(destino_de(fuente, raiz.repo) != PRIVADO for fuente in fuentes):
        return []
    return ["cita una fuente privada: una nota pública no puede"]


def fuentes_nombradas(texto, campos):
    """Las de `fuentes` y las que enlaza el cuerpo: lo que se sabe de qué fuentes habla una nota al mandarla."""
    return {destino for destino in enlazados(texto, campos or {}) if re.fullmatch(rf"{ID_VIDEO}|{ID_DOCUMENTO}", destino)}


def exigir_sin_nada_privado(raiz, privada, enviadas):
    """Que nada de lo que se va a mandar con algo público, `{ruta: texto}`, nombre algo que ahora es privado."""
    if raiz.privada:
        return
    # Bastan los nombres: `terminos_de` leería además todo el historial público.
    nombres = material_privado(privada).nombres
    terminos = Terminos(nombres=como_palabra(nombres) if nombres else None)

    def nombra(*textos):
        return bool(terminos.nombres) and any(terminos.nombres.search(sin_acentos(texto)) for texto in textos)

    def viaja_algo_privado(texto):
        campos = leer_cabecera(texto)[0] or {}
        # También la cabecera ya interpretada, que es la que va en el índice; y un id desconocido, que no está entre los nombres.
        return nombra(texto, *valores(campos)) or revisar_fuentes(raiz, fuentes_nombradas(texto, campos))

    halladas = [ruta for ruta, texto in sorted(enviadas.items()) if nombra(ruta.stem) or viaja_algo_privado(texto)]
    if not halladas:
        return
    salidas = []
    for ruta in halladas:
        nombre = nombrar(f"{ruta.parent.name}/{ruta.name}", terminos)
        salidas.append(f"- {nombre}: corrige o borra ese borrador" if ruta.parent.name == "borradores" else f"- {nombre}")
    # Todas las publicadas, viajen o no: quitar solo unas reescribiría el índice o una ficha con lo de las demás.
    publicadas = leer_publicadas(raiz, Terminos())[0]
    a_quitar = [slug for slug, (_, texto) in sorted(publicadas.items()) if nombra(slug) or viaja_algo_privado(texto)]
    dichas = [slug for slug in a_quitar if nombrar(slug, terminos) == slug]
    calladas = len(a_quitar) - len(dichas)
    if dichas:
        salidas.append(
            "Las publicadas que nombran algo privado, viajen o no aquí, se quitan juntas, en una sola orden:"
            f" uv run scripts/cerebro.py quitar {' '.join(dichas)}"
        )
    if calladas:
        como = "añade su nombre a esa orden" if dichas else "quítalas juntas con uv run scripts/cerebro.py quitar <nombre>"
        salidas.append(
            f"Publicadas cuyo nombre es algo privado, que aquí no se repite: {calladas}. Búscalas en conocimientos/ y {como}"
        )
    raise Rechazo(
        "\n".join(
            [
                "no se consulta ni se gasta nada: esto es público, nombra algo que ahora es privado (enlaza una nota privada"
                " o cita una fuente privada, aunque sea sin enlace) y viajaría en la petición:",
                *salidas,
                "O, si es una fuente y puede ser pública: uv run scripts/cerebro.py destino <id> publico",
            ]
        )
    )


def exigir_sin_enlaces_privados(privada, slugs):
    """Quitar una nota pública que una privada enlaza dejaría la privada con el enlace roto."""
    for ruta in sorted((privada.carpeta / "conocimientos").glob("*.md")):
        texto = leer(ruta)
        enlaza = set(enlazados(texto, leer_cabecera(texto)[0] or {}))
        if slug := next((slug for slug in slugs if slug in enlaza), None):
            raise Rechazo(
                f"conocimientos/{slug}.md: la enlaza una nota privada; quita antes ese enlace (busca [[{slug}]]"
                " en privado/conocimientos/)"
            )


def revisar_nombre_privado(raiz, slug):
    """Un nombre privado no puede ser una palabra corriente ni algo que ya se publicó: el push lo vigila."""
    if "-" not in slug:
        return ["el nombre de una nota privada tiene dos palabras o más"]
    if aparece_en_el_ultimo_commit(raiz.repo, slug):
        return ["el nombre de una nota privada ya aparece en el repo público"]
    return []


# Las notas de una raíz


def atajos(raiz, terminos):
    rutas = [raiz.carpeta / "INDICE.md", *(raiz.carpeta / carpeta for carpeta in CARPETAS)]
    rutas += [ruta for carpeta in CARPETAS for ruta in (raiz.carpeta / carpeta).rglob("*")]
    return [
        f"{raiz.prefijo}{nombrar(str(ruta.relative_to(raiz.carpeta)), terminos)}: es un enlace simbólico"
        for ruta in rutas
        if ruta.is_symlink()
    ]


def archivos_de(raiz, carpeta, patron, terminos):
    """([(nombre, ruta)], fallos) de los Markdown publicados en una carpeta."""
    validos, fallos = [], []
    for ruta in sorted((raiz.carpeta / carpeta).glob("*")):
        # Los ocultos (.gitkeep, ajustes de Obsidian) no son notas; si se suben, los revisa el control del push.
        if ruta.name.startswith("."):
            continue
        if ruta.is_file() and ruta.suffix == ".md" and re.fullmatch(patron, ruta.stem):
            validos.append((ruta.stem, ruta))
        else:
            fallos.append(f"{raiz.prefijo}{carpeta}/{nombrar(ruta.name, terminos)}: nombre o tipo de archivo no permitido")
    return validos, fallos


def leer_publicadas(raiz, terminos):
    """({slug: (campos, texto)}, fallos de nombre o de cabecera)."""
    archivos, fallos = archivos_de(raiz, "conocimientos", SLUG, terminos)
    notas = {}
    for slug, ruta in archivos:
        etiqueta = raiz.prefijo + nombrar(f"conocimientos/{slug}.md", terminos)
        try:
            texto = leer(ruta)
        except UnicodeDecodeError:
            fallos.append(f"{etiqueta}: no es texto UTF-8")
            continue
        campos, motivo = leer_cabecera(texto)
        motivos = [motivo] if campos is None else revisar_nota(campos, terminos)
        fallos += [f"{etiqueta}: {motivo}" for motivo in revisar_slug(slug) + motivos]
        notas[slug] = (None if motivos else campos, texto)
    return notas, fallos


def generar_indice(notas):
    areas = {}
    for slug, (campos, _) in sorted(notas.items()):
        # Solo se marca lo que no se comparó con ninguna página: quien lee el índice no abre la nota.
        marca = f" · {SOLO_FUENTE}" if campos["respaldo"] == SOLO_FUENTE else ""
        areas.setdefault(campos["area"], []).append(
            f"- [[{slug}]] ({campos['tipo']} · {', '.join(campos['tags'])}{marca}): {campos['para_que'].strip()}"
            f" · Cuándo usar: {campos['cuando_usar'].strip()}\n"
        )
    bloques = [f"\n## {area}\n\n{''.join(lineas)}" for area, lineas in sorted(areas.items())]
    aviso = "# Índice\n\n<!-- Lo genera scripts/cerebro.py. No se edita a mano. -->\n"
    return aviso + ("".join(bloques) or "\nTodavía no hay notas.\n")


def generar_ficha(cabecera, fuente, notas):
    """La ficha de una fuente con la lista de las notas que la citan."""
    lista = "".join(f"- [[{nota}]]\n" for nota, (datos, _) in sorted(notas.items()) if fuente in fuentes_citadas(datos))
    return f"---\n{cabecera}---\n\n## Notas\n\n{lista}".encode()


# Publicar


def seis_meses_despues(fecha):
    anios, mes = divmod(fecha.month - 1 + 6, 12)
    anio, mes = fecha.year + anios, mes + 1
    return fecha.replace(year=anio, month=mes, day=min(fecha.day, calendar.monthrange(anio, mes)[1]))


def sellar(texto, campos):
    """La nota tal como se publicará: la del borrador con sus dos fechas al final de la cabecera."""
    cabecera, cuerpo = partir(texto)
    hoy = datetime.date.today()
    revisar = campos.get("revisar") or seis_meses_despues(hoy)
    sellado = f"---\n{SELLOS.sub('', cabecera)}aprobado: {hoy}\nrevisar: {revisar}\n---\n{cuerpo}"
    return sellado if sellado.endswith("\n") else f"{sellado}\n"


def leer_borrador(raiz, slug, terminos):
    """(bytes, texto, campos) del borrador, tras las comprobaciones sin las que no tiene sentido seguir."""
    if not re.fullmatch(SLUG, slug):
        raise Rechazo(f"slug mal formado: {nombrar(slug, terminos)}")
    if fallos := atajos(raiz, terminos):
        raise Rechazo(*fallos)
    ruta = raiz.carpeta / "borradores" / f"{slug}.md"
    etiqueta = raiz.prefijo + nombrar(f"borradores/{slug}.md", terminos)
    if not ruta.is_file():
        raise Rechazo(f"{etiqueta}: no existe el borrador")
    datos = ruta.read_bytes()
    try:
        texto = decodificar(datos)
    except UnicodeDecodeError as error:
        raise Rechazo(f"{etiqueta}: no es texto UTF-8") from error
    campos, motivo = leer_cabecera(texto)
    if campos is None:
        motivos = [motivo, *revisar_contenido(f"{slug}.md", texto, terminos)]
        raise Rechazo(*(f"{etiqueta}: {motivo}" for motivo in motivos))
    return datos, texto, campos


def perdido(anterior, nuevo, terminos):
    """Lo que un borrador deja atrás al reemplazar una nota publicada y solo puede decidir la persona (FORMATO.md)."""
    motivos = [
        f"pierde la fuente {nombrar(fuente, terminos)}"
        for fuente in dict.fromkeys(anterior["fuentes"])
        if fuente not in nuevo["fuentes"]
    ]
    for relacion in RELACIONES:
        motivos += [
            f"pierde de «{relacion}» el enlace {nombrar(enlace, terminos)}"
            for enlace in dict.fromkeys(anterior[relacion] or [])
            if enlace not in (nuevo[relacion] or [])
        ]
    antes, despues = anterior["respaldo"], nuevo["respaldo"]
    if RESPALDOS.index(despues) > RESPALDOS.index(antes):  # van de más a menos
        motivos.append(f"baja «respaldo» de {antes} a {despues}")
    return motivos


def lineas_ausentes(anterior, nuevo, terminos):
    """Las líneas del cuerpo anterior que ya no están en el nuevo. Cambiar de sitio o de sangría no es perderlas."""
    quedan = {linea.strip() for linea in partir(nuevo)[1].split("\n")}
    lineas = (linea.strip() for linea in partir(anterior)[1].split("\n"))
    return [nombrar(linea, terminos) for linea in lineas if linea and linea not in quedan]


def avisos_de_reemplazo(perdidas, ausentes):
    avisos = [f"aviso: al reemplazar la nota publicada, {perdida}" for perdida in perdidas]
    if ausentes:
        avisos.append(f"aviso: líneas del cuerpo anterior que ya no están ({len(ausentes)}):")
        avisos += [f"  > {linea}" for linea in ausentes]
    return avisos


def preparar(raiz, slug, terminos):
    """Valida un borrador y devuelve todo lo que publicaría `aprobar`: los bytes exactos de cada archivo."""
    datos, texto, campos = leer_borrador(raiz, slug, terminos)
    motivos = revisar_slug(slug) + revisar_nota(campos, terminos, borrador=True)
    if raiz.privada:
        motivos += revisar_nombre_privado(raiz, slug)
    if POR_UNIR.search(partir(texto)[1]):
        motivos.append(f"tiene la sección «## {TITULO_POR_UNIR}»: falta unirla con el resto de la nota")
    final = texto
    if not motivos:
        final = sellar(texto, campos)
        sellados, _ = leer_cabecera(final)
        if sellados is None or {**sellados, **dict.fromkeys(SELLADOS)} != {**campos, **dict.fromkeys(SELLADOS)}:
            motivos.append("no se pueden añadir las fechas a esta cabecera: escríbela como en FORMATO.md")

    publicadas, fallos = leer_publicadas(raiz, terminos)
    anterior = publicadas.get(slug, (None, None))[0]
    citados = fuentes_citadas(campos)
    nuevas, propias = raiz.carpeta / "borradores" / "fuentes", raiz.carpeta / "fuentes"
    con_ficha_nueva = {fuente for fuente in citados if (nuevas / f"{fuente}.md").is_file()}
    destinos = set(publicadas) | {slug} | con_ficha_nueva | {ruta.stem for ruta in propias.glob("*.md")}
    destinos |= enlazables_de_fuera(raiz)
    borradores = {ruta.stem for ruta in (raiz.carpeta / "borradores").glob("*.md")}
    fichas, retirar, autores = {}, [raiz.carpeta / "borradores" / f"{slug}.md"], []
    for fuente in sorted(citados | fuentes_citadas(anterior or {})):
        nueva = nuevas / f"{fuente}.md"
        ruta = nueva if fuente in con_ficha_nueva else propias / f"{fuente}.md"
        etiqueta = raiz.prefijo + nombrar(str(ruta.relative_to(raiz.carpeta)), terminos)
        if not ruta.is_file():
            if fuente in citados:
                fallos.append(f"{etiqueta}: falta la ficha del {clase_de(fuente).que} (borradores/fuentes/)")
            continue
        texto_ficha = leer(ruta)
        campos_ficha, motivo = leer_cabecera(texto_ficha)
        problemas = revisar_ficha(fuente, texto_ficha, campos_ficha, motivo, terminos)
        # Solo la cabecera: la lista de notas de la ficha se genera de nuevo.
        problemas += revisar_enlaces(partir(texto_ficha)[0] or "", campos_ficha, destinos, borradores, terminos)
        if fuente in citados:
            problemas += revisar_copia(texto_ficha, [fuente], terminos)[0]
            if autor := nombre_para_segun(fuente, campos_ficha):
                autores.append(autor)
        fallos += [f"{etiqueta}: {problema}" for problema in problemas]
        fichas[fuente] = partir(texto_ficha)[0]
        if ruta == nueva:
            retirar.append(nueva)

    copiados, sin_texto = revisar_copia(final, citados, terminos)
    motivos += revisar_fuentes(raiz, citados)
    motivos += revisar_lugares(raiz, campos, terminos)
    motivos += revisar_largo(final)
    motivos += revisar_atribucion(final, campos, autores, terminos)
    motivos += revisar_contenido(f"{slug}.md", final, terminos, original=texto)
    motivos += revisar_enlaces(final, campos, destinos, borradores, terminos)
    motivos += copiados
    motivos += [f"falta {clase_de(f).falta.format(mencion(f, terminos))}: no se puede aprobar" for f in sin_texto]
    motivos += privado(f"nota: {campos.get('title')}", terminos)  # el mensaje de su commit, antes de que exista
    etiqueta = raiz.prefijo + nombrar(f"borradores/{slug}.md", terminos)
    fallos = [f"{etiqueta}: {motivo}" for motivo in dict.fromkeys(motivos)] + fallos
    if fallos:
        raise Rechazo(*fallos)

    notas = {**publicadas, slug: (leer_cabecera(final)[0], final)}
    archivos = {f"conocimientos/{slug}.md": final.encode()}
    for fuente, cabecera in fichas.items():
        archivos[f"fuentes/{fuente}.md"] = generar_ficha(cabecera, fuente, notas)
    archivos["INDICE.md"] = generar_indice(notas).encode()
    revisar_generados(raiz, archivos, terminos)
    perdidas, ausentes = [], []
    if anterior:
        perdidas = perdido(anterior, campos, terminos)
        ausentes = lineas_ausentes(publicadas[slug][1], final, terminos)
    return {
        "archivos": archivos,
        "avisos": temas_sin_usar(campos["tags"], publicadas, terminos),
        "perdidas": perdidas,
        "avisos_de_reemplazo": avisos_de_reemplazo(perdidas, ausentes),
        "retirar": retirar,
        "reemplaza": anterior is not None,
        "titulo": campos["title"].strip(),
        "borrador": datos,
        "contrastado": campos["contrastado"],
        "citadas": citados,
    }


def temas_sin_usar(temas, publicadas, terminos):
    """Un aviso por cada tema que ninguna nota publicada usa: puede ser otra forma de escribir uno que ya hay."""
    usados = sorted({tema for campos, _ in publicadas.values() if campos for tema in campos["tags"]})
    avisos = []
    for tema in dict.fromkeys(temas):
        if tema not in usados:
            parecidos = ", ".join(nombrar(otro, terminos) for otro in difflib.get_close_matches(tema, usados))
            aviso = f"aviso: el tema «{nombrar(tema, terminos)}» no lo usa ninguna nota publicada"
            avisos.append(f"{aviso}; parecidos: {parecidos}" if parecidos else aviso)
    return avisos


def preparar_retirada(raiz, slugs, terminos):
    """({ruta: bytes, o None si se borra}, el título de cada una) de lo que cambia `quitar` esas notas, todas a la vez."""
    if fallos := atajos(raiz, terminos):
        raise Rechazo(*fallos)
    notas, fallos = leer_publicadas(raiz, terminos)
    if fallos:
        raise Rechazo(*fallos)
    quitadas = [notas.pop(slug)[0] for slug in slugs]

    archivos = {f"conocimientos/{slug}.md": None for slug in slugs}
    for fuente in sorted(set().union(*map(fuentes_citadas, quitadas))):
        ruta = raiz.carpeta / "fuentes" / f"{fuente}.md"
        if not ruta.is_file():
            continue
        if not any(fuente in fuentes_citadas(datos) for datos, _ in notas.values()):
            archivos[f"fuentes/{fuente}.md"] = None
        elif (cabecera := partir(leer(ruta))[0]) is not None:
            archivos[f"fuentes/{fuente}.md"] = generar_ficha(cabecera, fuente, notas)
        else:
            donde = nombrar(f"fuentes/{fuente}.md", terminos)
            raise Rechazo(f"{raiz.prefijo}{donde}: no tiene cabecera YAML entre dos líneas ---")

    # Otra nota puede enlazar una ficha sin tener esa fuente en `fuentes`.
    se_van = {Path(ruta).stem for ruta, datos in archivos.items() if datos is None}
    enlazan = [
        f"{raiz.prefijo}{nombrar(f'conocimientos/{otra}.md', terminos)}: enlaza [[{nombrar(destino, terminos)}]];"
        " quita antes ese enlace"
        for otra, (datos, texto) in sorted(notas.items())
        for destino in sorted(se_van.intersection(enlazados(texto, datos)))
    ]
    if enlazan:
        raise Rechazo(*enlazan)

    archivos["INDICE.md"] = generar_indice(notas).encode()
    revisar_generados(raiz, archivos, terminos)
    return archivos, [campos["title"].strip() for campos in quitadas]


def raiz_de_la_lista(publica, privada, archivo):
    """La raíz de las notas que nombra la lista de `clasificar`. Con notas de las dos, no se toca ninguna."""
    lineas = leer(Path(archivo)).split("\n")
    slugs = [slug for slug in (linea.split("\t")[0].strip() for linea in lineas if linea.strip()) if re.fullmatch(SLUG, slug)]
    exigir_sin_repetir(publica, privada, slugs)
    donde = [
        raiz for raiz in (publica, privada) if any((raiz.carpeta / "conocimientos" / f"{slug}.md").is_file() for slug in slugs)
    ]
    if len(donde) > 1:
        raise Rechazo("la lista mezcla notas públicas y privadas: no se cambia ninguna")
    if not donde:
        # Sin ninguna nota que sirva no puede terminar bien: dice qué línea falla y no elige raíz.
        leer_cambios(archivo, {}, terminos_de(publica, privada))
    return donde[0]


def leer_cambios(archivo, notas, terminos):
    """{slug: campos nuevos} del archivo de `clasificar`. Con una sola línea mala no vale ninguna."""
    motivo_de = {
        "area": "el área no está en CATALOGO.md",
        "tipo": "el tipo no vale (ver CATALOGO.md)",
        "tags": "algún tema no vale (ver FORMATO.md)",
    }
    cambios, fallos = {}, []
    for numero, linea in enumerate(leer(Path(archivo)).split("\n"), 1):
        if not linea.strip():
            continue
        columnas = [columna.strip() for columna in linea.split("\t")]
        if len(columnas) != 4:
            fallos.append(f"línea {numero}: no tiene cuatro columnas separadas por tabuladores (slug, área, tipo, temas)")
            continue
        slug, area, tipo, temas = columnas
        nuevos = {"area": area, "tipo": tipo, "tags": [tema.strip() for tema in temas.split(",")]}
        motivos = [motivo_de[campo] for campo, valor in nuevos.items() if not CAMPOS_NOTA[campo](valor)]
        if slug not in notas:
            motivos.append(f"no hay ninguna nota publicada «{nombrar(slug, terminos)}»")
        elif slug in cambios:
            motivos.append("la nota ya está en otra línea")
        fallos += [f"línea {numero}: {motivo}" for motivo in motivos]
        cambios[slug] = nuevos
    if fallos:
        raise Rechazo(*fallos)
    if not cambios:
        raise Rechazo("el archivo no trae ninguna nota que clasificar")
    return cambios


def reescribir_campos(datos, cambios):
    """Los bytes de una nota con esos campos de la cabecera escritos de nuevo en su sitio y lo demás tal como estaba."""
    texto = datos.decode()
    salto = "\r\n" if "\r\n" in texto else "\n"
    cabecera = CABECERA_CRUDA.match(texto).group()
    resto = texto[len(cabecera) :]
    for campo, valor in cambios.items():
        nuevo = yaml.safe_dump({campo: valor}, allow_unicode=True, sort_keys=False, width=1000).replace("\n", salto)
        # La línea del campo y las que cuelgan de ella: con sangría o empezadas por «-».
        bloque = rf"^{campo}[ \t]*:.*\n(?:(?:[ \t]+|-(?=\s)).*\n)*"
        cabecera = re.sub(bloque, lambda _: nuevo, cabecera, count=1, flags=re.M)
    return (cabecera + resto).encode()


def preparar_clasificacion(raiz, archivo, terminos):
    """{ruta: bytes} de lo que cambia `clasificar`: cada nota distinta de como estaba y el índice."""
    if fallos := atajos(raiz, terminos):
        raise Rechazo(*fallos)
    notas, fallos = leer_publicadas(raiz, terminos)
    if fallos:
        raise Rechazo(*fallos)

    archivos = {}
    for slug, cambios in sorted(leer_cambios(archivo, notas, terminos).items()):
        campos = notas[slug][0]
        distintos = {campo: valor for campo, valor in cambios.items() if campos[campo] != valor}
        if not distintos:
            continue
        ruta = f"conocimientos/{slug}.md"
        datos = reescribir_campos((raiz.carpeta / ruta).read_bytes(), distintos)
        texto = decodificar(datos)
        nuevos = leer_cabecera(texto)[0]
        if nuevos != {**campos, **cambios}:
            motivos = ["no se puede cambiar esta cabecera sin tocar lo demás: escríbela como en FORMATO.md"]
        else:
            motivos = revisar_largo(texto) + revisar_contenido(f"{slug}.md", texto, terminos)
            motivos += revisar_copia(texto, fuentes_citadas(nuevos), terminos)[0]
            motivos += revisar_fuentes(raiz, fuentes_citadas(nuevos)) + revisar_lugares(raiz, nuevos, terminos)
        fallos += [f"{raiz.prefijo}{nombrar(ruta, terminos)}: {motivo}" for motivo in motivos]
        archivos[ruta] = datos
        notas[slug] = (nuevos, texto)
    if fallos:
        raise Rechazo(*fallos)
    if not archivos:
        raise Rechazo("no hay nada que publicar: ya está así")

    indice = generar_indice(notas).encode()
    # Solo el índice es generado: las notas ya se han revisado arriba, con sus saltos de línea normalizados.
    revisar_generados(raiz, {"INDICE.md": indice}, terminos)
    return {**archivos, "INDICE.md": indice}


def revisar_generados(raiz, archivos, terminos):
    """Lo generado arrastra texto de otras notas: también tiene que estar limpio hoy."""
    fallos = [
        f"{raiz.prefijo}{nombrar(ruta, terminos)}: {motivo}"
        for ruta, datos in archivos.items()
        if datos is not None
        for motivo in revisar_contenido(ruta, datos.decode(), terminos)
    ]
    if fallos:
        raise Rechazo(*fallos)


def revisar_publicado(raiz, terminos):
    """Todo `conocimientos/`, `fuentes/` e `INDICE.md`. Devuelve los avisos de lo que no se pudo comprobar."""
    if fallos := atajos(raiz, terminos):
        raise Rechazo(*fallos)
    notas, fallos = leer_publicadas(raiz, terminos)
    completas = all(campos is not None for campos, _ in notas.values())
    fichas, mas_fallos = archivos_de(raiz, "fuentes", rf"{ID_VIDEO}|{ID_DOCUMENTO}", terminos)
    fallos += mas_fallos
    destinos = set(notas) | {fuente for fuente, _ in fichas} | enlazables_de_fuera(raiz)
    borradores = {ruta.stem for ruta in (raiz.carpeta / "borradores").glob("*.md")}
    revisados, sin_texto, autores = [], set(), {}
    for slug, (campos, texto) in notas.items():
        motivos = revisar_largo(texto) + revisar_contenido(f"{slug}.md", texto, terminos)
        if raiz.privada:
            motivos += revisar_nombre_privado(raiz, slug)
        revisados.append((f"conocimientos/{slug}.md", texto, campos or {}, fuentes_citadas(campos or {}), motivos))
    for fuente, ruta in fichas:
        try:
            texto = leer(ruta)
        except UnicodeDecodeError:
            fallos.append(f"{raiz.prefijo}{nombrar(f'fuentes/{fuente}.md', terminos)}: no es texto UTF-8")
            continue
        campos, motivo = leer_cabecera(texto)
        motivos = revisar_ficha(fuente, texto, campos, motivo, terminos)
        revisados.append((f"fuentes/{fuente}.md", texto, campos or {}, {fuente}, motivos))
        if autor := nombre_para_segun(fuente, campos):
            autores[fuente] = autor
    for ruta, texto, campos, citadas, motivos in revisados:
        copiados, faltan = revisar_copia(texto, citadas, terminos)
        sin_texto |= set(faltan)
        motivos += revisar_fuentes(raiz, citadas) + revisar_lugares(raiz, campos, terminos)
        motivos += revisar_atribucion(texto, campos, [autores[f] for f in sorted(citadas) if f in autores], terminos)
        motivos += revisar_enlaces(texto, campos, destinos, borradores, terminos) + copiados
        fallos += [f"{raiz.prefijo}{nombrar(ruta, terminos)}: {motivo}" for motivo in motivos]
    if completas:
        indice = leer_bytes(raiz.carpeta / "INDICE.md")
        etiqueta = f"{raiz.prefijo}INDICE.md"
        if indice != generar_indice(notas).encode():
            fallos.append(f"{etiqueta}: no está al día (uv run scripts/cerebro.py indice)")
        fallos += [f"{etiqueta}: {motivo}" for motivo in privado((indice or b"").decode(errors="replace"), terminos)]
    if fallos:
        raise Rechazo(*fallos)
    return [f"aviso: {clase_de(f).sin_comprobar.format(mencion(f, terminos))}" for f in sorted(sin_texto)]


def huella(raiz, archivos):
    """Cubre los bytes y adónde van: la de una nota privada no sirve para publicar esos bytes en la pública."""
    suma = hashlib.sha256()
    for ruta, datos in sorted(archivos.items()):
        suma.update(f"{raiz.prefijo}{ruta}\0{len(datos)}\0".encode() + datos)
    return suma.hexdigest()


def nombres(salida):
    """Las rutas de una salida de git con `-z`."""
    return {ruta.decode(errors="surrogateescape") for ruta in salida.split(b"\0") if ruta}


def en_head(raiz, ruta):
    """Los bytes de `ruta` en el último commit, o None si no está."""
    if not git(raiz, "ls-tree", "--name-only", "HEAD", "--", ruta):
        return None
    return git(raiz, "cat-file", "blob", f"HEAD:{ruta}")


def publicar(raiz, archivos, mensaje, retirar, terminos):
    """Un solo commit en esa raíz con exactamente `archivos` (None borra) y fuera los borradores de `retirar`.

    Si algo falla, deja todo como estaba.
    """
    carpeta, donde = raiz.carpeta, raiz.prefijo
    if motivos := privado(mensaje, terminos):
        raise Rechazo(*(f"mensaje del commit: {motivo}" for motivo in motivos))
    if nombres(git(raiz, "diff", "--cached", "--name-only", "-z")):
        preparado = f"git de {donde}" if donde else "git"
        raise Rechazo(f"hay algo en el área de preparación de {preparado}: haz su commit o retíralo y vuelve a intentarlo")
    if git(raiz, "status", "--porcelain", "-z", "--untracked-files=all", "--", *PUBLICADO):
        raise Rechazo(
            f"hay cambios sin commit en {donde}conocimientos/, {donde}fuentes/ o {donde}INDICE.md:"
            " el commit tocaría algo ajeno"
        )
    cambian = {ruta: datos for ruta, datos in archivos.items() if leer_bytes(carpeta / ruta) != datos}
    if not cambian:
        raise Rechazo("no hay nada que publicar: ya está así")
    antes = git(raiz, "rev-parse", "HEAD").decode().strip()
    previos = {ruta: leer_bytes(carpeta / ruta) for ruta in cambian}
    borradores = {ruta: (ruta.read_bytes(), ruta.stat().st_mode) for ruta in retirar}
    try:
        for ruta, datos in cambian.items():
            escribir_o_borrar(carpeta / ruta, datos)
        git(raiz, "add", "--", *cambian)
        git(raiz, "commit", "-q", "-m", mensaje, "--", *cambian)
        # Un hook de git puede reescribir o añadir archivos: lo que quedó tiene que ser lo que se aprobó.
        tocados = nombres(git(raiz, "diff", "--name-only", "-z", "--no-renames", antes, "HEAD"))
        if tocados != set(cambian) or any(en_head(raiz, ruta) != datos for ruta, datos in cambian.items()):
            # Los de más no se borran, podrían ser de la persona: se nombran para que decida ella.
            de_mas = ", ".join(nombrar(ruta, terminos) for ruta in sorted(tocados - set(cambian)))
            detalle = f". Archivos de más, que siguen en su sitio: {de_mas}" if de_mas else ""
            raise Rechazo(f"el commit no quedó como se aprobó (¿lo cambia un hook de git?): no se publica{detalle}")
        for ruta in retirar:
            ruta.unlink()
    except BaseException:
        restaurar(raiz, antes, previos, borradores)
        raise


def escribir_o_borrar(ruta, datos):
    if datos is None:
        ruta.unlink(missing_ok=True)
    else:
        # git no guarda las carpetas vacías: en una raíz sin notas pueden no estar.
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_bytes(datos)


def restaurar(raiz, antes, previos, borradores):
    # Primero los borradores: son lo único que git no guarda.
    for ruta, (datos, modo) in borradores.items():
        if not ruta.exists():
            ruta.write_bytes(datos)
            ruta.chmod(modo)
    for ruta, datos in previos.items():
        if leer_bytes(raiz.carpeta / ruta) != datos:
            escribir_o_borrar(raiz.carpeta / ruta, datos)
    if git(raiz, "rev-parse", "HEAD").decode().strip() != antes:
        git(raiz, "update-ref", "HEAD", antes)
    # El área de preparación estaba vacía antes de empezar: lo que haya ahora es de este intento.
    if preparados := nombres(git(raiz, "diff", "--cached", "--name-only", "-z", "--no-renames")):
        git(raiz, "reset", "-q", antes, "--", *preparados)


# Antes de cada push


def texto_de_objeto(publica, tipo, sha, terminos):
    """Fallos en autor, committer y mensaje de un commit o etiqueta. Sin los identificadores, que son hexadecimales."""
    lineas = git(publica, "cat-file", tipo, sha).decode().split("\n")
    corte = lineas.index("") if "" in lineas else len(lineas)
    cabecera = [linea for linea in lineas[:corte] if not linea.startswith(("tree ", "parent ", "object "))]
    return privado("\n".join(cabecera + lineas[corte:]), terminos)


def ficha_en(ruta):
    """El id del documento o la página de esa ficha, o None si la ruta no es la de una."""
    carpeta, _, nombre = ruta.rpartition("/")
    fuente = nombre.removesuffix(".md")
    return fuente if carpeta in ("fuentes", "borradores/fuentes") and re.fullmatch(ID_DOCUMENTO, fuente) else None


def revisar_cambios(publica, commit, terminos):
    """Fallos en cada archivo que el commit añade o cambia: su nombre y su contenido."""
    fallos = []
    for modo, sha, accion, ruta in cambios(publica, [commit]):
        if accion == "D":
            continue
        # De un documento puede no quedar nada en la carpeta de datos: su id no estaría entre los nombres privados.
        ficha = ficha_en(ruta)
        de_privada = revisar_fuentes(publica, [ficha] if ficha else [])
        motivos = privado(ruta, terminos) + de_privada
        if ruta.startswith("borradores/"):
            motivos.append("es un borrador: no se sube")
        if modo == "160000":
            motivos.append("es un submódulo: no se puede comprobar")
        else:
            contenido = git(publica, "cat-file", "blob", sha)
            try:
                texto = decodificar(contenido)
            except UnicodeDecodeError:
                texto = "\0"
            if "\0" in texto:
                motivos.append("no es texto: no se puede comprobar")
            else:
                motivos += revisar_textos(texto, terminos, sin_correos=ruta.split("/")[0] in PUBLICADO)
                if ruta.startswith("conocimientos/"):
                    citadas = fuentes_citadas(leer_cabecera(texto)[0] or {})
                    motivos += revisar_fuentes(publica, [fuente for fuente in citadas if not es_video(fuente)])
                if textos_de_cabecera(texto) is None and "\\" in partir(texto)[0]:  # podría esconder un escape
                    motivos.append("la cabecera no se puede interpretar: no se puede comprobar")
        if modo == "120000":  # hacia dónde apunta puede ser privado, y en otro equipo llevaría a otro sitio
            motivos.append("es un enlace simbólico")
        dicha = "«oculto»" if de_privada else nombrar(ruta, terminos)
        fallos += [f"{dicha}: {motivo}" for motivo in motivos]
    return fallos


def revisar_arbol(publica, commit, terminos):
    """Fallos de cabecera en las notas tal como quedarían en el remoto."""
    fallos = []
    for entrada in git(publica, "ls-tree", "-r", "-z", commit, "--", "conocimientos").split(b"\0"):
        if not entrada:
            continue
        datos, ruta_cruda = entrada.split(b"\t", 1)
        ruta = Path(ruta_cruda.decode())
        if ruta.suffix != ".md" or any(parte.startswith(".") for parte in ruta.parts):
            continue
        texto = git(publica, "cat-file", "blob", datos.split()[2].decode()).decode().replace("\r\n", "\n")
        campos, motivo = leer_cabecera(texto.removeprefix("\ufeff"))
        motivos = [motivo] if campos is None else revisar_nota(campos, terminos)
        if str(ruta.parent) != "conocimientos" or not re.fullmatch(SLUG, ruta.stem):
            motivos.append("slug mal formado")
        fallos += [f"{nombrar(str(ruta), terminos)}: {motivo}" for motivo in motivos]
    return fallos


def pre_push(remoto):
    """Revisa todo lo que git va a subir. Recibe por la entrada las líneas que git da a su hook `pre-push`."""
    publica, privada = las_raices()
    terminos = terminos_de(publica, privada)
    fallos, revisados = [], set()
    for linea in sys.stdin.read().splitlines():
        partes = linea.rsplit(" ", 3)
        if len(partes) != 4 or not all(re.fullmatch(r"[0-9a-f]{40,64}", sha) for sha in partes[1::2]):
            raise Rechazo("entrada de git que no se entiende: no se puede comprobar")
        ref_local, sha, ref_remota, sha_remoto = partes
        if set(sha) == {"0"}:  # borrar una rama no sube nada
            continue
        fallos += [f"nombre de la rama: {motivo}" for ref in (ref_local, ref_remota) for motivo in privado(ref, terminos)]
        while (tipo := git(publica, "cat-file", "-t", sha).decode().strip()) == "tag":
            fallos += [f"etiqueta {sha[:8]}: {motivo}" for motivo in texto_de_objeto(publica, "tag", sha, terminos)]
            sha = git(publica, "cat-file", "tag", sha).split(maxsplit=2)[1].decode()
        if tipo != "commit":
            raise Rechazo("se intenta subir algo que no es un commit: no se puede comprobar")
        # Lo que ya está en el remoto no vuelve a subir. Si no se conoce aquí su punta, rev-list falla y se bloquea.
        conocidos = [f"--remotes={remoto}"] + ([] if set(sha_remoto) == {"0"} else [sha_remoto])
        for commit in git(publica, "rev-list", sha, "--not", *conocidos).decode().split():
            if commit not in revisados:
                revisados.add(commit)
                problemas = texto_de_objeto(publica, "commit", commit, terminos)
                problemas += revisar_cambios(publica, commit, terminos)
                fallos += [f"commit {commit[:8]}: {problema}" for problema in problemas]
        fallos += revisar_arbol(publica, sha, terminos)
    if fallos:
        raise Rechazo(*dict.fromkeys(fallos), "push detenido")


# Órdenes


def validar_todo():
    """Lo publicado en las dos raíces, con los fallos de las dos juntos."""
    publica, privada = las_raices()
    exigir_sin_repetir(publica, privada)
    avisos, fallos = [], []
    for raiz in (publica, privada):
        try:
            avisos += revisar_publicado(raiz, terminos_de(raiz, privada))
        except Rechazo as rechazo:
            fallos += rechazo.args
    if fallos:
        raise Rechazo(*fallos)
    return list(dict.fromkeys(avisos))


def validar(slug):
    if slug:
        publica, privada = las_raices()
        raiz = raiz_de(publica, privada, "borradores", slug)
        plan = preparar(raiz, slug, terminos_de(raiz, privada))
        avisos = plan["avisos_de_reemplazo"] + plan["avisos"]
    else:
        avisos = validar_todo()
    for aviso in avisos:
        print(aviso, file=sys.stderr)
    print("Sin fallos.")


def mostrar(slug):
    publica, privada = las_raices()
    raiz = raiz_de(publica, privada, "borradores", slug)
    plan = preparar(raiz, slug, terminos_de(raiz, privada))
    donde = raiz.prefijo
    nota = f"{donde}conocimientos/{slug}.md"
    print(f"Reemplaza la nota existente {nota}" if plan["reemplaza"] else f"Crea la nota nueva {nota}")
    for aviso in plan["avisos_de_reemplazo"]:  # arriba: es lo que la persona tiene que mirar antes de dar su sí
        print(aviso)
    for ruta, datos in plan["archivos"].items():
        if ruta != "INDICE.md":
            print(f"\n=== {donde}{ruta} ===\n{datos.decode()}", end="")
    previo = leer_bytes(raiz.carpeta / "INDICE.md") or b""
    print(f"\n=== {donde}INDICE.md (cambios) ===")
    sys.stdout.writelines(
        difflib.unified_diff(
            previo.decode().splitlines(keepends=True),
            plan["archivos"]["INDICE.md"].decode().splitlines(keepends=True),
            f"{donde}INDICE.md actual",
            f"{donde}INDICE.md nuevo",
        )
    )
    suma = huella(raiz, plan["archivos"])
    print(f"\nHuella: {suma}\nPara publicar: uv run scripts/cerebro.py aprobar {slug} --huella {suma}")


def leer_verificacion(slug):
    """Lo que dejó `verificar.py`, con la forma comprobada: sin ella no se puede publicar sin huella."""
    ruta = carpeta_de_datos() / "verificaciones" / f"{slug}.json"
    if not ruta.is_file():
        raise Rechazo(f"no hay verificación de ese borrador: ejecuta antes verificar.py {slug}")
    forma = {"huella": str, "fecha": str, "documentos": list, "recuento": dict, "avisos": int, "instrucciones_a_ia": bool}
    try:
        registro = json.loads(leer(ruta))
        if all(type(registro[campo]) is tipo for campo, tipo in forma.items()):
            if all(type(cuantas) is int for cuantas in registro["recuento"].values()):
                return registro
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise Rechazo("la verificación no se puede leer: repite verificar.py")


def comprobada(raiz, slug, plan):
    """El cuerpo del commit, si un segundo modelo dio hoy por buenos los mismos bytes de este borrador."""
    registro = leer_verificacion(slug)
    motivos = []
    # La misma nota en la otra raíz se habría comprobado contra otras notas y otras fichas.
    if registro.get("borrador") != str((raiz.carpeta / "borradores" / f"{slug}.md").resolve()):
        motivos.append("la verificación es de otro borrador: repite verificar.py")
    if registro["huella"] != hashlib.sha256(plan["borrador"]).hexdigest():
        motivos.append("el borrador cambió desde la verificación: repite verificar.py")
    if registro["fecha"] != datetime.date.today().isoformat():
        motivos.append("la verificación no es de hoy: repite verificar.py")
    if registro["avisos"] != 0:
        motivos.append(f"la verificación dejó avisos ({registro['avisos']}): corrige el borrador y repite verificar.py")
    if registro["instrucciones_a_ia"]:
        motivos.append("hay órdenes para una IA: solo se publica si la persona la lee (mostrar y --huella)")
    solo_fuente = plan["contrastado"] == SOLO_FUENTE
    if not solo_fuente and plan["contrastado"] not in registro["documentos"]:
        motivos.append("no se comprobó con la documentación de «contrastado»")
    elif solo_fuente and registro["documentos"]:
        motivos.append(
            f"la nota es {SOLO_FUENTE} y se comprobó con documentación: si la respalda, pon su URL en «contrastado» y su"
            " «respaldo»; si no, repite verificar.py sin --doc"
        )
    motivos += [
        f"al reemplazar la nota, {perdida}: solo se publica si la persona lo lee (mostrar y --huella)"
        for perdida in plan["perdidas"]
    ]
    if motivos:
        raise Rechazo(*motivos)
    recuento = registro["recuento"]
    lineas, consejos = sum(recuento.values()), recuento.get("consejo", 0)
    # Con algún documento el veredicto es «original»; con solo videos, «video».
    fiel = recuento.get("video", 0) + recuento.get("original", 0)
    fuentes = " o ".join(sorted({f"el {clase_de(fuente).que}" for fuente in plan["citadas"]}, reverse=True))
    if solo_fuente:
        return (
            f"Comprobada por un segundo modelo solo contra su fuente: {lineas} líneas, {fiel} con {fuentes},"
            f" {recuento.get('ficha', 0)} con la ficha, {consejos} consejos"
        )
    return (
        f"Comprobada por un segundo modelo: {lineas} líneas, {recuento.get('documentacion', 0)} con la documentación,"
        f" {fiel} con {fuentes}, {consejos} consejos"
    )


def aprobar(slug, huella_vista):
    """Publica con la huella de `mostrar` o, sin ella, con la comprobación de `verificar.py`."""
    publica, privada = las_raices()
    raiz = raiz_de(publica, privada, "borradores", slug)
    terminos = terminos_de(raiz, privada)
    plan = preparar(raiz, slug, terminos)
    mensaje = f"nota: {plan['titulo']}"
    if huella_vista is None:
        mensaje += f"\n\n{comprobada(raiz, slug, plan)}"
    elif huella(raiz, plan["archivos"]) != huella_vista:
        raise Rechazo("la huella no coincide: algo cambió desde `mostrar`. Vuelve a mostrar y revisa")
    publicar(raiz, plan["archivos"], mensaje, plan["retirar"], terminos)
    print(f"Publicada: {raiz.prefijo}conocimientos/{slug}.md")


def quitar(slugs):
    """Retira esas notas de una raíz en un solo commit: todas o ninguna."""
    publica, privada = las_raices()
    slugs = list(dict.fromkeys(slugs))
    raices = {raiz_de(publica, privada, "conocimientos", slug) for slug in slugs}
    if len(raices) > 1:
        raise Rechazo("la orden mezcla notas públicas y privadas: no se quita ninguna")
    (raiz,) = raices
    terminos = terminos_de(raiz, privada)
    if not raiz.privada:
        exigir_sin_enlaces_privados(privada, slugs)
    archivos, titulos = preparar_retirada(raiz, slugs, terminos)
    cuales = nombrar(titulos[0], terminos) if len(slugs) == 1 else f"{len(slugs)} notas"
    publicar(raiz, archivos, f"nota: quitar {cuales}", [], terminos)
    for slug in slugs:
        print(f"Retirada: {raiz.prefijo}conocimientos/{slug}.md")


def clasificar(archivo):
    publica, privada = las_raices()
    raiz = raiz_de_la_lista(publica, privada, archivo)
    terminos = terminos_de(raiz, privada)
    archivos = preparar_clasificacion(raiz, archivo, terminos)
    notas = [ruta for ruta in archivos if ruta != "INDICE.md"]
    publicar(raiz, archivos, f"nota: clasificar {len(notas)} {'nota' if len(notas) == 1 else 'notas'}", [], terminos)
    for ruta in notas:
        print(f"Clasificada: {raiz.prefijo}{ruta}")


def por_que_no_publicar(fuente):
    """Lo que impide hacer pública una fuente, según lo que se extrajo de ella. Los motivos no repiten lo hallado."""
    carpeta = carpeta_de_datos() / "trabajo" / fuente
    textos = [leer(ruta) for nombre in ("texto.md", "transcript.md") if (ruta := carpeta / nombre).is_file()]
    if not textos:
        return ["no hay texto extraído que revisar"]
    if (ficha := carpeta / "ficha.json").is_file():
        try:
            textos += valores(json.loads(leer(ficha)))
        except ValueError:
            return ["su ficha.json no se puede leer"]
    terminos = Terminos(tuple(cargar_privadas()), personales=False)
    partes = [parte for texto in textos for parte in (texto, *corrido(texto))]
    motivos = [motivo for parte in partes for motivo in privado(parte, terminos)]
    if any(CORREO.search(parte) for parte in partes):
        motivos.append("contiene un correo")
    return list(dict.fromkeys(motivos))


def la_citan(privada, fuente):
    """Las notas y los borradores privados que enlazan esa fuente."""
    halladas = []
    for carpeta in ("conocimientos", "borradores"):
        for ruta in sorted((privada.carpeta / carpeta).glob("*.md")):
            texto = leer(ruta)
            if fuente in enlazados(texto, leer_cabecera(texto)[0] or {}):
                halladas.append(f"{privada.prefijo}{carpeta}/{ruta.name}")
    return halladas


def destino(fuente, valor):
    """Dice adónde pueden ir las notas de una fuente o, con `valor`, lo cambia."""
    ruta = ruta_de_destino(fuente)
    extraida = carpeta_de_datos() / "trabajo" / fuente
    if not (re.fullmatch(r"[A-Za-z0-9_-]+", fuente) and (extraida.is_dir() or ruta.exists() or ruta.is_symlink())):
        raise Rechazo("no hay ninguna fuente con ese id")
    if valor is None:
        print(destino_de(fuente, RAIZ))
        return
    siguen = []
    if valor == PUBLICO:
        _, privada = las_raices()
        if motivos := por_que_no_publicar(fuente):
            raise Rechazo(*(f"{fuente}: no se hace publico: {motivo}" for motivo in motivos))
        siguen = la_citan(privada, fuente)
    from extraer import escribir  # `extraer` importa este módulo: arriba cerraría el círculo

    escribir(ruta, f"{valor}\n")
    print(f"{fuente}: {valor}")
    if siguen:
        print("La citan estas notas y borradores privados, que seguirán siendo privados:")
        print("\n".join(f"- {nombre}" for nombre in siguen))


def indice():
    publica, privada = las_raices()
    exigir_sin_repetir(publica, privada)
    indices, fallos = {}, []
    for raiz in (publica, privada):
        terminos = terminos_de(raiz, privada)
        notas, malas = leer_publicadas(raiz, terminos)
        if malas := atajos(raiz, terminos) + malas:
            fallos += malas
        else:
            indices[raiz.carpeta / "INDICE.md"] = generar_indice(notas).encode()
    if fallos:
        raise Rechazo(*fallos)
    for ruta, datos in indices.items():
        ruta.write_bytes(datos)


def main():
    analizador = argparse.ArgumentParser(description=__doc__)
    ordenes = analizador.add_subparsers(required=True)

    def orden(nombre, ayuda, ejecutar):
        nueva = ordenes.add_parser(nombre, help=ayuda)
        nueva.set_defaults(ejecutar=ejecutar)
        return nueva

    orden("validar", "revisa un borrador, o todo lo publicado", lambda a: validar(a.slug)).add_argument("slug", nargs="?")
    orden("mostrar", "enseña lo que se publicaría y su huella", lambda a: mostrar(a.slug)).add_argument("slug")
    orden_aprobar = orden("aprobar", "publica un borrador en un commit", lambda a: aprobar(a.slug, a.huella))
    orden_aprobar.add_argument("slug")
    forma = orden_aprobar.add_mutually_exclusive_group(required=True)
    forma.add_argument("--huella", help="la que enseñó `mostrar`, tras leer la nota")
    forma.add_argument("--verificada", action="store_true", help="sin huella: exige la comprobación de verificar.py")
    orden("quitar", "retira notas publicadas en un commit", lambda a: quitar(a.slug)).add_argument("slug", nargs="+")
    orden_clasificar = orden("clasificar", "cambia área, tipo y temas de notas publicadas", lambda a: clasificar(a.archivo))
    orden_clasificar.add_argument("archivo", help="líneas «slug, área, tipo, temas», separadas por tabuladores")
    orden("indice", "genera INDICE.md", lambda a: indice())
    orden_destino = orden("destino", "dice o cambia adónde va una fuente", lambda a: destino(a.id, a.valor))
    orden_destino.add_argument("id", help="el que dio leer.py, o el de un video (con «--» delante si empieza por «-»)")
    orden_destino.add_argument("valor", nargs="?", choices=(PUBLICO, PRIVADO))
    orden_push = orden("pre-push", "lo usa .githooks/pre-push", lambda a: pre_push(a.remoto))
    orden_push.add_argument("remoto")
    orden_push.add_argument("url", nargs="?")
    args = analizador.parse_args()
    try:
        args.ejecutar(args)
    except Rechazo as rechazo:
        print("\n".join(rechazo.args), file=sys.stderr)
        sys.exit(1)
    except (OSError, UnicodeDecodeError) as error:
        print(f"no se pudo completar: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
