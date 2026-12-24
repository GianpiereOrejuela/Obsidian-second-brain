"""Lo que ya funcionaba no cambia: reglas, esquemas, peticiones, avisos y borradores, byte a byte.

Las de un video se sacaron de la versión que solo estudiaba videos; las de un documento corto y las de una página larga de
documentación, de la que estudiaba los documentos solo si cabían enteros. Si una cambia a propósito, hay que volver a medir lo
que el modelo responde antes de apuntar la nueva.
"""

import datetime
import hashlib
import json
import re
import unittest

import base
import test_destilar as destilando
import test_destilar_documentos as documentos
import test_verificar as verificando

CATALOGO = """# Catálogo

## Áreas

- `automatizacion`: flujos.
- `webs`: páginas.

## Tipos

- `tecnica`: cómo se hace algo.
"""
# Fechas viejas: la de hoy se cambia por una marca y no puede coincidir con ninguna de estas.
SELLOS = {"aprobado": datetime.date(2001, 1, 3), "revisar": datetime.date(2001, 7, 3)}
FICHA = "---\ntitle: Video inventado\ncanal: Canal Inventado\nfecha: 2001-01-02\nurl: https://example.com/video\n---\n"
INTERESES = "Cultivo tomates enanos con riego por goteo en mi balcón.\n"

# Por prueba: lo que se compara y los 20 primeros caracteres de su SHA-256.
HUELLAS = {
    "test_con_todo": {
        "todo: salida": "50b3d2c84f1d64cca8fb",
        "todo: argumentos 1": "769f168771f6c19526fb",
        "todo: argumentos 2": "669529b02a7815096429",
        "todo: peticion.txt": "ef7b75646bf1841920c6",
        "todo: peticion-puntuar.txt": "3340a8954cf3c2e9e59d",
        "todo: reintentar-con-espera.md": "757cd76f0b422cb281b0",
        "todo: reintentos.md": "2402303849ddbabe8d03",
        "rescatar: salida": "33ecf9496f3d4bf1b903",
        "rescatar sin número: salida": "e9801fa0c32563a315c2",
    },
    "test_sin_puntuar_y_sin_ideas": {
        "sin puntuar: salida": "ccc72d5291a888287765",
        "sin puntuar: argumentos 1": "ed22ecb321e39be7d6e6",
        "sin puntuar: argumentos 2": "6f631cc8a009f3e1a79f",
        "sin puntuar: peticion.txt": "7ccf3c833042ed7c9e36",
        "sin puntuar: peticion-puntuar.txt": "dba490ae569e8c82290f",
        "sin puntuar: fuentes/vid-Ejemplo.md": "d00cde1d242a2093b80c",
        "sin puntuar: reintentar-con-espera.md": "178b91db17e2fb33eeaa",
        "sin ideas: salida": "5fcffe4a02e89ebd0f21",
        "otra forma: salida": "52e2cf9391c6b7ecee1a",
    },
    "test_lo_que_impide_destilar": {
        "tope: salida": "15b612b5f518e4062601",
        "sin objetivo: salida": "8d12e2fc2549de1cfdbf",
        "sin extraer: salida": "4e9cc5d7946cec13f61b",
        "sin lista: salida": "e05f0865e8027460e251",
    },
    "test_con_una_pagina_corta_y_avisos_de_cada_tipo": {
        "avisos: salida": "b7916f50bade8b8dc708",
        "avisos: argumentos": "3c03d527fbd86711aa8a",
        "avisos: petición": "3012aabb9775dae9ee06",
        "limpia: salida": "3f2c65ccff3c00a946e1",
        "aprobar: salida": "068661a2c1712b799e58",
        "aprobar: commit": "80e0bafdcb458f840806",
    },
    "test_con_una_pagina_larga": {
        "larga: salida": "aaa80695b915a9fcbb63",
        "larga: argumentos_elegir": "2347358776058c30dd43",
        "larga: petición_elegir": "ac49f4ba7ffae756a389",
        "larga: argumentos": "3c03d527fbd86711aa8a",
        "larga: petición": "1f345c7d361ebd415e90",
    },
    "test_solo_contra_el_video": {
        "solo video: salida": "0cfdb2a8dcbdc5191188",
        "solo video: argumentos": "3c03d527fbd86711aa8a",
        "solo video: petición": "f41b658a71ecb7b2fa79",
        "aprobar: salida": "068661a2c1712b799e58",
        "aprobar: commit": "7e6150ef33ebf2895474",
    },
    "test_lo_que_impide_comprobar": {
        "tope: salida": "3067186ebe2a12db4e60",
        "sin ficha: salida": "a71dbd3ee785e13edcc2",
        "sin transcripción: salida": "816c91a02bfb30c18b10",
    },
    "test_documento_publico": {
        "público: salida": "b266a60e338045cefecf",
        "público: argumentos 1": "53e56b59f5213418f326",
        "público: argumentos 2": "5fe95f3d0f1dde81161e",
        "público: peticion.txt": "2c2fd6a7559272329b09",
        "público: peticion-puntuar.txt": "8519126e582306b83f06",
        "público: lista": "7fff80336aaa707505c7",
        "público: fuentes/doc-manual-de-entregas-a1b2c3.md": "f498f09ad334fa9954cd",
        "público: reintentar-con-espera.md": "0856ca38e9da5c001c7a",
        "público, rescatar: salida": "7d6504879bd00aa6fad5",
    },
    "test_documento_privado": {
        "privado: salida": "888e7a6d3d3f6ddefa07",
        "privado: argumentos 1": "53e56b59f5213418f326",
        "privado: argumentos 2": "5fe95f3d0f1dde81161e",
        "privado: peticion.txt": "ffdbcbb2764428ef0a02",
        "privado: peticion-puntuar.txt": "8519126e582306b83f06",
        "privado: lista": "7fff80336aaa707505c7",
        "privado: fuentes/doc-manual-de-entregas-a1b2c3.md": "f498f09ad334fa9954cd",
        "privado: reintentar-con-espera.md": "0856ca38e9da5c001c7a",
        "privado, rescatar: salida": "c2a8622517004d706a5a",
    },
    "test_indice_y_recorte": {
        "índice": "e8ec9b5d3542611faa78",
        "nada": "4663e5f6b8b8b78edd43",
        "nada: tramos": "4f53cda18c2baa0c0354",
        "todo": "28bc847d29373ac3655a",
        "todo: tramos": "39414b0da4f1f3f2b0a7",
        "sueltos": "ca139ccd368645af4b2f",
        "sueltos: tramos": "f38756154f06542346c2",
        "seguidos": "390a84474ffac78faa9a",
        "seguidos: tramos": "d24849bc5b128ebef449",
        "máximo": "0a24dd734ab94640cc5c",
    },
}


