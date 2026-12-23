"""`conocimientos.base`: la tabla de Obsidian solo puede usar propiedades que las notas tengan."""

import re
import sys
import unittest

import yaml

from falsos import RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))
import cerebro  # noqa: E402

CARPETAS = {"Notas": "conocimientos", "Por tipo": "conocimientos", "Por revisar": "conocimientos", "Borradores": "borradores"}
CARPETAS["Privadas"] = "privado/conocimientos"  # el enlace a la raíz privada


def condiciones(filtro):
    """Los textos de un filtro, sea uno solo o un árbol `and`/`or`/`not`."""
    if isinstance(filtro, str):
        return [filtro]
    if isinstance(filtro, dict):
        filtro = [hijo for hijos in filtro.values() for hijo in hijos]
    return [texto for hijo in filtro or [] for texto in condiciones(hijo)]


def propiedades(texto):
    """Lo que un filtro lee de la nota: ni cadenas, ni funciones, ni datos del archivo."""
    limpio = re.sub(r'"[^"]*"', " ", texto)
    limpio = re.sub(r"\bfile\.\w+", " ", limpio)
    limpio = re.sub(r"\b\w+\(", " ", limpio)
    return re.findall(r"[A-Za-z_][\w.]*", limpio)


class Base(unittest.TestCase):
    def setUp(self):
        self.base = yaml.safe_load((RAIZ / "conocimientos.base").read_text(encoding="utf-8"))
        self.vistas = {vista["name"]: vista for vista in self.base["views"]}

    def filtros(self, vista):
        return condiciones(self.base.get("filters")) + condiciones(self.vistas[vista].get("filters"))

    def usadas(self):
        usadas = list(self.base.get("properties", {}))
        usadas += [nombre for texto in condiciones(self.base.get("filters")) for nombre in propiedades(texto)]
        for vista in self.vistas.values():
            usadas += vista["order"]
            usadas += [orden["property"] for orden in vista.get("sort", [])]
            usadas += [vista["groupBy"]["property"]] if "groupBy" in vista else []
            usadas += [nombre for texto in condiciones(vista.get("filters")) for nombre in propiedades(texto)]
        return usadas

    def test_solo_usa_propiedades_del_contrato_de_la_nota(self):
        for nombre in self.usadas():
            if not nombre.startswith("file."):
                with self.subTest(nombre):
                    self.assertIn(nombre.removeprefix("note."), cerebro.CAMPOS_NOTA)
        self.assertNotIn("formulas", self.base)

    def test_tiene_sus_vistas_y_cada_una_mira_su_carpeta(self):
        self.assertEqual(list(self.vistas), list(CARPETAS))
        for nombre, carpeta in CARPETAS.items():
            with self.subTest(nombre):
                self.assertEqual(self.vistas[nombre]["type"], "table")
                # `file.folder` no incluye subcarpetas: así no salen las fichas ni `borradores/antes/`.
                self.assertIn(f'file.folder == "{carpeta}"', self.filtros(nombre))
                self.assertIn('file.ext == "md"', self.filtros(nombre))

    def test_las_notas_van_por_area_y_por_tipo_con_sus_columnas(self):
        for nombre, propiedad in (("Notas", "area"), ("Por tipo", "tipo")):
            with self.subTest(nombre):
                vista = self.vistas[nombre]
                self.assertEqual(vista["groupBy"], {"property": propiedad, "direction": "ASC"})
                for columna in ("area", "tipo", "para_que", "cuando_usar", "tags", "respaldo", "contrastado", "revisar"):
                    self.assertIn(columna, vista["order"])

    def test_por_revisar_mira_los_proximos_treinta_dias(self):
        self.assertIn('date(revisar) <= today() + "30d"', self.filtros("Por revisar"))

    def test_cada_columna_de_la_nota_tiene_titulo_en_castellano(self):
        titulos = self.base["properties"]
        for vista in self.vistas.values():
            for columna in vista["order"]:
                with self.subTest(columna):
                    # Obsidian quita `note.` de las columnas al guardar, pero lo deja en `properties`.
                    if not columna.startswith("file."):
                        self.assertIn(columna, cerebro.CAMPOS_NOTA)
                        columna = f"note.{columna}"
                    self.assertTrue(titulos[columna]["displayName"])


if __name__ == "__main__":
    unittest.main()
