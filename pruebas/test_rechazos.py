"""Cada caso que `validar` rechaza, comprobando también que `aprobar` no lo publica.

Las claves, rutas y correos falsos se arman aquí en trozos: el control antes del push lee también estas pruebas.
"""

import unittest

from base import CUERPO, OMITIR, PRIVADA, VIDEO, Cerebro, ficha, nota

HOME_REAL = "/ho" + "me/" + "juanperez"
CORREO = "alguien" + "@" + "example.com"
CLAVES = {
    "llave privada PEM": "-----BEGIN " + "RSA PRIVATE KEY-----",
    "clave de AWS": "AKIA" + "ABCDEFGHIJKLMNOP",
    "token de GitHub": "ghp_" + "a1" * 18,
    "clave de OpenAI o Anthropic": "sk-" + "ant-api03-" + "b2" * 20,
    "token de Slack": "xox" + "b-123456789012-abcdefghij",
    "clave de Google": "AIza" + "c3" * 17 + "c",
    "JWT": "eyJ" + "hbGciOiJIUzI1NiJ9" + "." + "eyJ" + "zdWIiOiIxIn0" + "." + "d4" * 20,
}
DOCE = "lo mejor es esperar un poco antes de volver a intentar la"
ONCE = "lo mejor es esperar un poco antes de volver a intentar"


class Campos(Cerebro):
    def con(self, motivo, **cambios):
        self.borrador(texto=nota(**cambios))
        self.rechaza(motivo)

    def test_campo_ausente(self):
        self.con("falta el campo «cuando_no»", cuando_no=OMITIR)

    def test_campo_vacio(self):
        self.con("campo «para_que» vacío", para_que="  ")

    def test_fuentes_vacias(self):
        self.con("campo «fuentes» vacío", fuentes=[])

    def test_relaciones_vacias_si_valen(self):
        self.borrador(texto=nota(requiere=None, complementa=[]))
        self.assertEqual(self.cerebro("validar", "reintentos").returncode, 0)

    def test_tipo_no_permitido(self):
        self.con("campo «tipo»", tipo="receta")

    def test_tipo_de_dato_equivocado(self):
        self.con("campo «title»", title=["uno", "dos"])

    def test_frase_en_varias_lineas(self):
        self.con("campo «cuando_usar»", cuando_usar="una\ndos")

    def test_tema_mal_formado(self):
        for tema in ("Mayusculas", "con espacio", "2026"):
            with self.subTest(tema=tema):
                self.con("campo «tags»", tags=[tema])

    def test_relacion_mal_formada(self):
        self.con("campo «requiere»", requiere=["reintentos"])

    def test_id_de_video_mal_formado(self):
        self.con("campo «fuentes»", fuentes=["[[corto|02:15]]"])

    def test_contrastado_no_permitido(self):
        self.con("campo «contrastado»", contrastado="http://example.com")

    def test_fecha_no_permitida(self):
        self.con("campo «revisar»", revisar="pronto")

    def test_campo_desconocido(self):
        self.con("campo «autor» no permitido", autor="alguien")

    def test_campos_fuera_de_orden(self):
        texto = nota().replace("tipo: tecnica\n", "").replace("contrastado:", "tipo: tecnica\ncontrastado:")
        self.borrador(texto=texto)
        self.rechaza("los campos no van en el orden")

    def test_campo_repetido(self):
        self.borrador(texto=nota().replace("tipo: tecnica\n", "tipo: tecnica\ntipo: concepto\n"))
        self.rechaza("campo repetido")

    def test_yaml_invalido(self):
        self.borrador(texto=nota().replace("tipo: tecnica", "tipo: [sin cerrar"))
        self.rechaza("YAML inválido")

    def test_fecha_imposible(self):
        self.borrador(texto=nota().replace("contrastado: solo-fuente\n", "contrastado: solo-fuente\nrevisar: 2026-13-45\n"))
        self.rechaza("YAML inválido")

    def test_sin_cabecera(self):
        self.borrador(texto="Solo texto.\n")
        self.rechaza("no tiene cabecera")

    def test_slug_mal_formado(self):
        for slug in ("Con-Mayusculas", "dos--guiones", "../fuera"):
            with self.subTest(slug=slug):
                if "/" not in slug:
                    self.borrador(slug)
                self.rechaza("slug mal formado", slug=slug)

    def test_borrador_inexistente(self):
        self.rechaza("no existe el borrador")

    def test_falta_la_ficha_del_video(self):
        self.borrador(con_ficha=False)
        self.rechaza("falta la ficha")

    def test_ficha_con_campo_malo(self):
        self.borrador()
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha().replace("fecha: 2026-01-02", "fecha: ayer"))
        self.rechaza("campo «fecha»")

    def test_ficha_con_texto_propio(self):
        self.borrador()
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha() + "\nResumen del video.\n")
        self.rechaza("la ficha solo lleva cabecera")

    def test_lista_todos_los_fallos(self):
        self.borrador(texto=nota(CUERPO + CORREO + "\n", tipo="receta", para_que=""))
        salida = self.rechaza("campo «tipo»")
        self.assertIn("campo «para_que» vacío", salida)
        self.assertIn("contiene un correo", salida)


