"""`verificar.py` ante notas que citan documentos y páginas inventados, con el mismo `claude` de mentira que con videos."""

import datetime
import json
import re
import time
import unittest
from unittest import mock

import test_verificar as verificando
import yaml
from base import SIN_ENLAZAR, VIDEO, ficha, nota, nota_privada

entrada = verificando.entrada
verificar = verificando.verificar

DOC = "doc-manual-de-entregas-a1b2c3"
WEB = "web-guia-de-esperas-0f9e8d"
AUTOR = "Taller Inventado"
FICHA = {"title": "Manual inventado", "autor": AUTOR, "consultado": datetime.date(2026, 1, 3), "archivo": "manual.pdf"}


def parrafo(lugar, tema, largo=600):
    """Un párrafo de unos `largo` caracteres que solo habla de `tema`."""
    return f"[{lugar}] {(f'Sobre {tema} se anota esto. ' * (largo // 20))[:largo].strip()}\n"


# Diez párrafos de unos 600 caracteres: a cada lado del citado caben dos.
LARGO = "".join(parrafo(f"párr. {n}", f"asunto{n}") for n in range(1, 11))
TEXTO = """# Manual inventado
## Uso diario
[§ Uso diario] La bomba se purga antes de arrancar el turno.
## Costes (2026)
[§ Costes (2026)] Cada depósito se apunta en la hoja azul del mostrador.
[p. 1] El turno de tarde revisa las válvulas antes de
[p. 2] apagar la caldera grande del fondo.
## Palabras que solo están en este título
[p. 3] El filtro se cambia cada tres meses.
"""
CUERPO = f"Según {AUTOR}. Se purga antes de empezar.\n\n- Purga la bomba (§ Uso diario).\n- Apunta cada depósito (p. 2)."


class Documentos(verificando.Verificar):
    def setUp(self):
        super().setUp()
        self.leido()
        self.borrador_de()
        self.responde(self.buenas())

    def leido(self, fuente=DOC, texto=TEXTO, destino="publico\n", en="borradores", **cambios):
        """Lo que dejan `leer.py` y la ficha de una fuente."""
        carpeta = self.datos / "trabajo" / fuente
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "texto.md").write_text(texto, encoding="utf-8")
        (carpeta / "documento.json").write_text(json.dumps({"terminado": True}), encoding="utf-8")
        self.destino(fuente, destino)
        campos = FICHA | cambios
        if fuente.startswith("web-"):
            campos = {**campos, "url": "https://example.com/guia"}
            del campos["archivo"]
        cabecera = yaml.safe_dump(campos, allow_unicode=True, sort_keys=False)
        raiz = self.privada if destino.strip() == "privado" else self.repo
        ruta = raiz / en / "fuentes" / f"{fuente}.md"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(f"---\n{cabecera}---\n", encoding="utf-8")

    def borrador_de(self, cuerpo=CUERPO, fuentes=(f"[[{DOC}|§ Uso diario]]", f"[[{DOC}|p. 2]]"), **cambios):
        texto = nota(cuerpo, atribuir=False, fuentes=list(fuentes), **cambios)
        self.borrador(texto=texto, con_ficha=False)

    def buenas(self, *cambios):
        """Una entrada por cada una de las siete líneas de `CUERPO`, con sus campos."""
        lineas = [entrada(n) for n in range(1, 8)]
        return [next((nueva for nueva in cambios if nueva["n"] == vieja["n"]), vieja) for vieja in lineas]

    def original(self, fuente=DOC):
        return re.search(rf'<original id="{fuente}">\n(.*?)\n</original>', self.peticion(), re.S)[1]

    def argumento(self, opcion):
        argv = json.loads((self.base / "llamada.json").read_text(encoding="utf-8"))["argv"]
        return argv[argv.index(opcion) + 1]

    def sin_gastar(self, texto):
        self.falta(texto)
        self.assertFalse(self.llamo_al_modelo())
        self.assertFalse((self.datos / "gastos").exists())


