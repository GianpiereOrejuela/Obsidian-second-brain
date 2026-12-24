"""Los scripts piden Python 3.10, que evalúa las anotaciones al importar; desde 3.14 una que no existe pasa sin verse."""

import importlib
import inspect
import sys
import typing
import unittest

from falsos import RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))


def anotados(modulo):
    """Las clases, los métodos y las funciones que define ese módulo."""
    for dato in vars(modulo).values():
        if getattr(dato, "__module__", None) != modulo.__name__:
            continue
        if inspect.isclass(dato):
            yield dato
            yield from filter(inspect.isfunction, vars(dato).values())
        elif inspect.isfunction(dato):
            yield dato


class Anotaciones(unittest.TestCase):
    def test_todas_nombran_algo_que_existe(self):
        rutas = sorted((RAIZ / "scripts").glob("*.py"))
        self.assertTrue(rutas)
        for ruta in rutas:
            for anotado in anotados(importlib.import_module(ruta.stem)):
                with self.subTest(f"{ruta.stem}.{anotado.__qualname__}"):
                    typing.get_type_hints(anotado)


if __name__ == "__main__":
    unittest.main()
