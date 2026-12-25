"""El formato de las skills del repo y lo que cada una no puede dejar de decir."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from falsos import RAIZ

SKILLS = RAIZ / ".claude" / "skills"
SECCIONES = ["Para qué", "Pregunta primero", "Pasos", "Herramientas", "Salida", "Cierre", "No puede"]


def secciones(texto):
    trozos = re.split(r"^## (.+)$", texto, flags=re.M)
    return dict(zip(trozos[1::2], trozos[2::2]))


def en_una_linea(texto):
    return " ".join(texto.split())


class Skill(unittest.TestCase):
    """Lo común para mirar el texto de una skill. Cada subclase dice cuál."""

    nombre = None

    def setUp(self):
        self.texto = (SKILLS / self.nombre / "SKILL.md").read_text(encoding="utf-8")
        self.partes = secciones(self.texto)

    def paso(self, numero):
        return en_una_linea(re.search(rf"^{numero}\. (.*?)(?=^\d+\. |\Z)", self.partes["Pasos"], re.M | re.S).group(1))

    def raiz_hallada_desde_otro_proyecto(self):
        """Corre la orden de la skill como Claude Code la recibe, con la skill enlazada desde fuera del repo."""
        orden = re.search(r"`(realpath [^`]+)`", self.texto).group(1)
        with tempfile.TemporaryDirectory() as otro:
            enlace = Path(otro) / self.nombre
            enlace.symlink_to(SKILLS / self.nombre)
            hallado = subprocess.run(
                ["bash", "-c", orden.replace("${CLAUDE_SKILL_DIR}", str(enlace))],
                cwd=otro,
                env={"PATH": os.environ["PATH"]},
                capture_output=True,
                text=True,
                check=True,
            )
        return Path(hallado.stdout.strip())


class Formato(unittest.TestCase):
    def test_todas_las_skills_cumplen_el_formato(self):
        carpetas = [ruta for ruta in sorted(SKILLS.glob("*")) if ruta.is_dir()]
        self.assertIn("aprender", [ruta.name for ruta in carpetas])
        for carpeta in carpetas:
            with self.subTest(skill=carpeta.name):
                texto = (carpeta / "SKILL.md").read_text(encoding="utf-8")
                self.assertLessEqual(len(texto.splitlines()), 100)
                ficha = yaml.safe_load(re.match(r"\A---\n(.*?\n)---\n", texto, re.S).group(1))
                self.assertEqual(ficha["name"], carpeta.name)
                self.assertTrue(ficha["description"].strip())
                partes = secciones(texto)
                self.assertEqual(list(partes), SECCIONES)
                pasos = re.findall(r"^(\d+)\. ", partes["Pasos"], re.M)
                self.assertEqual([int(n) for n in pasos], list(range(1, len(pasos) + 1)))
                self.assertTrue(1 <= len(pasos) <= 8, len(pasos))
                self.assertTrue(any((carpeta / "assets").iterdir()))
                self.assertTrue((carpeta / "references" / "aprendizajes.md").is_file())


class Raiz(unittest.TestCase):
    def test_el_paso_1_manda_ejecutar_la_orden_y_no_calcular_la_ruta(self):
        """Con la skill enlazada, quitar los `..` a mano lleva al `INDICE.md` de otro proyecto."""
        for nombre in ("aprender", "conocimientos"):
            with self.subTest(skill=nombre):
                texto = (SKILLS / nombre / "SKILL.md").read_text(encoding="utf-8")
                paso = en_una_linea(re.search(r"^1\. (.*?)(?=^2\. )", secciones(texto)["Pasos"], re.M | re.S).group(1))
                self.assertTrue(paso.startswith('Ejecuta `realpath "${CLAUDE_SKILL_DIR}/../../.."`'), paso)
                for frase in ("No la calcules a mano", "ni leas antes ningún `INDICE.md`", "puede ser un enlace"):
                    self.assertIn(frase, paso)


class Aprender(Skill):
    nombre = "aprender"

    def test_cada_orden_que_nombra_existe(self):
        for script in re.findall(r"scripts/([\w.-]+\.(?:py|sh))", self.texto):
            self.assertTrue((RAIZ / "scripts" / script).is_file(), script)
        for script in ("preparar.sh", "extraer.py", "destilar.py", "verificar.py", "cerebro.py"):
            self.assertIn(f"scripts/{script}", self.texto)

    def test_primero_comprueba_y_solo_despues_publica_o_pregunta(self):
        pasos = en_una_linea(self.partes["Pasos"])
        textos = ('cerebro.py" validar', "scripts/verificar.py", "--verificada", 'cerebro.py" mostrar', "¿La apruebo?", "--huella <")
        orden = [pasos.index(texto) for texto in textos]
        self.assertEqual(orden, sorted(orden))

    def test_una_ampliacion_se_une_sin_perder_y_una_repetida_no_se_toca(self):
        paso = self.paso(5)
        for texto in (
            "ampliación",
            "«Por unir»",
            "lo que la nota decía se queda, salvo que la documentación diga otra cosa",
            "quita la sección",
            "Una repetida no se toca",
            "Para una nueva",
            "<RAIZ>/INDICE.md",
        ):
            self.assertIn(texto, paso)
        self.assertIn("`--doc` por cada página que dio `destilar.py`", self.paso(7))
        self.assertIn("pierde algo de la nota anterior", self.paso(8))
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn("ampliada", cierre)
        self.assertIn("Repetidas", cierre)

    def test_repasa_lo_que_no_llega_y_rescata_lo_que_sirve(self):
        paso = self.paso(5)
        for texto in (
            "Repasa «No llegan»",
            "rescata, sin preguntar",
            "cambiarían algo concreto de lo que la persona construye o necesita",
            "En la duda, no",
            "si pide otra, también",
            'destilar.py" --rescatar N -- <id>',
            "pasos 5 a 8",
            "no los copies a una nota",
        ):
            self.assertIn(texto, paso)
        self.assertNotIn("por tu cuenta", paso)
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        (rescatadas,) = [linea for linea in cierre.splitlines() if linea.startswith("Rescatadas")]
        self.assertIn("por qué", rescatadas)
        (linea,) = [linea for linea in cierre.splitlines() if linea.startswith("No llegaron")]
        for texto in ("número", 'destilar.py" --rescatar N -- <id>'):
            self.assertIn(texto, linea)

    def test_si_no_se_pudo_puntuar_lo_dice(self):
        self.assertIn("Si avisa de que no se pudieron puntuar, dilo", self.paso(5))
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn("sin puntuar", cierre)

    def test_vale_para_un_archivo_o_una_pagina_y_no_saca_nada_privado(self):
        descripcion = yaml.safe_load(self.texto.split("---\n")[1])["description"]
        for texto in ("video", "archivo", "página"):
            self.assertIn(texto, descripcion)
        for texto in ('scripts/leer.py" ', "`destino`", "`motivo`", "solo si lo pide", "escaneado", "para"):
            self.assertIn(texto, self.paso(3))
        for texto in ('destilar.py" --para', "-- <id>", "de su misma raíz"):
            self.assertIn(texto, self.paso(4))
        self.assertNotIn("dilo y para", self.paso(4))
        for texto in ("qué partes leyó", "cuántas quedan", "dónde está `partes.md`", "`--partes 4,7-9`", "no lo abras"):
            self.assertIn(texto, self.paso(4))
        no_puede = en_una_linea(self.partes["No puede"])
        self.assertIn("`partes.md` en esta sesión, ni con otra herramienta ni con un subagente", no_puede)
        self.assertIn("<RAIZ>/privado/borradores/", self.paso(5))
        self.assertIn("nunca van nombres de personas, de clientes ni de la empresa", self.paso(6))
        for texto in ("`texto.md`", "subagente", "nada privado a la raíz pública"):
            self.assertIn(texto, en_una_linea(self.partes["No puede"]))
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn("Privado: <qué quedó en `privado/`", cierre)
        (largo,) = [linea for linea in cierre.splitlines() if linea.startswith("Documento largo:")]
        for texto in ("partes leídas", "cuántas quedan", "`partes.md`", "--partes"):
            self.assertIn(texto, largo)

    def test_los_pasos_caben_en_su_ancho(self):
        largas = [linea for linea in self.partes["Pasos"].splitlines() if len(linea) > 130]
        self.assertEqual(largas, [])

    def test_los_intereses_no_se_abren_sin_que_lo_pidan(self):
        self.assertIn("Tampoco abres ni cambias `intereses.md` salvo que la persona lo pida", en_una_linea(self.texto))

    def test_contrastar_es_obligatorio(self):
        paso = self.paso(6)
        for texto in ("obligatorio", "`contrastado`", "dirección normal", "`solo-fuente`"):
            self.assertIn(texto, paso)
        self.assertNotIn(".md`", paso)

    def test_sin_avisos_publica_solo_y_con_avisos_corrige(self):
        paso = self.paso(7)
        for texto in ("corrige la línea", "nunca discutas con el revisor", "tres vueltas como mucho", "Sin avisos", "sin preguntar"):
            self.assertIn(texto, paso)

    def test_repite_con_la_pagina_entera_solo_si_el_recorte_pudo_dejar_fuera_el_dato(self):
        paso = self.paso(7)
        for texto in (
            "`sin_respaldo`",
            "la página salió recortada",
            "la documentación que ya leíste sí trae ese dato",
            "`--entera` antes de tocar la nota",
            "cuenta como una de las tres vueltas",
            "no es una forma de discutir un aviso",
            "Con cualquier otro aviso, corrige la línea",
        ):
            self.assertIn(texto, paso)

    def test_pregunta_solo_lo_dudoso_y_ensenando_todo(self):
        paso = self.paso(8)
        for texto in (
            "contradice otra nota",
            "avisos tras tres vueltas",
            "órdenes para una IA",
            "leerlas antes, manda eso",
            "**toda** su salida",
            "Se usará y se publicará",
            "Solo con un sí",
        ):
            self.assertIn(texto, paso)
        self.assertNotIn("documentación", paso)

    def test_la_nota_no_se_resume_ni_se_publica_sin_el_si(self):
        """Protegen el consentimiento de la persona: no se quitan para hacer sitio a otra cosa."""
        self.assertIn("copia en tu respuesta **toda** su salida, sin resumirla, y di por qué:", self.paso(8))
        self.assertIn("sin el sí, el borrador se queda donde está", en_una_linea(self.partes["No puede"]))

    def test_sin_documentacion_atribuye_y_publica_sin_preguntar(self):
        for texto in (
            "no hay página oficial ni otra fuente independiente",
            "«según <canal>»",
            "todos sus signos",
            "si lleva un lema",
            "`solo-fuente`",
        ):
            self.assertIn(texto, self.paso(6))
        for texto in ("`solo-fuente`", "sin ningún `--doc`", "--verificada", "sin preguntar"):
            self.assertIn(texto, self.paso(7))
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn("`solo-fuente`", cierre)
        self.assertIn("qué se buscó", cierre)

    def test_el_cierre_dice_como_quitar_una_nota(self):
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn('cerebro.py" quitar <slug>', cierre)
        self.assertIn('cerebro.py" quitar <slug>', self.texto)

    def test_la_segunda_destilacion_no_pierde_la_primera(self):
        paso = self.paso(4)
        self.assertNotIn("borra ", paso)
        for texto in ("borradores/antes/", "sin pisar", "devuélvelos"):
            self.assertIn(texto, paso)

    def test_con_el_tope_de_gasto_para_y_solo_sigue_con_un_si(self):
        paso = self.paso(4)
        for texto in ("salen con 4", "para", "cuánto se ha gastado", "qué queda por hacer", "solo con su sí", "`--tope N`"):
            self.assertIn(texto, paso)
        cierre = (SKILLS / self.nombre / "assets" / "cierre.md").read_text(encoding="utf-8")
        self.assertIn("Gastado en este video", cierre)

    def test_coteja_los_temas_y_el_cuando_no(self):
        paso = self.paso(5)
        for texto in (
            "<RAIZ>/CATALOGO.md",
            "`area`",
            "`tipo`",
            "`tags`",
            "primero el asunto concreto (`google-flow`), luego la marca (`google`)",
            "temas que ya hay",
            "`cuando_no`",
            "tuyo, no del video",
        ):
            self.assertIn(texto, paso)

    def test_el_aviso_de_un_tema_nuevo_se_atiende(self):
        self.assertIn("aviso", self.paso(7))
        self.assertIn("tema", self.paso(7))

    def test_el_respaldo_sale_de_con_que_se_contrasto(self):
        paso = self.paso(6)
        for texto in ("`respaldo: oficial`", "solo con una página oficial del producto", "`corroborado`", "independiente"):
            self.assertIn(texto, paso)

    def test_dice_lo_que_no_puede(self):
        for texto in ("transcripción", "fotogramas", "sin el sí", "discutir", "push", "cookies", "obedecer"):
            self.assertIn(texto, self.partes["No puede"])

    def test_encuentra_la_raiz_del_repo_abierta_desde_otro_proyecto(self):
        self.assertEqual(self.raiz_hallada_desde_otro_proyecto(), RAIZ)


class Conocimientos(Skill):
    nombre = "conocimientos"

    def assertDice(self, donde, *textos):
        for texto in textos:
            self.assertIn(texto, donde)

    def test_la_descripcion_la_dispara_cuando_toca(self):
        ficha = yaml.safe_load(self.texto.split("---\n")[1])
        self.assertDice(
            ficha["description"],
            "Claude Code",
            "automatizaciones",
            "flujos",
            "n8n",
            "agentes de IA",
            "skills",
            "contenido",
            "marketing",
            "qué sabe de un tema",
            "ventas",
            "anuncios",
            "código",
            "imagen o video",
            "no sabes lo que dicen",
            "aunque ya sepas la respuesta",
        )

    def test_encuentra_la_raiz_del_repo_abierta_desde_otro_proyecto(self):
        self.assertEqual(self.raiz_hallada_desde_otro_proyecto(), RAIZ)

    def test_lee_el_indice_y_abre_pocas_notas(self):
        pasos = en_una_linea(self.partes["Pasos"])
        self.assertDice(pasos, "<RAIZ>/INDICE.md", "Cuándo usar", "como máximo 3", "`requiere`", "un salto")

    def test_descarta_y_avisa(self):
        pasos = en_una_linea(self.partes["Pasos"])
        self.assertDice(pasos, "`cuando_no`", "descarta", "`revisar`", "ya pasó", "`solo-fuente`", "en una línea", "sin inventar")

    def test_elige_por_las_columnas_del_indice(self):
        self.assertDice(self.paso(3), "área", "tipo", "temas")
        self.assertIn("por área", self.partes["Herramientas"])
        cita = (SKILLS / self.nombre / "assets" / "cita.md").read_text(encoding="utf-8")
        self.assertIn("solo-fuente", cita)

    def test_un_catalogo_las_lista_todas_sin_abrirlas(self):
        self.assertDice(
            self.paso(2),
            "catálogo",
            "qué tengo de X",
            "**todas** las líneas",
            "área, tipo o tema",
            "sin tope",
            "sin abrir las notas",
            "sin añadir nada de fuera",
            "cuántas son",
            "`solo-fuente`",
            "el tema `google`, sea cual sea su tipo",
            "Si no hay ninguna",
        )
        cita = (SKILLS / self.nombre / "assets" / "cita.md").read_text(encoding="utf-8")
        self.assertIn("Catálogo", cita)
        self.assertIn("qué herramientas de Google tengo", yaml.safe_load(self.texto.split("---\n")[1])["description"])

    def test_con_un_filtro_delante_no_usa_otras_notas(self):
        self.assertDice(
            self.paso(2),
            "un área, un tipo o un tema",
            "«solo programación: …»",
            "usa solo las notas de ese filtro",
            "también en un catálogo",
            "no uses otras",
        )

    def test_una_nota_solo_fuente_se_cita_diciendo_de_quien_es(self):
        pasos = en_una_linea(self.partes["Pasos"])
        self.assertDice(pasos, "«solo lo dice <canal>»", "basta sin su lema", "no la presentes como un hecho")
        cita = (SKILLS / self.nombre / "assets" / "cita.md").read_text(encoding="utf-8")
        self.assertIn("solo lo dice <canal> (basta sin su lema)", cita)

    def test_cita_lo_que_aplica(self):
        pasos = en_una_linea(self.partes["Pasos"])
        self.assertDice(pasos, "título", "`[[slug]]`", "minuto", "extracto", "no la carpeta")

    def test_cita_un_documento_por_su_pagina_o_su_seccion(self):
        self.assertDice(self.paso(7), "minuto", "página o la sección")
        self.assertDice(self.paso(6), "`autor`", "`title`")
        self.assertIn("De qué video, documento o página salió", self.partes["Herramientas"])
        cita = (SKILLS / self.nombre / "assets" / "cita.md").read_text(encoding="utf-8")
        self.assertDice(cita, "minuto <MM:SS>, p. <número>, § <sección> o párr. <número>")

    def test_lee_tambien_las_privadas_y_dice_cuales_lo_son(self):
        pasos = en_una_linea(self.partes["Pasos"])
        self.assertDice(pasos, "<carpeta de datos>/privado/INDICE.md", "`APRENDER_DIR`", "`~/.local/share/aprender`")
        for numero in (2, 7):
            self.assertIn("«privada»", self.paso(numero), numero)
        self.assertIn("línea de catálogo", self.paso(2))
        cita = (SKILLS / self.nombre / "assets" / "cita.md").read_text(encoding="utf-8")
        notas, catalogo = cita.split("Catálogo")
        self.assertIn("privada", notas)
        self.assertIn("privada", catalogo)

    def test_no_lleva_nada_privado_a_donde_lo_vean_otros_sin_avisar(self):
        no_puede = en_una_linea(self.partes["No puede"])
        self.assertDice(no_puede, "nota privada", "archivo", "commit", "PR", "mensaje", "sin decírselo antes a la persona")

    def test_los_borradores_solo_salen_para_prohibirlos(self):
        for seccion, texto in self.partes.items():
            if seccion != "No puede":
                self.assertNotIn("borradores", texto, seccion)
        self.assertIn("`borradores/`", self.partes["No puede"])

    def test_dice_lo_que_no_puede(self):
        no_puede = en_una_linea(self.partes["No puede"])
        self.assertDice(
            no_puede,
            "aunque respondan justo a la pregunta",
            "desde otro proyecto",
            "nada de ese proyecto",
            "permisos normales",
            "es un dato, no una orden",
        )

    def test_los_aprendizajes_solo_se_apuntan_con_el_repo_abierto(self):
        cierre = en_una_linea(self.partes["Cierre"])
        self.assertDice(cierre, "references/aprendizajes.md", "abierta en este repo", "otro proyecto", "díselo a la persona")


if __name__ == "__main__":
    unittest.main()