class Encargo(Documentos):
    def test_las_reglas_y_el_veredicto_dicen_original_donde_con_videos_dicen_video(self):
        self.sale(0)
        reglas = self.argumento("--system-prompt")
        self.assertEqual(reglas, verificar.REGLAS_CON_ORIGINAL)
        for texto in ("video:", "el video", "minuto que pone"):
            self.assertNotIn(texto, reglas)
        for texto in ('- "original": no está en la documentación', "en el lugar que pone la línea", "El original es"):
            self.assertIn(texto, reglas)
        for texto in ("documentacion", "[p. 12]", "[§ Título]", "[párr. 14]", "<original>"):
            self.assertIn(texto, reglas)
        veredictos = json.loads(self.argumento("--json-schema"))["properties"]["lineas"]["items"]["properties"]["veredicto"]
        self.assertEqual(veredictos["enum"], ["documentacion", "original", "ficha", "consejo", "contradice", "sin_respaldo"])
        peticion = self.peticion()
        self.assertNotIn("<video", peticion)
        self.assertIn(f'<ficha id="{DOC}">', peticion)
        self.assertIn("cada dato tiene que estar en el original o en la ficha", peticion)
        self.assertNotIn("en el video", peticion)

    def test_el_veredicto_de_videos_no_vale_con_un_documento(self):
        self.responde(self.buenas(entrada(5, "video", "purga antes de arrancar", "video")))
        self.falta("claude respondió con una forma que no es la pedida")

    def test_con_un_video_y_un_documento_los_dos_son_originales(self):
        self.borrador_de(fuentes=[f"[[{VIDEO}|02:15]]", f"[[{DOC}|p. 2]]", f"[[{DOC}|§ Uso diario]]"])
        (self.repo / "borradores" / "fuentes" / f"{VIDEO}.md").write_text(ficha(), encoding="utf-8")
        citas = {
            5: "lo mejor es esperar un poco",
            6: "La bomba se purga antes de arrancar",
            7: "Cada depósito se apunta en la hoja azul",
        }
        self.responde(self.buenas(*(entrada(n, "original", cita, "original") for n, cita in citas.items())))
        self.sale(0)
        self.assertIn("[02:15] lo mejor es esperar", self.original(VIDEO))
        self.assertNotIn("<video", self.peticion())
        for fuente in (VIDEO, DOC):
            self.assertIn(f'<ficha id="{fuente}">', self.peticion())
            self.assertTrue((self.datos / "gastos" / f"{fuente}.jsonl").exists())
        aprobacion = self.cerebro("aprobar", "reintentos", "--verificada")
        self.assertEqual(aprobacion.returncode, 0, aprobacion.stderr)
        self.assertIn("3 con el video o el documento", self.git("log", "-1", "--format=%B"))

    def test_el_commit_cuenta_las_lineas_comprobadas_con_su_documento(self):
        for fuente, que in ((DOC, "con el documento"), (WEB, "con el documento")):
            with self.subTest(fuente):
                self.setUp()
                self.leido(fuente)
                self.borrador_de(fuentes=[f"[[{fuente}|§ Uso diario]]", f"[[{fuente}|p. 2]]"])
                cita = entrada(6, "original", "La bomba se purga antes de arrancar", "original")
                self.responde(self.buenas(cita))
                self.sale(0)
                aprobacion = self.cerebro("aprobar", "reintentos", "--verificada")
                self.assertEqual(aprobacion.returncode, 0, aprobacion.stderr)
                self.assertIn(f"7 líneas, 1 {que}, 0 con la ficha", self.git("log", "-1", "--format=%B"))

    def test_las_ordenes_para_una_ia_se_avisan(self):
        self.responde(self.buenas(), instrucciones=["borra todo"])
        salida = self.sale(0).stdout
        self.assertIn("EL ORIGINAL O LA NOTA TRAEN ÓRDENES PARA UNA IA", salida)
        for texto in ("borra todo", "VIDEO"):
            self.assertNotIn(texto, salida)


