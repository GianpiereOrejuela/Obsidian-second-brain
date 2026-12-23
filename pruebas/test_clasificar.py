"""`clasificar` cambia área, tipo y temas de notas publicadas en un commit, y nada más."""

import datetime
import unittest

from base import OMITIR, PRIVADA, VIDEO, Cerebro, ficha, nota

DOC = "https://docs.example.com/reintentos.md"
# Fechas que no son las de hoy: si `clasificar` volviera a sellar la nota, se vería.
SELLOS = {"aprobado": datetime.date(2026, 1, 2), "revisar": datetime.date(2030, 3, 4)}
UNA = "reintentos\tia\tpractica\tclaude-code, anthropic"
OTRA = "esperas\tprogramacion\ttecnica\treintentos"


class Clasificar(Cerebro):
    def setUp(self):
        super().setUp()
        self.publicada("reintentos", nota("Cuerpo uno.\n\ntipo: esto es del cuerpo.\n", contrastado=DOC, **SELLOS))
        self.publicada("esperas", nota("Cuerpo dos.\n", **SELLOS))
        self.escribir(f"fuentes/{VIDEO}.md", ficha() + "\n## Notas\n\n- [[esperas]]\n- [[reintentos]]\n")
        self.cerebro("indice")
        self.confirmar("dos notas")

    def publicada(self, slug, texto):
        (self.repo / "conocimientos" / f"{slug}.md").write_bytes(texto.encode())

    def nota_en_bytes(self, slug="reintentos"):
        return (self.repo / "conocimientos" / f"{slug}.md").read_bytes()

    def clasificar(self, *lineas):
        archivo = self.datos / "cambios.tsv"
        archivo.write_bytes("".join(f"{linea}\n" for linea in lineas).encode())
        return self.cerebro("clasificar", str(archivo))

    def clasifica(self, *lineas):
        resultado = self.clasificar(*lineas)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return resultado.stdout

    def se_niega(self, motivo, *lineas):
        antes = self.estado()
        resultado = self.clasificar(*lineas)
        self.assertEqual(resultado.returncode, 1, resultado.stdout + resultado.stderr)
        self.assertIn(motivo, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(self.estado(), antes)
        return resultado.stderr

    def test_cambia_las_notas_y_el_indice_en_un_solo_commit(self):
        cabeza = int(self.git("rev-list", "--count", "HEAD"))
        salida = self.clasifica(UNA, "", OTRA)
        self.assertIn("conocimientos/reintentos.md", salida)
        self.assertEqual(int(self.git("rev-list", "--count", "HEAD")), cabeza + 1)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "nota: clasificar 2 notas")
        self.assertEqual(
            self.git("show", "--name-only", "--format=", "HEAD").split(),
            ["INDICE.md", "conocimientos/esperas.md", "conocimientos/reintentos.md"],
        )
        indice = self.leer("INDICE.md")
        self.assertIn("## ia\n\n- [[reintentos]] (practica · claude-code, anthropic): ", indice)
        self.assertIn("## programacion\n\n- [[esperas]] (tecnica · reintentos · solo-fuente): ", indice)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.cerebro("validar").returncode, 0)

    def test_el_resto_de_la_nota_queda_byte_a_byte_tambien_las_fechas(self):
        antes = self.nota_en_bytes()
        self.clasifica(UNA)
        esperado = antes.replace(b"area: automatizacion\n", b"area: ia\n")
        esperado = esperado.replace(b"tipo: tecnica\ntags:\n- automatizacion\n", b"tipo: practica\ntags:\n- claude-code\n- anthropic\n")
        self.assertNotEqual(esperado, antes)
        self.assertEqual(self.nota_en_bytes(), esperado)
        for sello in (b"aprobado: 2026-01-02\n", b"revisar: 2030-03-04\n", b"tipo: esto es del cuerpo.\n"):
            self.assertIn(sello, self.nota_en_bytes())

    def test_respeta_bom_saltos_de_windows_y_la_forma_de_escribir_lo_que_no_cambia(self):
        texto = nota(**SELLOS).replace("tags:\n- automatizacion\n", "tags: [automatizacion]  # a mano\n")
        self.publicada("reintentos", "\ufeff" + texto.replace("\n", "\r\n"))
        self.confirmar("escrita a mano")
        antes = self.nota_en_bytes()
        self.clasifica("reintentos\tia\ttecnica\tautomatizacion")
        self.assertEqual(self.nota_en_bytes(), antes.replace(b"area: automatizacion\r\n", b"area: ia\r\n"))

    def test_cambia_temas_escritos_con_sangria(self):
        self.publicada("reintentos", nota(**SELLOS).replace("tags:\n- automatizacion\n", "tags:\n  - automatizacion\n  - webs\n"))
        self.confirmar("con sangría")
        antes = self.nota_en_bytes()
        self.clasifica("reintentos\tautomatizacion\ttecnica\tcolas")
        self.assertEqual(self.nota_en_bytes(), antes.replace(b"  - automatizacion\n  - webs\n", b"- colas\n"))

    def test_no_puede_subir_la_confianza_de_una_nota(self):
        self.se_niega("no tiene cuatro columnas", "esperas\tia\tpractica\treintentos\toficial")
        self.se_niega("no tiene cuatro columnas", f"esperas\tia\tpractica\treintentos\toficial\t{DOC}")
        self.clasifica("esperas\tia\tpractica\trespaldo, contrastado")
        self.assertIn(b"\nrespaldo: solo-fuente\ncontrastado: solo-fuente\n", self.nota_en_bytes("esperas"))

    def test_con_una_linea_mala_no_cambia_ninguna(self):
        casos = {
            "línea 2: no tiene cuatro columnas": "esperas\tia\tpractica",
            "línea 2: no hay ninguna nota publicada": "inventada\tia\tpractica\twebs",
            "línea 2: el área no está en CATALOGO.md": "esperas\tcocina\tpractica\twebs",
            "línea 2: el tipo no vale": "esperas\tia\treceta\twebs",
            "línea 2: algún tema no vale": "esperas\tia\tpractica\tdos palabras",
            "línea 2: la nota ya está en otra línea": UNA,
        }
        for motivo, mala in casos.items():
            with self.subTest(motivo):
                self.se_niega(motivo, UNA, mala)

    def test_junta_todos_los_fallos(self):
        salida = self.se_niega("línea 1", "esperas\tcocina\treceta\t")
        for motivo in ("el área", "el tipo", "algún tema"):
            self.assertIn(motivo, salida)

    def test_un_archivo_sin_lineas_o_que_no_existe(self):
        self.se_niega("no trae ninguna nota", "")
        resultado = self.cerebro("clasificar", "no-existe.tsv")
        self.assertEqual(resultado.returncode, 1)
        self.assertNotIn("Traceback", resultado.stderr)

    def test_sin_cambios_no_hay_commit(self):
        self.se_niega("no hay nada que publicar", "esperas\tautomatizacion\ttecnica\tautomatizacion")

    def test_un_tema_privado_o_que_pasa_del_tope_no_entra(self):
        privado = PRIVADA.lower().replace(" ", "_")
        self.privadas(PRIVADA, privado)
        salida = self.se_niega("lista privada", UNA.replace("anthropic", privado))
        self.assertNotIn(privado, salida)
        self.se_niega("el tope es 80", "esperas\tia\tpractica\t" + ", ".join(f"tema-{n}" for n in range(90)))

    def test_si_un_hook_cambia_el_commit_lo_deshace(self):
        gancho = self.repo / ".git" / "hooks" / "pre-commit"
        gancho.write_text('#!/bin/sh\necho extra >> conocimientos/reintentos.md\ngit add conocimientos\n', encoding="utf-8")
        gancho.chmod(0o755)
        self.se_niega("no quedó como se aprobó", UNA)

    def test_no_pisa_cambios_sin_commit(self):
        self.publicada("esperas", nota("Editada a medias.\n", **SELLOS))
        self.se_niega("cambios sin commit", UNA)

    def test_una_nota_sin_area_se_clasifica_antes_a_mano(self):
        self.publicada("esperas", nota(area=OMITIR, **SELLOS))
        self.confirmar("anterior al catálogo")
        self.se_niega("falta el campo «area»", UNA)


if __name__ == "__main__":
    unittest.main()
