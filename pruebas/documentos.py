"""Documentos inventados, hechos en la prueba: un PDF mínimo y un `.docx`."""

import io
import zipfile
from xml.sax.saxutils import escape


def pdf(paginas, marcadores=(), info=None, cifrado=False):
    """Un PDF con una línea de texto por cada elemento de cada página.

    `marcadores` es [(título, página desde 0)] o [(título, página, nivel)]. `cifrado` pide una contraseña que nadie sabe.
    """
    objetos = {}

    def nuevo(contenido=b""):
        objetos[len(objetos) + 1] = contenido
        return len(objetos)

    def cadena(texto):
        return b"<" + ("\ufeff" + texto).encode("utf-16-be").hex().encode() + b">"

    catalogo, arbol = nuevo(), nuevo()
    fuente = nuevo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    hojas = []
    for lineas in paginas:
        ordenes = []
        for n, linea in enumerate(lineas):
            literal = linea.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
            ordenes.append(b"BT /F1 10 Tf 50 %d Td (%s) Tj ET" % (780 - 14 * n, literal))
        flujo = b"\n".join(ordenes)
        contenido = nuevo(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(flujo), flujo))
        hojas.append(
            nuevo(
                b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] /Contents %d 0 R"
                b" /Resources << /Font << /F1 %d 0 R >> >> >>" % (arbol, contenido, fuente)
            )
        )
    hijos = b" ".join(b"%d 0 R" % hoja for hoja in hojas)
    objetos[arbol] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (hijos, len(hojas))
    extra = b""
    if marcadores:
        extra = b" /Outlines %d 0 R" % _indice(nuevo, objetos, marcadores, hojas, cadena)
    objetos[catalogo] = b"<< /Type /Catalog /Pages %d 0 R%s >>" % (arbol, extra)
    cola = b"/Root %d 0 R" % catalogo
    if info:
        campos = b" ".join(b"/%s %s" % (clave.encode(), cadena(valor)) for clave, valor in info.items())
        cola += b" /Info %d 0 R" % nuevo(b"<< %s >>" % campos)
    if cifrado:
        clave = nuevo(b"<< /Filter /Standard /V 1 /R 2 /O <%s> /U <%s> /P -4 >>" % (b"a1" * 32, b"b2" * 32))
        cola += b" /Encrypt %d 0 R /ID [<%s> <%s>]" % (clave, b"c3" * 16, b"c3" * 16)

    salida, posiciones = bytearray(b"%PDF-1.7\n"), []
    for numero, contenido in objetos.items():
        posiciones.append(len(salida))
        salida += b"%d 0 obj\n%s\nendobj\n" % (numero, contenido)
    tabla = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    salida += b"".join(b"%010d 00000 n \n" % posicion for posicion in posiciones)
    salida += b"trailer\n<< /Size %d %s >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, cola, tabla)
    return bytes(salida)


def _indice(nuevo, objetos, marcadores, hojas, cadena):
    """El árbol de marcadores. Devuelve el número de su raíz."""
    raiz = nuevo()
    entradas = [(titulo, pagina, nivel[0] if nivel else 1, nuevo()) for titulo, pagina, *nivel in marcadores]
    hijos = {raiz: []}
    abiertos = [(0, raiz)]
    for _, _, nivel, numero in entradas:
        while abiertos[-1][0] >= nivel:
            abiertos.pop()
        hijos[abiertos[-1][1]].append(numero)
        hijos[numero] = []
        abiertos.append((nivel, numero))
    padre = {hijo: uno for uno, suyos in hijos.items() for hijo in suyos}

    def enlaces(numero):
        suyos = hijos[numero]
        if not suyos:
            return b""
        return b" /First %d 0 R /Last %d 0 R /Count %d" % (suyos[0], suyos[-1], len(suyos))

    for titulo, pagina, _, numero in entradas:
        hermanos = hijos[padre[numero]]
        orden = hermanos.index(numero)
        vecinos = b" /Prev %d 0 R" % hermanos[orden - 1] if orden else b""
        vecinos += b" /Next %d 0 R" % hermanos[orden + 1] if orden + 1 < len(hermanos) else b""
        objetos[numero] = b"<< /Title %s /Parent %d 0 R /Dest [%d 0 R /Fit]%s%s >>" % (
            cadena(titulo),
            padre[numero],
            hojas[pagina],
            vecinos,
            enlaces(numero),
        )
    objetos[raiz] = b"<< /Type /Outlines%s >>" % enlaces(raiz)
    return raiz


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
ESTILOS = (
    f"<w:styles {W}>"
    '<w:style w:type="paragraph" w:styleId="Ttulo1"><w:name w:val="heading 1"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Ttulo2"><w:name w:val="heading 2"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Apartado"><w:name w:val="Mi apartado"/>'
    '<w:pPr><w:outlineLvl w:val="2"/></w:pPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heredado"><w:name w:val="Heredado"/><w:basedOn w:val="Apartado"/></w:style>'
    "</w:styles>"
)


def parrafo(texto, estilo=None, nivel=None):
    """`texto` puede traer tabuladores. `nivel` es el nivel de esquema puesto en el propio párrafo."""
    propiedades = f'<w:pStyle w:val="{estilo}"/>' if estilo else ""
    propiedades += f'<w:outlineLvl w:val="{nivel}"/>' if nivel is not None else ""
    trozos = "<w:tab/>".join(f'<w:t xml:space="preserve">{escape(parte)}</w:t>' for parte in texto.split("\t"))
    return f"<w:p><w:pPr>{propiedades}</w:pPr><w:r>{trozos}</w:r></w:p>"


def tabla(*filas):
    """Cada fila, una lista de celdas; cada celda, un texto o el XML de lo que lleva dentro."""

    def dentro(celda):
        return celda if celda.startswith("<w:") else parrafo(celda)

    cuerpo = "".join(
        "<w:tr>" + "".join(f"<w:tc>{dentro(celda)}</w:tc>" for celda in fila) + "</w:tr>" for fila in filas
    )
    return f"<w:tbl>{cuerpo}</w:tbl>"


def docx(cuerpo, propiedades="", prologo="", otros=None):
    """Un `.docx` con ese XML dentro de `w:body`. `otros` añade o cambia partes del zip."""
    partes = {
        "word/document.xml": f'<?xml version="1.0" encoding="UTF-8"?>{prologo}<w:document {W}><w:body>{cuerpo}'
        "</w:body></w:document>",
        "word/styles.xml": ESTILOS,
    }
    if propiedades:
        partes["docProps/core.xml"] = (
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
            ' xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">'
            f"{propiedades}</cp:coreProperties>"
        )
    partes.update(otros or {})
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as archivo:
        for nombre, contenido in partes.items():
            archivo.writestr(nombre, contenido)
    return salida.getvalue()