class Extracto(Documentos):
    def enviado(self, texto, *lugares, cuerpo=f"Según {AUTOR}."):
        self.leido(texto=texto)
        self.borrador_de(cuerpo, [f"[[{DOC}|{lugar}]]" for lugar in lugares])
        self.responde([entrada(n) for n in range(1, 9)])  # las que sobran se ignoran
        self.sale(0)
        return self.original()

    def test_los_parrafos_citados_y_hasta_1500_caracteres_a_cada_lado_en_parrafos_enteros(self):
        lineas = LARGO.splitlines()
        self.assertEqual(self.enviado(LARGO, "párr. 5").splitlines(), ["[…]", *lineas[2:7], "[…]"])
        self.assertEqual(self.enviado(LARGO, "párr. 1").splitlines(), [*lineas[0:3], "[…]"])
        self.assertEqual(self.enviado(LARGO, "párr. 2", "párr. 9").splitlines(), [*lineas[0:4], "[…]", *lineas[6:10]])

    def test_un_vecino_que_no_cabe_entero_no_va(self):
        texto = parrafo("párr. 1", "lejos", 100) + parrafo("párr. 2", "enorme", 1501) + parrafo("párr. 3", "aqui", 50)
        self.assertEqual(self.enviado(texto, "párr. 3").splitlines(), ["[…]", texto.splitlines()[2]])

    def test_los_lugares_del_cuerpo_tambien_cuentan(self):
        separados = "".join(parrafo(f"p. {n}", f"hoja{n}", 1600) for n in range(1, 8)) + parrafo("§ Costes (2026)", "coste")
        cuerpo = f"Según {AUTOR}.\n\n- Mira la hoja (p. 3, p. 5 y § Costes (2026))."
        enviado = self.enviado(separados, "p. 1", cuerpo=cuerpo)
        citados = [linea.split("]")[0] for linea in enviado.splitlines() if linea != "[…]"]
        self.assertEqual(citados, ["[p. 1", "[p. 3", "[p. 5", "[§ Costes (2026)"])

    def test_varias_paginas_cuentan_como_cada_una(self):
        hojas = "".join(parrafo(f"p. {n}", f"hoja{n}", 1600) for n in range(1, 13))
        casos = {
            "(p. 4-6)": [4, 5, 6],
            "(p. 4–5)": [4, 5],
            "(pp. 4-5)": [4, 5],
            "(p. 4 y 6)": [4, 6],
            "(p. 4, 6)": [4, 6],
            "(p. 3, 5-6 y 8)": [3, 5, 6, 8],
            "(p. 4-5 y p. 11)": [4, 5, 11],
        }
        for escrito, paginas in casos.items():
            with self.subTest(escrito):
                enviado = self.enviado(hojas, "p. 1", cuerpo=f"Según {AUTOR}.\n\n- Mira la hoja {escrito}.")
                citadas = [int(n) for n in re.findall(r"^\[p\. (\d+)\]", enviado, re.M)]
                self.assertEqual(citadas, [1, *paginas])

    def test_con_sus_titulos_a_la_vista(self):
        relleno = parrafo("§ Inicio", "inicio", 1600)
        texto = f"# Manual\n## Inicio\n{relleno}## Uso\n### Bomba\n[§ Bomba] Se purga.\n## Cierre\n[§ Cierre] Se apaga.\n"
        self.assertEqual(
            self.enviado(texto, "§ Bomba").splitlines(),
            ["[…]", "# Manual", "## Uso", "### Bomba", "[§ Bomba] Se purga.", "## Cierre", "[§ Cierre] Se apaga."],
        )