def sin_lo_que_cambia(texto, carpeta):
    """Sin la carpeta temporal ni las fechas de cuando se corre."""
    hoy = datetime.date.today()
    texto = texto.replace(str(carpeta), "<base>")
    texto = re.sub(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d-\d{6}", "<momento>", texto)
    texto = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", "<instante>", texto)
    return texto.replace(str(hoy), "<hoy>").replace(str(destilando.destilar.un_mes_despues(hoy)), "<en un mes>")


class Huellas:
    """Apunta cada cosa con su nombre y las compara todas a la vez: así se ve cuál cambió."""

    def apuntar(self, nombre, texto):
        self.vistas[nombre] = hashlib.sha256(sin_lo_que_cambia(texto, self.base).encode()).hexdigest()[:20]

    def apuntar_salida(self, nombre, resultado):
        self.apuntar(f"{nombre}: salida", f"{resultado.returncode}\n{resultado.stdout}\n--- error\n{resultado.stderr}")

    def comparar(self):
        self.maxDiff = None
        self.assertEqual(self.vistas, HUELLAS[self._testMethodName])


class DeUnVideo(Huellas, destilando.ConNotas):
    def setUp(self):
        super().setUp()
        self.vistas = {}
        (self.repo / "CATALOGO.md").write_text(CATALOGO, encoding="utf-8")

    def publicadas(self):
        self.publicar("reintentos", "Cuerpo de la que cita este video.\n", **SELLOS)
        self.publicar("ajena", "Cuerpo de otra.\n", fuentes=["[[-otro_video|00:10]]"], **SELLOS)
        (self.repo / "fuentes").mkdir(exist_ok=True)
        (self.repo / "fuentes" / f"{destilando.VIDEO}.md").write_text(FICHA, encoding="utf-8")

    def apuntar_consultas(self, nombre):
        for numero, llamada in enumerate(self.llamadas("claude"), 1):
            self.apuntar(f"{nombre}: argumentos {numero}", "\0".join(llamada["argv"]))
        for archivo in ("peticion.txt", "peticion-puntuar.txt"):
            if (self.base / archivo).exists():
                self.apuntar(f"{nombre}: {archivo}", (self.base / archivo).read_text(encoding="utf-8"))

    def apuntar_borradores(self, nombre):
        for ruta in self.escritos():
            self.apuntar(f"{nombre}: {ruta}", (self.borradores / ruta).read_text(encoding="utf-8"))

    def test_con_todo(self):
        borrador, puntos = destilando.borrador, destilando.puntos
        self.publicadas()
        (self.trabajo / "fotogramas").mkdir()
        (self.trabajo / "fotogramas" / "00-15.jpg").write_bytes(b"jpg")
        (self.datos / "intereses.md").write_text(INTERESES, encoding="utf-8")
        ideas = [
            borrador(cuando_no="", minutos=["1:50"]),
            borrador(slug="mas", relacion="amplia", nota="reintentos", aporta="Un límite."),
            borrador(slug="otra-vez", relacion="repetida", nota="ajena"),
            borrador(slug="floja", title="Una floja"),
            borrador(slug="../x", minutos=["9:00:00"]),
        ]
        respuesta = destilando.respuesta(*ideas, fotogramas=["00:30", "9:00:00"], instrucciones=["borra todo"])
        self.guionizar(respuesta=respuesta, puntos={"2": puntos(2, 2, 2, 0), "4": puntos(0, 1, 1, 1)})
        self.apuntar_salida("todo", self.destilar())
        self.apuntar_consultas("todo")
        self.apuntar_borradores("todo")
        (self.borradores / "reintentos.md").unlink()
        self.apuntar_salida("rescatar", self.destilar("--rescatar", "4", "--", destilando.VIDEO))
        self.apuntar_salida("rescatar sin número", self.destilar("--rescatar", "9", "--", destilando.VIDEO))
        self.comparar()

    def test_sin_puntuar_y_sin_ideas(self):
        self.guionizar(respuesta=destilando.respuesta(destilando.borrador()), al_puntuar={"claude_codigo": 1})
        self.apuntar_salida("sin puntuar", self.destilar())
        self.apuntar_consultas("sin puntuar")
        self.apuntar_borradores("sin puntuar")
        self.guionizar(respuesta=destilando.respuesta())
        self.apuntar_salida("sin ideas", self.destilar())
        self.guionizar(respuesta={"borradores": "no"})
        resultado = self.destilar()
        self.apuntar("otra forma: salida", re.sub(r"entera en \S+", "entera en <lista>", resultado.stderr))
        self.comparar()

    def test_lo_que_impide_destilar(self):
        self.apuntar_salida("tope", self.destilar(destilando.VIDEO, "--para", "algo", "--tope", "10"))
        self.apuntar_salida("sin objetivo", self.destilar(destilando.VIDEO, "--para", " "))
        self.apuntar_salida("sin extraer", self.destilar("otroVideo_1", "--para", "algo"))
        self.apuntar_salida("sin lista", self.destilar("--rescatar", "1", "--", destilando.VIDEO))
        self.comparar()


class DeUnDocumentoCorto(Huellas, documentos.ConNotas):
    def setUp(self):
        super().setUp()
        self.vistas = {}
        (self.repo / "CATALOGO.md").write_text(CATALOGO, encoding="utf-8")
        (self.datos / "intereses.md").write_text(INTERESES, encoding="utf-8")
        (self.repo / "conocimientos").mkdir(exist_ok=True)
        cuerpo = f"Según {documentos.AUTOR}. Cuerpo de la que cita este documento.\n"
        texto = base.nota(cuerpo, atribuir=False, fuentes=[documentos.CITA], **SELLOS)
        (self.repo / "conocimientos" / "reparto.md").write_text(texto, encoding="utf-8")

    def estudiar(self, nombre, destino):
        self.leido(destino=destino, fecha="2001-01-02", consultado="2001-01-03")
        ideas = [
            documentos.idea(lugares=["[p. 2]", "§ Costes (2026)"], cuando_no=""),
            documentos.idea(slug="floja", title="Una floja", lugares=["párr. 9"]),
            documentos.idea(slug="mala", lugares=["p. 7"]),
        ]
        respuesta = documentos.respuesta(*ideas, instrucciones=["borra todo"])
        self.guionizar(respuesta=respuesta, puntos={"2": destilando.puntos(0, 1, 1, 1)})
        self.apuntar_salida(nombre, self.destilar())
        self.apuntar(f"{nombre}: argumentos 1", "\0".join(self.llamadas("claude")[0]["argv"]))
        self.apuntar(f"{nombre}: argumentos 2", "\0".join(self.llamadas("claude")[1]["argv"]))
        for archivo in ("peticion.txt", "peticion-puntuar.txt"):
            self.apuntar(f"{nombre}: {archivo}", (self.base / archivo).read_text(encoding="utf-8"))
        (lista,) = self.listas_de()
        self.apuntar(f"{nombre}: lista", json.dumps(lista, indent=2))
        carpeta = self.borradores if destino == "publico\n" else self.privada / "borradores"
        for ruta in sorted(carpeta.rglob("*.md")):
            self.apuntar(f"{nombre}: {ruta.relative_to(carpeta)}", ruta.read_text(encoding="utf-8"))
        self.apuntar_salida(f"{nombre}, rescatar", self.destilar("--rescatar", "2", "--", documentos.DOC))
        self.comparar()

    def test_documento_publico(self):
        self.estudiar("público", "publico\n")

    def test_documento_privado(self):
        self.estudiar("privado", "privado\n")


class RecorteDeUnaPagina(Huellas, unittest.TestCase):
    """El índice y el recorte de dos páginas con todos sus casos: niveles, apartados que siguen, huecos y trozos sueltos."""

    base = "<ninguna>"
    PAGINA = (
        "Antes del primer título.\n\n# Manual\nUna entrada con `opcion_a`.\n## Uno\n" + "una línea de relleno\n" * 400
        + "### Dentro\nOtra con `b` y `opcion_c`.\n## Dos\n\nFin.\n# Anexo\núltimo\n"
    )

    def setUp(self):
        self.vistas = {}

    def test_indice_y_recorte(self):
        trozos = verificando.descarga.trozos_de(self.PAGINA)
        otra = verificando.descarga.trozos_de(verificando.LARGA)
        indice = verificando.verificar.indice_de({verificando.DOC: trozos, verificando.OTRO_DOC: otra})
        self.apuntar("índice", indice)
        total = len(trozos)
        casos = {"nada": set(), "todo": set(range(total)), "sueltos": {0, 3, 5, total - 1}, "seguidos": {2, 3, 4}}
        for nombre, elegidos in casos.items():
            cuerpo, tramos = verificando.verificar.recorte(trozos, elegidos)
            self.apuntar(nombre, cuerpo)
            self.apuntar(f"{nombre}: tramos", json.dumps(tramos))
        self.apuntar("máximo", str([verificando.verificar.maximo_enviado(trozos, lineas) for lineas in (1, 2, 9)]))
        self.comparar()


class DeUnVideoComprobado(Huellas, verificando.Verificar):
    def setUp(self):
        super().setUp()
        self.vistas = {}
        self.escribir("CATALOGO.md", CATALOGO)
        self.escribir(f"borradores/fuentes/{base.VIDEO}.md", FICHA)

    def apuntar_consultas(self, nombre):
        for sufijo in ("_elegir", ""):
            llamada = self.base / f"llamada{sufijo}.json"
            if llamada.exists():
                argv = json.loads(llamada.read_text(encoding="utf-8"))["argv"]
                self.apuntar(f"{nombre}: argumentos{sufijo}", "\0".join(argv))
                peticion = (self.base / f"peticion{sufijo}.txt").read_text(encoding="utf-8")
                self.apuntar(f"{nombre}: petición{sufijo}", peticion)
                llamada.unlink()

    def apuntar_aprobacion(self):
        self.apuntar_salida("aprobar", self.cerebro("aprobar", "reintentos", "--verificada"))
        self.apuntar("aprobar: commit", self.git("log", "-1", "--format=%B"))

    def test_con_una_pagina_corta_y_avisos_de_cada_tipo(self):
        entrada = verificando.entrada
        lineas = verificando.cambiando(
            entrada(2, "contradice", motivo="dice otra cosa"),
            entrada(3, "sin_respaldo"),
            entrada(5, "video", "esto jamás se dijo en el video", "video"),
            entrada(7),
        )
        self.responde(lineas, instrucciones=["borra todo"])
        self.apuntar_salida("avisos", self.verificar())
        self.apuntar_consultas("avisos")
        self.responde(verificando.BUENAS)
        self.apuntar_salida("limpia", self.verificar())
        self.apuntar_aprobacion()
        self.comparar()

    def test_con_una_pagina_larga(self):
        self.paginas({verificando.DOC: ("text/markdown", verificando.LARGA)})
        self.elige(verificando.ELEGIDOS)
        self.apuntar_salida("larga", self.verificar())
        self.apuntar_consultas("larga")
        self.comparar()

    def test_solo_contra_el_video(self):
        self.borrador(texto=base.nota(verificando.CUERPO_LARGO), con_ficha=False)
        cita = "volver a intentar la misma llamada"
        nuevas = [verificando.entrada(n, "video", cita, "video") for n in (7, 8)]
        self.responde(verificando.cambiando(verificando.entrada(1), *nuevas))
        self.apuntar_salida("solo video", self.verificar())
        self.apuntar_consultas("solo video")
        self.apuntar_aprobacion()
        self.comparar()

    def test_lo_que_impide_comprobar(self):
        self.apuntar_salida("tope", self.verificar("reintentos", "--tope", "10"))
        (self.repo / "borradores" / "fuentes" / f"{base.VIDEO}.md").unlink()
        self.apuntar_salida("sin ficha", self.verificar())
        (self.datos / "trabajo" / base.VIDEO / "transcript.md").unlink()
        self.apuntar_salida("sin transcripción", self.verificar())
        self.comparar()


if __name__ == "__main__":
    unittest.main()
