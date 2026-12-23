"""`modelo.py`, la única consulta a `claude`: con uno de mentira y datos inventados."""

import ast
import contextlib
import datetime
import io
import json
import os
import sys
import unittest
from unittest import mock

from falsos import RAIZ, Maquina

sys.path.insert(0, str(RAIZ / "scripts"))
import extraer  # noqa: E402
import modelo  # noqa: E402

VIDEO = "vid-Ejemplo"
OTRO = "otroVideo_1"
# El `usage` de una consulta de verdad, con cifras: la caché leída no cuenta.
USO = {"input_tokens": 2, "cache_creation_input_tokens": 51198, "cache_read_input_tokens": 1588, "output_tokens": 3620}
GASTADO = 54_820
PREVISTO = 4_007  # (8 + 6 + 2 caracteres) / 2,5 + 4.000, redondeado hacia arriba

CLAUDE = """
sys.stdin.read()
print(guion.get("salida", ""))
sys.exit(guion.get("codigo", 0))
"""


def sobre(uso=USO, **cambios):
    base = {"is_error": False, "structured_output": {"vale": True}, "usage": uso, **cambios}
    return json.dumps({clave: valor for clave, valor in base.items() if valor is not None})


def hace(**cuanto):
    return (datetime.datetime.now().astimezone() - datetime.timedelta(**cuanto)).isoformat(timespec="seconds")


class UnSoloSitio(unittest.TestCase):
    def test_solo_modelo_nombra_el_programa_claude(self):
        con_el_nombre = [
            ruta.name
            for ruta in sorted((RAIZ / "scripts").glob("*.py"))
            if any(
                isinstance(nodo, ast.Constant) and nodo.value == "claude"
                for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8")))
            )
        ]
        self.assertEqual(con_el_nombre, ["modelo.py"])


class Consulta(Maquina):
    def setUp(self):
        super().setUp()
        self.falso("claude", CLAUDE)
        self.guionizar(salida=sobre())
        parche = mock.patch.dict(os.environ, self.entorno, clear=True)
        parche.start()
        self.addCleanup(parche.stop)
        self.errores = io.StringIO()

    def consultar(self, videos=(VIDEO,), tope=modelo.TOPE, **cambios):
        datos = {"peticion": "petición", "reglas": "reglas", "esquema": {}, "herramientas": "", "carpeta": self.base, **cambios}
        with contextlib.redirect_stderr(self.errores):
            return modelo.consultar("verificar", videos=list(videos), tope=tope, **datos)

    def registro(self, video=VIDEO):
        return self.datos / "gastos" / f"{video}.jsonl"

    def apuntes(self, video=VIDEO):
        ruta = self.registro(video)
        return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()] if ruta.exists() else []

    def apuntar(self, tokens, video=VIDEO, fecha=None):
        self.registro(video).parent.mkdir(parents=True, exist_ok=True)
        with self.registro(video).open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps({"fecha": fecha or hace(), "tokens": tokens}) + "\n")

    def falla(self, **opciones):
        with self.assertRaises(extraer.Fallo) as fallo:
            self.consultar(**opciones)
        return fallo.exception


class Gasto(Consulta):
    def test_apunta_lo_medido_sin_la_cache_leida_ni_nada_del_contenido(self):
        self.guionizar(salida=sobre(total_cost_usd=0.21, result="lo que respondió"))
        self.assertEqual(self.consultar(), {"vale": True})
        (apunte,) = self.apuntes()
        fecha = datetime.datetime.fromisoformat(apunte.pop("fecha"))
        self.assertIsNotNone(fecha.tzinfo)
        self.assertEqual(apunte, {"orden": "verificar", "tokens": GASTADO, "medido": True, "usd": 0.21})

    def test_una_consulta_acabada_en_error_tambien_se_apunta(self):
        for nombre, guion in {
            "código": dict(salida=sobre(), codigo=1),
            "is_error": dict(salida=sobre(is_error=True), codigo=0),
        }.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(**guion)
                self.falla()
                self.assertEqual([(a["tokens"], a["medido"]) for a in self.apuntes()], [(GASTADO, True)])

    def test_si_no_se_sabe_lo_gastado_se_apunta_lo_previsto(self):
        casos = {
            "salida ilegible": "nada que leer",
            "sin salida": "",
            "no es un objeto": "[1]",
            "sin usage": sobre(uso=None),
            "usage que no es un objeto": sobre(uso=7),
            "falta una cifra": sobre(uso={"input_tokens": 2, "output_tokens": 3}),
            "cifra de texto": sobre(uso={**USO, "output_tokens": "3620"}),
            "cifra con decimales": sobre(uso={**USO, "output_tokens": 1.5}),
            "cifra lógica": sobre(uso={**USO, "output_tokens": True}),
            "cifra negativa": sobre(uso={**USO, "output_tokens": -1}),
            "todo a cero": sobre(uso=dict.fromkeys(USO, 0)),
        }
        for nombre, salida in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(salida=salida)
                with contextlib.suppress(extraer.Fallo):
                    self.consultar()
                self.assertEqual([(a["tokens"], a["medido"]) for a in self.apuntes()], [(PREVISTO, False)])

    def test_ni_el_error_ni_el_gasto_repiten_la_respuesta(self):
        self.guionizar(salida="zorro violeta")
        self.assertNotIn("zorro", str(self.falla()) + self.errores.getvalue())

    def test_tiempo_agotado(self):
        self.falso("claude", "time.sleep(30)\n")
        with mock.patch.object(modelo, "TIEMPO_MAXIMO", 0.5):
            self.assertIn("tardó demasiado", str(self.falla()))
        self.assertEqual([(a["tokens"], a["medido"]) for a in self.apuntes()], [(PREVISTO, False)])

    def test_un_coste_que_no_es_un_numero_no_se_apunta(self):
        self.guionizar(salida=sobre(total_cost_usd="gratis"))
        self.consultar()
        self.assertNotIn("usd", self.apuntes()[0])

    def test_anade_una_linea_por_consulta_en_cada_video(self):
        self.consultar(videos=(VIDEO, OTRO))
        self.consultar()
        self.assertEqual([a["tokens"] for a in self.apuntes(VIDEO)], [GASTADO, GASTADO])
        self.assertEqual([a["tokens"] for a in self.apuntes(OTRO)], [GASTADO])

    def test_dice_antes_lo_previsto_y_despues_lo_gastado(self):
        self.apuntar(1_234)
        self.consultar()
        antes, despues = self.errores.getvalue().splitlines()
        for texto in ("previstos 4.007 tokens", VIDEO, "1.234", "500.000"):
            self.assertIn(texto, antes)
        for texto in ("54.820 tokens", "medidos", VIDEO, "56.054"):
            self.assertIn(texto, despues)