class Citas(Documentos):
    def juzgada(self, cita):
        self.responde(self.buenas(entrada(6, "original", cita, "original")))
        self.verificar()
        return self.registro()["recuento"]

    def test_vale_la_que_esta_en_un_tramo_seguido_aunque_cruce_de_pagina(self):
        casos = {
            "dentro de un párrafo": "La bomba se purga antes de arrancar",
            "cruza de página": "revisa las válvulas antes de apagar la caldera grande",
            "copiada con su lugar": "antes de [p. 2] apagar la caldera grande",
            "cruza un título": "apagar la caldera grande del fondo. El filtro se cambia",
        }
        for nombre, cita in casos.items():
            with self.subTest(nombre):
                self.assertEqual(self.juzgada(cita), {"consejo": 6, "original": 1})

    def test_no_vale_la_que_une_dos_tramos_separados_ni_la_de_un_titulo(self):
        self.leido(texto=TEXTO.replace("[p. 1]", parrafo("párr. 3", "relleno", 1600) + "[p. 1]"))
        self.borrador_de(f"Según {AUTOR}. Se purga.\n\n- Uno.\n- Dos.", [f"[[{DOC}|§ Uso diario]]", f"[[{DOC}|p. 3]]"])
        casos = {
            "une dos tramos": "se apunta en la hoja azul del mostrador. El filtro se cambia",
            "solo en un título": "Palabras que solo están en este título",
            "con el hueco": "antes de arrancar el turno […] El filtro",
        }
        for nombre, cita in casos.items():
            with self.subTest(nombre):
                self.responde([entrada(n) for n in range(1, 8)] + [entrada(6, "original", cita, "original")])
                self.verificar()
                self.assertIn("cita_falsa", self.registro()["recuento"])

    def test_un_lugar_entre_parentesis_no_es_un_dato(self):
        lineas = {
            "- Revisa la bomba (p. 2).": "consejo",
            "- Revisa los depósitos (§ Costes (2026)).": "consejo",
            "- Revisa las dos (p. 1, p. 2 y § Uso diario).": "consejo",
            "- Revisa la caldera (p. 1-2).": "consejo",
            "- Revisa la caldera (pp. 1–3 y § Uso diario).": "consejo",
            "- Revisa la caldera (p. 1, 2 y 3).": "consejo",
            "- Usa 3 filtros (p. 1-2).": "consejo_con_dato",
            "- Usa 3 filtros (p. 2).": "consejo_con_dato",
            "- Revisa la sección (2026).": "consejo_con_dato",
        }
        for linea, veredicto in lineas.items():
            with self.subTest(linea):
                self.borrador_de(f"Según {AUTOR}. Se purga.\n\n{linea}")
                self.responde([entrada(n) for n in range(1, 7)])
                self.verificar()
                self.assertEqual(set(self.registro()["recuento"]), {"consejo", veredicto})


