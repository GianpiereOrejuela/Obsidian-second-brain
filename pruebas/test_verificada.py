"""`aprobar --verificada` publica sin huella solo lo que un segundo modelo comprobó hoy, byte a byte."""

import datetime
import hashlib
import json
import unittest

from base import CUERPO, VIDEO, Cerebro, hoy, nota

DOC = "https://docs.example.com/reintentos.md"
MENSAJE = "Comprobada por un segundo modelo: 9 líneas, 3 con la documentación, 1 con el video, 4 consejos"


class Verificada(Cerebro):
    def setUp(self):
        super().setUp()
        self.borrador(texto=nota(contrastado=DOC))

    def comprobada(self, slug="reintentos", **cambios):
        """La verificación que habría dejado `verificar.py` para el borrador tal como está."""
        borrador = self.repo / "borradores" / f"{slug}.md"
        registro = {
            "huella": hashlib.sha256(borrador.read_bytes()).hexdigest(),
            "borrador": str(borrador.resolve()),
            "fecha": hoy().isoformat(),
            "documentos": [DOC],
            "recuento": {"documentacion": 3, "video": 1, "ficha": 1, "consejo": 4},
            "avisos": 0,
            "instrucciones_a_ia": False,
            **cambios,
        }
        ruta = self.datos / "verificaciones" / f"{slug}.json"
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_text(json.dumps(registro), encoding="utf-8")
        return ruta

    def aprobar_verificada(self):
        return self.cerebro("aprobar", "reintentos", "--verificada")

    def se_niega(self, motivo):
        antes = self.estado()
        resultado = self.aprobar_verificada()
        self.assertEqual(resultado.returncode, 1, resultado.stdout + resultado.stderr)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(self.estado(), antes)

    def test_publica_sin_huella_y_el_commit_cuenta_la_comprobacion(self):
        self.comprobada()
        resultado = self.aprobar_verificada()
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "nota: Reintentar con espera creciente")
        self.assertEqual(self.git("log", "-1", "--format=%b").strip(), MENSAJE)
        self.assertTrue((self.repo / "conocimientos" / "reintentos.md").is_file())
        self.assertTrue((self.repo / "fuentes" / f"{VIDEO}.md").is_file())
        self.assertFalse((self.repo / "borradores" / "reintentos.md").exists())

    def test_sin_verificacion(self):
        self.se_niega("no hay verificación")

    def test_el_borrador_cambio_despues(self):
        self.comprobada()
        self.escribir("borradores/reintentos.md", nota(CUERPO + "Una línea que nadie comprobó.\n", contrastado=DOC))
        self.se_niega("el borrador cambió")

    def test_no_es_de_hoy(self):
        self.comprobada(fecha=(hoy() - datetime.timedelta(days=1)).isoformat())
        self.se_niega("no es de hoy")

    def test_con_avisos(self):
        self.comprobada(avisos=2)
        self.se_niega("avisos")

    def test_con_ordenes_para_una_ia(self):
        self.comprobada(instrucciones_a_ia=True)
        self.se_niega("órdenes para una IA")

    def test_sin_la_documentacion_de_contrastado(self):
        self.comprobada(documentos=["https://docs.example.com/otra.md"])
        self.se_niega("contrastado")

    def test_solo_fuente_comprobada_sin_documentos_se_publica_y_el_commit_lo_dice(self):
        self.borrador(texto=nota())
        self.comprobada(documentos=[], recuento={"video": 3, "ficha": 1, "consejo": 4})
        resultado = self.aprobar_verificada()
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(
            self.git("log", "-1", "--format=%b").strip(),
            "Comprobada por un segundo modelo solo contra su fuente: 8 líneas, 3 con el video, 1 con la ficha, 4 consejos",
        )
        self.assertIn("respaldo: solo-fuente", self.leer("conocimientos/reintentos.md"))

    def test_solo_fuente_comprobada_con_documentos_no_y_dice_que_hacer(self):
        self.borrador(texto=nota())
        self.comprobada()
        for motivo in ("pon su URL en «contrastado»", "«respaldo»", "sin --doc"):
            with self.subTest(motivo):
                self.se_niega(motivo)

    def test_solo_fuente_exige_lo_demas_igual(self):
        self.borrador(texto=nota())
        casos = {
            "el borrador cambió": {"huella": "0" * 64},
            "no es de hoy": {"fecha": (hoy() - datetime.timedelta(days=1)).isoformat()},
            "avisos": {"avisos": 1},
            "órdenes para una IA": {"instrucciones_a_ia": True},
        }
        for motivo, cambios in casos.items():
            with self.subTest(motivo):
                self.comprobada(documentos=[], **cambios)
                self.se_niega(motivo)

    def test_con_pagina_no_vale_una_comprobacion_sin_documentos(self):
        self.comprobada(documentos=[])
        self.se_niega("contrastado")

    def test_una_verificacion_estropeada(self):
        casos = ["no es JSON", "[]", "{}", json.dumps({"avisos": 0})]
        ruta = self.comprobada()
        for texto in casos:
            with self.subTest(texto):
                ruta.write_text(texto, encoding="utf-8")
                self.se_niega("verificación")
        for campo, valor in (("recuento", None), ("documentos", None), ("avisos", "0"), ("instrucciones_a_ia", None)):
            with self.subTest(campo):
                self.comprobada(**{campo: valor})
                self.se_niega("verificación")

    def test_los_controles_de_siempre_siguen(self):
        self.privadas("fallo pasajero")
        self.comprobada()
        self.se_niega("lista privada")

    def test_se_pide_exactamente_una_de_las_dos(self):
        self.comprobada()
        antes = self.estado()
        for opciones in ([], ["--verificada", "--huella", "0" * 64]):
            with self.subTest(opciones):
                self.assertEqual(self.cerebro("aprobar", "reintentos", *opciones).returncode, 2)
        self.assertEqual(self.estado(), antes)


if __name__ == "__main__":
    unittest.main()
