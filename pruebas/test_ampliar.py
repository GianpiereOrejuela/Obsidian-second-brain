"""Reemplazar una nota publicada no pierde nada sin que la persona lo vea."""

import datetime
import hashlib
import json
import unittest

from base import CUERPO, VIDEO, Cerebro, hoy, nota

DOC = "https://docs.example.com/reintentos.md"
OTRO = "-otro_video"
FUENTE = f"[[{VIDEO}|02:15]]"


class Ampliar(Cerebro):
    def setUp(self):
        super().setUp()
        self.borrador("base", nota("Otra nota inventada.\n"))
        self.aprobar("base")

    def publicar_anterior(self, cuerpo=CUERPO, **cambios):
        self.borrador(texto=nota(cuerpo, **{"contrastado": DOC, "complementa": ["[[base]]"], **cambios}))
        self.aprobar()

    def reemplazo(self, cuerpo=CUERPO, **cambios):
        self.borrador(texto=nota(cuerpo, **{"contrastado": DOC, "complementa": ["[[base]]"], **cambios}))

    def comprobada(self):
        """La verificación limpia que habría dejado `verificar.py` para el borrador tal como está."""
        texto = self.leer("borradores/reintentos.md")
        documentos = [DOC] if f"contrastado: {DOC}" in texto else []
        registro = {
            "huella": hashlib.sha256(texto.encode()).hexdigest(),
            "borrador": str((self.repo / "borradores" / "reintentos.md").resolve()),
            "fecha": hoy().isoformat(),
            "documentos": documentos,
            "recuento": {"video": 1},
            "avisos": 0,
            "instrucciones_a_ia": False,
        }
        ruta = self.datos / "verificaciones" / "reintentos.json"
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_text(json.dumps(registro), encoding="utf-8")

    def validar(self):
        resultado = self.cerebro("validar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stderr

    def mostrar(self):
        resultado = self.cerebro("mostrar", "reintentos")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout


class PorUnir(Ampliar):
    def test_validar_mostrar_y_aprobar_rechazan_un_borrador_sin_unir(self):
        self.publicar_anterior()
        for titulo in ("## Por unir", "## Por unir  ", "### por unir"):
            with self.subTest(titulo):
                self.reemplazo(f"{CUERPO}\n{titulo}\n\nAlgo nuevo.\n")
                self.rechaza("falta unirla")
                mostrado = self.cerebro("mostrar", "reintentos")
                self.assertNotEqual(mostrado.returncode, 0)
                self.assertIn("falta unirla", mostrado.stderr)
        self.comprobada()
        antes = self.estado()
        resultado = self.cerebro("aprobar", "reintentos", "--verificada")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("falta unirla", resultado.stderr)
        self.assertEqual(self.estado(), antes)

    def test_las_palabras_por_unir_en_una_frase_no_son_la_seccion(self):
        self.borrador(texto=nota(f"{CUERPO}\nQuedan dos cabos por unir.\n"))
        self.validar()


class Perdidas(Ampliar):
    CASOS = {
        "la fuente": ({"fuentes": [f"[[{VIDEO}|1:02:03]]"]}, f"pierde la fuente {FUENTE}"),
        "un enlace": ({"complementa": []}, "pierde de «complementa» el enlace [[base]]"),
        "un enlace que cambia de relación": (
            {"complementa": [], "requiere": ["[[base]]"]},
            "pierde de «complementa» el enlace [[base]]",
        ),
        "el respaldo": ({"respaldo": "corroborado"}, "baja «respaldo» de oficial a corroborado"),
        "el respaldo del todo": ({"contrastado": "solo-fuente"}, "baja «respaldo» de oficial a solo-fuente"),
    }

    def test_sin_huella_se_niega_y_lo_nombra(self):
        for nombre, (cambios, motivo) in self.CASOS.items():
            with self.subTest(nombre):
                self.setUp()
                self.publicar_anterior()
                self.reemplazo(**cambios)
                self.comprobada()
                antes = self.estado()
                resultado = self.cerebro("aprobar", "reintentos", "--verificada")
                self.assertEqual(resultado.returncode, 1, resultado.stdout + resultado.stderr)
                self.assertIn(motivo, resultado.stderr)
                self.assertEqual(self.estado(), antes)

    def test_con_huella_se_puede_y_mostrar_lo_ensena_arriba(self):
        for nombre, (cambios, motivo) in self.CASOS.items():
            with self.subTest(nombre):
                self.setUp()
                self.publicar_anterior()
                self.reemplazo(**cambios)
                self.assertIn(motivo, self.validar())
                salida = self.mostrar()
                self.assertIn(motivo, salida)
                self.assertLess(salida.index(motivo), salida.index("=== conocimientos/reintentos.md ==="))
                self.aprobar()

    def test_bajar_desde_corroborado_tambien_cuenta(self):
        self.publicar_anterior(respaldo="corroborado")
        self.reemplazo(contrastado="solo-fuente")
        self.assertIn("baja «respaldo» de corroborado a solo-fuente", self.validar())

    def test_ganar_fuentes_enlaces_y_respaldo_se_publica_sin_huella(self):
        self.publicar_anterior(contrastado="solo-fuente", complementa=[])
        self.reemplazo(fuentes=[FUENTE, f"[[{VIDEO}|1:02:03]]"])
        self.comprobada()
        resultado = self.cerebro("aprobar", "reintentos", "--verificada")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_un_enlace_vacio_en_la_anterior_no_estorba(self):
        self.publicar_anterior(complementa=None)
        self.reemplazo(complementa=[])
        self.comprobada()
        resultado = self.cerebro("aprobar", "reintentos", "--verificada")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class Lineas(Ampliar):
    def test_avisa_sin_fallar_de_las_lineas_que_ya_no_estan_y_las_ensena(self):
        self.publicar_anterior()
        self.reemplazo(CUERPO.replace("- Detente al quinto intento.\n", "- Detente al tercer intento.\n"))
        aviso = self.validar()
        salida = self.mostrar()
        for texto in (aviso, salida):
            self.assertIn("ya no están", texto)
            self.assertIn("- Detente al quinto intento.", texto.split("===")[0])
        self.assertNotIn("Empieza en 2 segundos", aviso)
        self.comprobada()
        resultado = self.cerebro("aprobar", "reintentos", "--verificada")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_mover_o_sangrar_una_linea_no_es_perderla(self):
        self.publicar_anterior()
        self.reemplazo(f"Según Canal Inventado. Espera cada vez más entre intentos.\n\n## Cómo\n\n"
                       "  - Detente al quinto intento.\n- Empieza en 2 segundos y duplica.\n- Y algo nuevo.\n")
        self.assertNotIn("ya no están", self.validar())
        self.assertNotIn("ya no están", self.mostrar())

    def test_una_linea_que_hoy_es_privada_no_se_repite(self):
        self.publicar_anterior()
        self.privadas("quinto intento")
        self.reemplazo(CUERPO.replace("- Detente al quinto intento.\n", ""))
        resultado = self.cerebro("validar", "reintentos")
        self.assertNotIn("quinto intento.", resultado.stdout + resultado.stderr)

    def test_una_nota_nueva_no_da_ningun_aviso_de_estos(self):
        self.borrador()
        for texto in (self.validar(), self.mostrar()):
            for frase in ("ya no están", "pierde", "baja «respaldo»"):
                self.assertNotIn(frase, texto)


if __name__ == "__main__":
    unittest.main()