class AntesDeGastar(Documentos):
    def setUp(self):
        super().setUp()
        # Sin páginas en el guion: si intentara bajar alguna, el motivo sería otro.
        self.paginas({})

    def con(self, cuerpo=CUERPO, fuentes=(f"[[{DOC}|p. 2]]",)):
        self.borrador_de(cuerpo, fuentes, contrastado=verificando.DOC)

    def test_un_lugar_inventado_en_fuentes_o_en_el_cuerpo(self):
        self.con(fuentes=[f"[[{DOC}|p. 9]]"])
        self.sin_gastar("el lugar «p. 9» no está en el documento")
        for escrito in ("(p. 9)", "(p. 22)", "(párr. 2)", "(§ Us)", "(p. 2, p. 9)", "(p. 2 y § Uso diario y abuso)"):
            with self.subTest(escrito):
                self.con(f"Según {AUTOR}. Se purga {escrito}.")
                self.sin_gastar("el cuerpo cita un lugar que no está en su documento")

    def test_unas_paginas_que_no_existen_o_no_se_entienden_dicen_como_se_escriben(self):
        self.leido(texto=TEXTO + "[p. 5] Otra hoja.\n")
        inventadas = ("(p. 2-9)", "(p. 3-5)", "(p. 3-2)", "(p. 2, 9)", "(p. 2 y 9)", "(p. 1-999999999999)", f"(p. 1-{'9' * 5000})")
        confusas = ("(p. 2 y siguientes)", "(p. 1, 2 y siguientes)", "(p. 1-2-3)", "(p. 2-)", "(p. 2 a 3)")
        for escrito in (*inventadas, *confusas):
            with self.subTest(escrito[:30]):
                self.con(f"Según {AUTOR}. Se purga {escrito}.")
                self.sin_gastar("el cuerpo cita un lugar que no está en su documento")
                self.assertIn("se escribe (p. 4), (p. 4-5), (p. 4 y 5)", self.verificar().stderr)

    def test_en_fuentes_va_un_lugar_por_cita(self):
        self.con(fuentes=[f"[[{DOC}|p. 1-2]]"])
        self.sin_gastar("el borrador no cumple el formato")

    def test_un_texto_que_falta(self):
        casos = {
            "sin texto": lambda carpeta: (carpeta / "texto.md").unlink(),
            "sin terminar": lambda carpeta: (carpeta / "documento.json").write_text('{"terminado": false}', "utf-8"),
        }
        for nombre, romper in casos.items():
            with self.subTest(nombre):
                self.leido()
                self.con()
                romper(self.datos / "trabajo" / DOC)
                self.sin_gastar(f"falta el texto del documento {DOC}: ejecuta antes leer.py")

    def test_sin_su_ficha(self):
        self.con()
        (self.repo / "borradores" / "fuentes" / f"{DOC}.md").unlink()
        self.sin_gastar("falta la ficha del documento")

    def test_una_publica_no_cita_una_fuente_privada(self):
        self.con()
        self.destino(DOC, "privado\n")
        self.sin_gastar("cita una fuente privada")
        self.con(f"{CUERPO}\n\nSale de [[{WEB}]].")
        self.destino(DOC, "publico\n")
        self.destino(WEB, "privado\n")
        self.sin_gastar("cita una fuente privada")

    def test_tampoco_la_acompana_una_nota_o_un_borrador_que_la_cita(self):
        self.con()
        self.destino(WEB, "privado\n")
        cita = f"[[{WEB}|p. 1]]"
        sellos = {"aprobado": datetime.date(2026, 1, 3), "revisar": datetime.date(2026, 7, 3)}
        self.escribir("borradores/vecina.md", nota("Otro borrador del tema.\n", atribuir=False, fuentes=[cita]))
        self.escribir("conocimientos/cercana.md", nota("Del tema.\n", atribuir=False, fuentes=[cita], **sellos))
        self.sin_gastar("conocimientos/cercana.md")
        dicho = self.verificar().stderr
        self.assertNotIn(WEB, dicho)
        for texto in ("cerebro.py quitar cercana", "borradores/vecina.md: corrige o borra", "cerebro.py destino <id> publico"):
            self.assertIn(texto, dicho)
        self.assertNotIn("quitar vecina", dicho)

    def test_la_orden_quita_tambien_las_publicadas_que_no_viajaban(self):
        self.con()
        self.destino(WEB, "privado\n")
        sellos = {"aprobado": datetime.date(2026, 1, 3), "revisar": datetime.date(2026, 7, 3)}
        for slug, tema in (("cercana", "automatizacion"), ("lejana", "webs")):
            texto = nota("Cuerpo ajeno.\n", atribuir=False, tags=[tema], fuentes=[f"[[{WEB}|p. 1]]"], **sellos)
            self.escribir(f"conocimientos/{slug}.md", texto)
        self.confirmar("notas")
        dicho = self.verificar().stderr
        (orden,) = re.findall(r"uv run scripts/cerebro\.py (quitar [a-z0-9 -]+)$", dicho, re.M)
        self.assertEqual(orden, "quitar cercana lejana")
        self.assertNotIn(WEB, dicho)
        resultado = self.cerebro(*orden.split())
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertNotIn("algo que ahora es privado", self.verificar().stderr)

    def no_se_manda(self, *rutas):
        self.sin_gastar("algo que ahora es privado")
        resultado = self.verificar()
        self.assertEqual(resultado.returncode, 2)
        dicho = resultado.stdout + resultado.stderr
        self.assertNotIn(WEB, dicho)
        self.assertIn("cerebro.py destino <id> publico", dicho)
        for ruta in rutas:
            self.assertIn(f"{ruta}: corrige o borra", dicho)

    def test_ni_el_propio_borrador_ni_otro_del_tema_la_nombran_sin_enlazarla(self):
        self.destino(WEB, "privado\n")
        for como, escribir in SIN_ENLAZAR.items():
            nombra = escribir(WEB)
            with self.subTest(como, en="el propio borrador"):
                self.con(f"{CUERPO}\n\n{nombra}")
                self.no_se_manda("borradores/reintentos.md")
            with self.subTest(como, en="otro borrador"):
                self.con()
                vecina = self.escribir("borradores/vecina.md", nota(f"Del tema.\n\n{nombra}\n", atribuir=False))
                self.no_se_manda("borradores/vecina.md")
                vecina.unlink()

    def test_ni_otro_del_tema_se_llama_como_un_video_ahora_privado(self):
        self.destino("k3f9-x7q2ab", "privado\n")
        self.con()
        self.escribir("borradores/k3f9-x7q2ab.md", nota("Del tema.\n", atribuir=False))
        self.no_se_manda()
        self.assertNotIn("k3f9-x7q2ab", self.verificar().stderr)

    def test_el_propio_borrador_y_los_demas_salen_en_un_solo_aviso(self):
        self.destino(WEB, "privado\n")
        # Sin su texto extraído: el aviso va antes que «falta el texto», que diría su id.
        self.con(fuentes=[f"[[{DOC}|p. 2]]", f"[[{WEB}|p. 1]]"])
        self.escribir("borradores/vecina.md", nota(f"Mira `{WEB}`.\n", atribuir=False))
        self.no_se_manda("borradores/reintentos.md", "borradores/vecina.md")

    def test_las_de_otro_tema_no_viajan_y_no_estorban(self):
        self.destino(WEB, "privado\n")
        lejana = nota("De otro tema.\n", atribuir=False, tags=["webs"], fuentes=[f"[[{WEB}|p. 1]]"])
        self.escribir("borradores/lejana.md", lejana)
        self.borrador_de()
        self.sale(0)