class Prevision(Consulta):
    def previsto(self, **cambios):
        self.guionizar(salida="")
        self.falla(**cambios)
        return self.apuntes()[-1]["tokens"]

    def test_cuenta_caracteres_fijos_y_fotogramas(self):
        self.assertEqual(self.previsto(), PREVISTO)
        self.assertEqual(self.previsto(peticion="a" * 1_008), PREVISTO + 400)
        self.assertEqual(self.previsto(reglas="a" * 1_006), PREVISTO + 400)
        self.assertEqual(self.previsto(leidos=1_000), PREVISTO + 400)
        self.assertEqual(self.previsto(fotogramas=2), PREVISTO + 3_200)


class Tope(Consulta):
    def test_una_consulta_que_pasa_del_tope_no_empieza(self):
        self.apuntar(1_000)
        antes = self.registro().read_bytes()
        fallo = self.falla(tope=1_000 + PREVISTO - 1)
        self.assertEqual(fallo.codigo, 4)
        for texto in (VIDEO, "1.000", "4.007", "5.006", "--tope"):
            self.assertIn(texto, str(fallo))
        self.assertEqual(self.llamadas("claude"), [])
        self.assertEqual(self.registro().read_bytes(), antes)

    def test_justo_en_el_tope_empieza(self):
        self.apuntar(1_000)
        self.consultar(tope=1_000 + PREVISTO)
        self.assertEqual(len(self.llamadas("claude")), 1)

    def test_lo_que_vendra_despues_cuenta_en_el_tope_y_no_en_lo_apuntado(self):
        self.assertIn("5.007", str(self.falla(tope=PREVISTO + 999, despues=1_000)))
        self.assertEqual(self.llamadas("claude"), [])
        self.guionizar(salida=sobre(uso=None))
        self.consultar(tope=PREVISTO + 1_000, despues=1_000)
        self.assertEqual([a["tokens"] for a in self.apuntes()], [PREVISTO])

    def test_basta_que_pase_un_video_y_no_apunta_en_ninguno(self):
        self.apuntar(modelo.TOPE, video=OTRO)
        self.assertIn(OTRO, str(self.falla(videos=(VIDEO, OTRO))))
        self.assertEqual(self.llamadas("claude"), [])
        self.assertFalse(self.registro(VIDEO).exists())
        self.assertEqual(len(self.apuntes(OTRO)), 1)

    def test_solo_cuentan_las_ultimas_24_horas(self):
        self.apuntar(modelo.TOPE, fecha=hace(hours=25))
        self.consultar()
        self.apuntar(modelo.TOPE, fecha=hace(hours=23))
        self.assertEqual(self.falla().codigo, 4)

    def test_un_registro_ilegible_para_y_dice_cual(self):
        fecha = hace()
        casos = {
            "basura": b"nada que leer\n",
            "línea a medias": b'{"fecha": "',
            "línea en blanco": b"\n",
            "no es texto": b"\xff\xfe\n",
            "no es un objeto": b"[1]\n",
            "sin fecha": b'{"tokens": 1}\n',
            "fecha sin zona": b'{"fecha": "2026-01-02T03:04:05", "tokens": 1}\n',
            "tokens de texto": json.dumps({"fecha": fecha, "tokens": "1"}).encode(),
            "tokens a cero": json.dumps({"fecha": fecha, "tokens": 0}).encode(),
            "tokens negativos": json.dumps({"fecha": fecha, "tokens": -5}).encode(),
        }
        self.registro().parent.mkdir(parents=True)
        for nombre, datos in casos.items():
            with self.subTest(nombre):
                self.registro().write_bytes(datos)
                fallo = self.falla()
                self.assertIn(str(self.registro()), str(fallo))
                self.assertNotEqual(fallo.codigo, 4)
                self.assertEqual(self.registro().read_bytes(), datos)
        self.assertEqual(self.llamadas("claude"), [])

    def test_si_no_se_va_a_poder_apuntar_no_consulta(self):
        self.registro().parent.mkdir(parents=True)
        self.registro().parent.chmod(0o555)
        self.addCleanup(self.registro().parent.chmod, 0o755)
        self.assertIn(str(self.registro()), str(self.falla()))
        self.assertEqual(self.llamadas("claude"), [])


if __name__ == "__main__":
    unittest.main()