class Enlaces(Cerebro):
    def test_enlace_roto_en_el_cuerpo(self):
        self.borrador(texto=nota(CUERPO + "Ver [[no-existe|esto]].\n"))
        self.rechaza("enlace roto [[no-existe]]")

    def test_enlace_roto_en_la_cabecera(self):
        self.borrador(texto=nota(complementa=["[[no-existe]]"]))
        self.rechaza("enlace roto [[no-existe]]")

    def test_enlace_roto_en_la_ficha(self):
        self.borrador()
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha('"Sigue a [[no-existe]]"'))
        self.rechaza("enlace roto [[no-existe]]")

    def test_enlace_a_un_borrador(self):
        self.borrador("pendiente")
        self.borrador(texto=nota(requiere=["[[pendiente]]"]))
        self.rechaza("[[pendiente]] apunta a un borrador")

    def test_enlace_a_una_nota_aprobada_y_a_su_ficha(self):
        self.borrador()
        self.aprobar()
        self.borrador("segunda", nota(f"Sigue a [[reintentos#Cómo|la anterior]], de [[{VIDEO}]].\n"))
        self.assertEqual(self.cerebro("validar", "segunda").returncode, 0)

    def test_dentro_de_codigo_no_es_un_enlace(self):
        cuerpos = {
            "en línea": "Usa `[[ -f x ]]` en bash y ``[[ a ` b ]]`` también.",
            "bloque": '```bash\nif [[ -f x ]]; then echo; fi\n```\n\n~~~json\n"main": [[{"node": "A"}]]\n~~~',
            "en una lista": "1. Prueba:\n\n   ```bash\n   [[ -f x ]]\n   ```",
            "en una cita": "> [!tip]\n> ```bash\n> [[ -f x ]]\n> ```",
            "bloque con más comillas": "````md\n```\n[[no-existe]]\n```\n````",
            "bloque sin cerrar": "```bash\n[[ -f x ]]",
        }
        for caso, anadido in cuerpos.items():
            with self.subTest(caso):
                self.borrador(texto=nota(CUERPO + anadido + "\n"))
                resultado = self.cerebro("validar", "reintentos")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_en_codigo_dentro_de_la_cabecera_se_publica(self):
        self.borrador(texto=nota(para_que="Comprobar con `[[ -f x ]]` que el archivo existe."))
        self.aprobar()
        resultado = self.cerebro("validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_fuera_del_codigo_sigue_siendo_un_enlace(self):
        cuerpos = {
            "tras un bloque": "```\nx\n```\n[[no-existe]]",
            "junto a código": "`a` [[no-existe]] `b`",
            "entre comillas sueltas": "Una ` suelta.\n- [[no-existe]]\n- Otra ` suelta.",
            "comillas escapadas": "\\`[[no-existe]]\\`",
            "no abre un bloque": "``` a ``` y después:\n[[no-existe]]",
            "la cita se acabó": "> ```\n> x\n\n[[no-existe]]",
        }
        for caso, anadido in cuerpos.items():
            with self.subTest(caso):
                self.borrador(texto=nota(CUERPO + anadido + "\n"))
                self.rechaza("enlace roto [[no-existe]]")

    def test_sin_slug_detecta_un_enlace_roto_publicado(self):
        self.borrador()
        self.aprobar()
        self.escribir("conocimientos/reintentos.md", self.leer("conocimientos/reintentos.md") + "[[borrada]]\n")
        self.assertIn("enlace roto [[borrada]]", self.cerebro("validar").stderr)


class Contenido(Cerebro):
    def cuerpo(self, anadido, motivo):
        self.borrador(texto=nota(CUERPO + anadido + "\n"))
        return self.rechaza(motivo)

    def test_mas_de_80_lineas(self):
        relleno = "línea\n" * (80 - len(nota().splitlines()) - 1)
        self.borrador(texto=nota(CUERPO + relleno))
        self.rechaza("el tope es 80")
        self.borrador(texto=nota(CUERPO + relleno.removesuffix("línea\n")))
        self.assertEqual(self.cerebro("validar", "reintentos").returncode, 0)

    def test_ruta_de_una_persona(self):
        salida = self.cuerpo(f"Guarda en {HOME_REAL}/datos.", "ruta de /home con un nombre real")
        self.assertNotIn("juanperez", salida)

    def test_rutas_genericas_si_valen(self):
        generica = "/ho" + "me/"
        self.borrador(texto=nota(CUERPO + f"{generica}node/.n8n, {generica}usuario y {generica}<nombre>.\n"))
        self.assertEqual(self.cerebro("validar", "reintentos").returncode, 0)

    def test_correo(self):
        salida = self.cuerpo(f"Escribe a {CORREO}.", "contiene un correo")
        self.assertNotIn(CORREO, salida)

    def test_claves_sin_mostrar_su_valor(self):
        for nombre, clave in CLAVES.items():
            with self.subTest(nombre):
                salida = self.cuerpo(f"Usa {clave} aquí.", f"contiene una clave ({nombre})")
                self.assertNotIn(clave, salida)

    def test_palabra_privada_con_otra_forma(self):
        self.privadas("# comentario", "Canción   Secreta  # nota al margen")
        for forma in ("cancion secreta", "SUPERCANCIÓN SECRETAS", "canción\n  secreta", "can\u00adción secreta"):
            with self.subTest(forma=forma):
                salida = self.cuerpo(forma, "palabra de la lista privada (línea 2")
                self.assertNotIn("secreta", salida.casefold())

    def test_lista_con_otros_saltos_de_linea(self):
        (self.datos / "privadas.txt").write_bytes(b"primera\rsegunda\r")
        self.cuerpo("la segunda", "palabra de la lista privada (línea 2")

    def test_palabra_privada_escondida_con_escapes_yaml(self):
        escondida = "".join(f"\\x{ord(letra):02x}" for letra in PRIVADA)
        self.borrador(texto=nota().replace("title: Reintentar con espera creciente", f'title: "{escondida}"'))
        self.rechaza("palabra de la lista privada")

    def test_palabra_privada_en_la_ficha(self):
        self.borrador()
        self.escribir(f"borradores/fuentes/{VIDEO}.md", ficha(PRIVADA))
        self.rechaza("palabra de la lista privada")

    def test_los_mensajes_no_repiten_lo_privado(self):
        self.privadas("zorro")
        self.borrador("zorro", nota(CUERPO + "[[zorro-rojo]]\n"))
        salida = self.rechaza("enlace roto", slug="zorro")
        self.assertNotIn("zorro", salida)

    def test_dentro_de_codigo_tambien_se_revisa(self):
        for anadido, motivo in (
            (PRIVADA, "palabra de la lista privada"),
            (CLAVES["clave de AWS"], "contiene una clave"),
            (DOCE, "copia 12 o más palabras"),
        ):
            with self.subTest(motivo):
                self.cuerpo(f"```\n{anadido}\n```\n\n`{anadido}`", motivo)


class TextoOculto(Cerebro):
    # Control, ancho cero y dirección del texto.
    OCULTOS = "\x00\x08\x1b\r\x7f\x85\u00ad\u200b\u200d\u200f\u2028\u202e\u2060\u2066\ufeff\U000e0041"

    def oculto(self, texto, caracter, ruta="borradores/reintentos.md", linea=None):
        """El rechazo dice dónde y qué código es, sin imprimirlo, y `mostrar` no enseña nada."""
        if linea is None:
            linea = next(n for n, contenido in enumerate(texto.split("\n"), 1) if caracter in contenido)
        salida = self.rechaza(f"{ruta}: línea {linea}: carácter oculto U+{ord(caracter):04X}")
        if caracter not in "\r\x85\u2028":  # al capturar la salida, estos cuentan como saltos de línea
            self.assertNotIn(caracter, salida)
        mostrado = self.cerebro("mostrar", "reintentos")
        self.assertNotEqual(mostrado.returncode, 0)
        self.assertEqual(mostrado.stdout, "")

    def test_en_el_cuerpo(self):
        for caracter in self.OCULTOS:
            with self.subTest(f"U+{ord(caracter):04X}"):
                texto = nota(CUERPO + f"antes{caracter}después\n")
                self.borrador(texto=texto)
                self.oculto(texto, caracter)

    def test_en_la_cabecera(self):
        texto = nota().replace("espera creciente", "espera \u202ecreciente")
        self.borrador(texto=texto)
        self.oculto(texto, "\u202e")

    def test_escrito_como_escape_de_yaml(self):
        texto = nota().replace("para_que: Evitar que un fallo pasajero detenga el flujo.", 'para_que: "Evitar \\e[2J esto."')
        self.borrador(texto=texto)
        linea = next(n for n, contenido in enumerate(texto.split("\n"), 1) if contenido.startswith("para_que"))
        self.oculto(texto, "\x1b", linea=linea)

    def test_en_la_ficha(self):
        self.borrador()
        texto = ficha("Cómo\u200breintentar")
        self.escribir(f"borradores/fuentes/{VIDEO}.md", texto)
        self.oculto(texto, "\u200b", ruta=f"borradores/fuentes/{VIDEO}.md")

    def test_en_una_nota_publicada(self):
        self.borrador()
        self.aprobar()
        texto = self.leer("conocimientos/reintentos.md") + "final\u2066\n"
        self.escribir("conocimientos/reintentos.md", texto)
        self.assertIn("carácter oculto U+2066", self.cerebro("validar").stderr)

    def test_un_enlace_roto_no_lo_repite(self):
        self.borrador(texto=nota(CUERPO + "[[no\x1bexiste]]\n"))
        salida = self.rechaza("enlace roto [[«oculto»]]")
        self.assertNotIn("\x1b", salida)

    def test_emoji_acentos_y_tabulador_pasan(self):
        self.borrador(texto=nota(CUERPO + "Canción\tñandú 👍 ⚠️ 1️⃣ ¿sí?\n", title="Espera ⏳ y reintentos"))
        resultado = self.cerebro("mostrar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class ListaPrivada(Cerebro):
    def sin_lista(self, estropear, motivo):
        self.borrador()
        huella = self.huella()
        estropear(self.datos / "privadas.txt")
        self.rechaza(motivo, huella=huella)

    def test_ausente(self):
        self.sin_lista(lambda lista: lista.unlink(), "no se publica nada")

    def test_solo_comentarios(self):
        self.sin_lista(lambda lista: lista.write_text("# nada\n\n   \n"), "no se publica nada")

    def test_ilegible(self):
        self.sin_lista(lambda lista: lista.write_bytes(b"\xff\xfe\x00"), "no se publica nada")


class Copia(Cerebro):
    def test_doce_palabras_seguidas(self):
        self.borrador(texto=nota(CUERPO + DOCE + "\n"))
        self.rechaza(f"copia 12 o más palabras seguidas de la transcripción del video {VIDEO}")

    def test_once_palabras_pasan(self):
        self.borrador(texto=nota(CUERPO + ONCE + " esa otra cosa\n"))
        self.assertEqual(self.cerebro("validar", "reintentos").returncode, 0)

    def test_disfrazada_con_formato_y_marcas_de_tiempo(self):
        copia = "**LO MEJOR** es, esperar\nun póco (02:15) antes de:\n- volver a intentar la"
        self.borrador(texto=nota(CUERPO + copia + "\n"))
        self.rechaza("copia 12 o más palabras")

    def test_cruza_dos_capitulos(self):
        self.borrador(texto=nota(CUERPO + "volver a intentar la misma llamada porque insistir sin pausa solo empeora\n"))
        self.rechaza("copia 12 o más palabras")

    def test_en_un_campo_de_la_cabecera(self):
        self.borrador(texto=nota(para_que=DOCE))
        self.rechaza("copia 12 o más palabras")

    def test_falta_la_transcripcion(self):
        self.borrador()
        huella = self.huella()
        (self.datos / "trabajo" / VIDEO / "transcript.md").unlink()
        self.rechaza("falta la transcripción", huella=huella)

    def test_transcripcion_sin_su_apartado(self):
        self.borrador()
        self.transcripcion(VIDEO, "texto suelto sin apartado\n")
        self.rechaza("falta la transcripción")


class EnlacesSimbolicos(Cerebro):
    def test_se_rechazan_en_las_tres_carpetas(self):
        for carpeta in ("borradores", "conocimientos", "fuentes"):
            with self.subTest(carpeta):
                self.borrador()
                atajo = self.repo / carpeta / "atajo.md"
                atajo.symlink_to(self.datos / "privadas.txt")
                self.rechaza("enlace simbólico")
                atajo.unlink()

    def test_el_borrador_no_puede_ser_un_atajo(self):
        fuera = self.datos / "fuera.md"
        fuera.write_text(nota())
        (self.repo / "borradores").mkdir()
        (self.repo / "borradores" / "reintentos.md").symlink_to(fuera)
        self.rechaza("enlace simbólico")


if __name__ == "__main__":
    unittest.main()