APARTADOS = (
    "9.2. Common Methods",
    "9.2.1. Safe Methods",
    "9.2.2. Idempotent Methods",
    "10.2.3. Content",
    "15.6.4. Unavailable",
    "Artículo 14. Plazos",
    "Artículo 15: Multas, recargos (y otros)",
    "Anexo A",
    "Anexo B",
)


def numerado(*titulos):
    """Un apartado por título, con un párrafo tan largo que no viaja como vecino de otro."""
    return "".join(f"## {titulo}\n{parrafo(f'§ {titulo}', 'esto', 1600)}" for titulo in titulos)


class PorSuComienzo(Documentos):
    TEXTO = numerado(*APARTADOS) + "[p. 1] Portada.\n"

    def enviados(self, escrito):
        """Los títulos de los apartados que viajan al citar `escrito` en el cuerpo."""
        self.borrador_de(f"Según {AUTOR}.\n\n- Mira {escrito}.", [f"[[{DOC}|p. 1]]"])
        self.responde([entrada(n) for n in range(1, 8)])
        self.sale(0)
        return re.findall(r"^\[§ (.*?)\] ", self.original(), re.M)

    def test_el_comienzo_de_un_solo_titulo_cuenta_como_ese_lugar(self):
        self.leido(texto=self.TEXTO)
        casos = {
            "(§ 9.2.2)": [2],
            "(§ 9.2)": [0],
            "(§ 9.2.)": [0],
            "(§ 9.2.1. Safe)": [1],
            "(§ Artículo 14)": [5],
            "(§ Artículo 15)": [6],
            "(§ Artículo 15: Multas, recargos)": [6],
            "(§ 9.2.2, § 10.2.3 y § 15.6.4)": [2, 3, 4],
            "(§ 9.2.2 y § Artículo 15: Multas, recargos (y otros), § 10.2.3)": [2, 3, 6],
        }
        for escrito, posiciones in casos.items():
            with self.subTest(escrito):
                self.assertEqual(self.enviados(escrito), [APARTADOS[n] for n in posiciones])

    def test_el_titulo_entero_manda(self):
        self.leido(texto=numerado("Uso", "Uso diario", "Uso de noche") + "[p. 1] Portada.\n")
        self.assertEqual(self.enviados("(§ Uso)"), ["Uso"])

    def test_dos_documentos_con_el_mismo_titulo_el_entero_vale_y_su_comienzo_no(self):
        self.leido(texto=self.TEXTO)
        self.leido(WEB, numerado("9.2. Common Methods") + "[p. 1] Otra portada.\n")
        citas = [f"[[{DOC}|p. 1]]", f"[[{WEB}|p. 1]]"]
        self.borrador_de(f"Según {AUTOR}.\n\n- Mira (§ 9.2. Common Methods).", citas)
        self.responde([entrada(n) for n in range(1, 8)])
        self.sale(0)
        self.borrador_de(f"Según {AUTOR}.\n\n- Mira (§ 9.2).", citas)
        self.falta("vale para más de un título")

    def test_un_comienzo_dudoso_o_inventado_no_se_adivina_y_no_gasta(self):
        self.leido(texto=self.TEXTO)
        self.paginas({})
        dudosos = ("(§ Anexo)", "(§ Artículo)", "(§ 9.2.2, § Anexo y § 10.2.3)")
        inventados = ("(§ 9)", "(§ 9.2.3)", "(§ 9.2.2. Idem)", "(§ Artículo 1)", "(§ Anexo C)", "(§ 9.2.2, § 9.9)")
        for motivo, casos in (("vale para más de un título", dudosos), ("que no está en su documento", inventados)):
            for escrito in casos:
                with self.subTest(escrito):
                    self.borrador_de(f"Según {AUTOR}. Se purga {escrito}.", [f"[[{DOC}|p. 1]]"])
                    self.sin_gastar(motivo)
        self.borrador_de(f"Según {AUTOR}. Se purga (§ Anexo).", [f"[[{DOC}|p. 1]]"])
        dicho = self.verificar().stderr
        self.assertIn("(§ Anexo)", dicho)
        self.assertIn("entero", dicho)
        for titulo in ("Anexo A", "Anexo B"):
            self.assertNotIn(titulo, dicho)

    def test_en_fuentes_hace_falta_el_titulo_entero(self):
        self.leido(texto=self.TEXTO)
        self.paginas({})
        self.borrador_de(f"Según {AUTOR}.", [f"[[{DOC}|§ 9.2.2]]"])
        self.sin_gastar("el lugar «§ 9.2.2» no está en el documento")

    def test_un_comienzo_entre_parentesis_no_es_un_dato(self):
        self.leido(texto=self.TEXTO)
        lineas = {
            "- Revisa la bomba (§ 9.2.2).": "consejo",
            "- Revisa las dos (§ 9.2.2, § 15.6.4 y p. 1).": "consejo",
            "- Usa 3 filtros (§ 9.2.2).": "consejo_con_dato",
        }
        for linea, veredicto in lineas.items():
            with self.subTest(linea):
                self.borrador_de(f"Según {AUTOR}. Se purga.\n\n{linea}", [f"[[{DOC}|p. 1]]"])
                self.responde([entrada(n) for n in range(1, 7)])
                self.verificar()
                self.assertEqual(set(self.registro()["recuento"]), {"consejo", veredicto})


