"""`modelo.py`, la única consulta a `claude`: con uno de mentira y datos inventados."""

import ast
import os
import sys
import unittest
from unittest import mock

from falsos import RAIZ, Maquina

sys.path.insert(0, str(RAIZ / "scripts"))
import extraer  # noqa: E402
import modelo  # noqa: E402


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
    def test_tiempo_agotado(self):
        self.falso("claude", "time.sleep(30)\n")
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch.object(modelo, "TIEMPO_MAXIMO", 0.5):
            with self.assertRaises(extraer.Fallo) as fallo:
                modelo.consultar("petición", "reglas", {}, "", self.base)
        self.assertIn("tardó demasiado", str(fallo.exception))


if __name__ == "__main__":
    unittest.main()