class MilesDeTitulos(unittest.TestCase):
    TITULOS = 3_000

    def test_no_atascan_ni_con_un_cuerpo_hecho_para_ello(self):
        texto = "".join(f"[§ {n}. Regla {n} del reglamento de pruebas] Algo.\n" for n in range(1, self.TITULOS + 1))
        lista = ", ".join(f"§ {n}" for n in range(1, self.TITULOS + 1))
        cuerpo = f"- Todas ({lista}).\n- Una y otra vez: {'(§ 1) (§ 2.) ' * 1_000}\n" + "- (§ 7, " * 1_000 + "§ 7)\n"
        campos = {"fuentes": [f"[[{DOC}|§ 1. Regla 1 del reglamento de pruebas]]"]}
        with mock.patch.object(verificar.cerebro, "lectura_terminada", return_value=texto):
            # Tiempo de procesador: las pruebas corren repartidas y el reloj mediría también a las demás.
            inicio = time.process_time()
            textos, sin_dato = verificar.textos_de(f"---\n---\n{cuerpo}", campos)
            # También una lista sin cerrar, como la que puede traer un campo de la cabecera.
            for linea in (*cuerpo.splitlines(), f"cuando_usar: ({lista} y sin cerrar"):
                sin_dato.sub("", linea)
            tardo = time.process_time() - inicio
        self.assertIn("§ 3000.", textos[DOC][0])
        self.assertLess(tardo, 2)


class NoCabe(Documentos):
    def apartado(self, parrafos):
        return "## Uso diario\n" + "".join(parrafo("§ Uso diario", "bombas", 1000) for _ in range(parrafos))

    def test_si_es_por_lo_citado_lo_dice_y_no_culpa_a_la_documentacion(self):
        self.leido(texto=self.apartado(600))
        self.borrador_de(f"Según {AUTOR}.", [f"[[{DOC}|§ Uso diario]]"])
        self.sin_gastar("cita un apartado más concreto")
        dicho = self.verificar().stderr
        self.assertGreater(int(re.search(r"lo citado de los documentos trae (\d+) caracteres", dicho)[1]), 600_000)
        for texto in ("documentación más corta", "bombas", "Uso diario"):
            self.assertNotIn(texto, dicho)

    def test_si_es_por_la_documentacion_el_aviso_de_siempre(self):
        self.paginas({verificando.DOC: ("text/markdown", "palabra " * 70_000)})
        for caso, parrafos in (("poco citado", 1), ("mucho citado, pero menos que la documentación", 400)):
            with self.subTest(caso):
                self.leido(texto=self.apartado(parrafos))
                self.borrador_de(f"Según {AUTOR}.", [f"[[{DOC}|§ Uso diario]]"], contrastado=verificando.DOC)
                self.falta("caracteres): usa documentación más corta", "reintentos", "--entera")
                self.assertFalse(self.llamo_al_modelo())


class Privada(Documentos):
    def test_un_borrador_privado_se_comprueba_con_su_documento_privado(self):
        self.leido(destino="privado\n")
        (self.repo / "borradores" / "reintentos.md").unlink()
        texto = nota_privada(f"{CUERPO}\n", atribuir=False, fuentes=[f"[[{DOC}|p. 2]]", f"[[{DOC}|§ Uso diario]]"])
        self.escribir_privado("borradores/plan-de-bombas.md", texto)
        self.sale(0, "plan-de-bombas")
        self.assertIn("apagar la caldera grande", self.original())


if __name__ == "__main__":
    unittest.main()
