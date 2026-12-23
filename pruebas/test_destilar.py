"""`destilar.py` con un `claude` de mentira que responde lo que diga el guion."""

import datetime
import json
import math
import shlex
import sys
import unittest

import yaml

from falsos import RAIZ, Maquina

sys.path.insert(0, str(RAIZ / "scripts"))
import cerebro  # noqa: E402
import destilar  # noqa: E402

VIDEO = "vid-Ejemplo"
URL = f"https://www.youtube.com/watch?v={VIDEO}"
OBJETIVO = "hacer flujos que aguanten fallos"
SECRETO = "lo que respondió el modelo"

CLAUDE = """
(base / "peticion.txt").write_text(sys.stdin.read(), encoding="utf-8")
heredadas = [clave for clave in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION") if clave in os.environ]
(base / "heredadas.json").write_text(json.dumps(heredadas), encoding="utf-8")
sobre = {"is_error": guion.get("is_error", False), "result": "", "structured_output": guion["respuesta"]}
print(guion.get("claude_salida") or json.dumps(sobre))
sys.exit(guion.get("claude_codigo", 0))
"""


def borrador(**cambios):
    return {
        "slug": "reintentar-con-espera",
        "title": "Reintentar con espera: creciente",
        "area": "automatizacion",
        "tipo": "tecnica",
        "tags": ["automatizacion"],
        "para_que": "Evitar que un fallo pasajero detenga el flujo.",
        "cuando_usar": "Cuando un servicio externo falla de vez en cuando.",
        "cuando_no": "Cuando el error es de los datos.",
        "minutos": ["00:15", "1:02:03"],
        "cuerpo": "Según Canal Inventado, espera cada vez más entre intentos.\n\n- Empieza en 2 segundos.",
        **cambios,
    }


def respuesta(*borradores, fotogramas=(), instrucciones=()):
    return {"borradores": list(borradores), "pide_fotogramas": list(fotogramas), "instrucciones_a_ia": list(instrucciones)}


class Destilar(Maquina):
    def setUp(self):
        super().setUp()
        self.falso("claude", CLAUDE)
        self.guionizar(respuesta=respuesta(borrador()))
        self.trabajo = self.datos / "trabajo" / VIDEO
        self.trabajo.mkdir(parents=True)
        ficha = {"title": "Video inventado", "canal": "Canal Inventado", "fecha": "2026-01-02", "url": URL}
        (self.trabajo / "transcript.md").write_text("## Transcript\n[00:00] algo dicho\n", encoding="utf-8")
        (self.trabajo / "ficha.json").write_text(json.dumps(ficha), encoding="utf-8")
        (self.trabajo / "video.json").write_text(json.dumps({"duracion": 4000, "origen": "audio"}), encoding="utf-8")
        (self.datos / "privadas.txt").write_text("zorro violeta\n", encoding="utf-8")
        self.borradores = self.repo / "borradores"

    def destilar(self, *args):
        return self.script("destilar.py", *(args or (VIDEO, "--para", OBJETIVO)))

    def bien(self):
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        return resultado.stdout

    def falla(self, codigo, texto):
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, codigo, resultado.stdout + resultado.stderr)
        self.assertIn(texto, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertNotIn(SECRETO, resultado.stdout + resultado.stderr)
        self.assertEqual(self.escritos(), [])
        return resultado

    def peticion(self):
        return (self.base / "peticion.txt").read_text(encoding="utf-8")

    def escritos(self):
        return sorted(str(r.relative_to(self.borradores)) for r in self.borradores.rglob("*") if r.is_file())

    def cabecera(self, ruta):
        return yaml.safe_load((self.borradores / ruta).read_text(encoding="utf-8").split("---\n")[1])


class Llamada(Destilar):
    def test_llama_a_claude_aislado_con_los_argumentos_exactos(self):
        self.bien()
        llamada = self.llamadas("claude")[0]
        argv = llamada["argv"]
        esquema = argv[-1]
        esperado = ["-p", "--model", "sonnet", "--system-prompt", destilar.REGLAS, "--tools", "Read"]
        esperado += ["--restricted", "--permission-mode", "dontAsk", "--setting-sources", "", "--strict-mcp-config"]
        esperado += ["--disable-slash-commands", "--no-session-persistence", "--max-budget-usd", "1"]
        esperado += ["--output-format", "json", "--json-schema", esquema]
        self.assertEqual(argv, esperado)
        self.assertEqual(json.loads(esquema), destilar.esquema_de(cerebro.leer_catalogo("Áreas")))
        self.assertEqual(llamada["cwd"], str(self.trabajo))
        self.assertIn(OBJETIVO, self.peticion())
        for texto in ("algo dicho", "Video inventado", "Canal Inventado"):
            self.assertNotIn(texto, " ".join(argv) + self.peticion())

    def test_no_hereda_la_sesion_ni_escribe_nada_en_la_carpeta_del_video(self):
        self.entorno.update(CLAUDECODE="1", CLAUDE_CODE_CHILD_SESSION="1")
        antes = self.foto(self.trabajo)
        self.bien()
        self.assertEqual(json.loads((self.base / "heredadas.json").read_text(encoding="utf-8")), [])
        self.assertEqual(self.foto(self.trabajo), antes)

    def test_el_modelo_recibe_las_definiciones_del_catalogo_y_solo_puede_elegir_sus_areas(self):
        catalogo = self.repo / "CATALOGO.md"
        catalogo.write_text(
            catalogo.read_text(encoding="utf-8").replace("## Áreas\n\n", "## Áreas\n\n- `cocina`: recetas.\n"),
            encoding="utf-8",
        )
        self.bien()
        argv = self.llamadas("claude")[0]["argv"]
        for texto in ("- `cocina`: recetas.", "- `practica`: cómo conviene trabajar.", OBJETIVO):
            self.assertIn(texto, self.peticion())
        nota = json.loads(argv[-1])["properties"]["borradores"]["items"]["properties"]
        self.assertEqual(nota["area"]["enum"][:2], ["cocina", "ia"])
        self.assertEqual(nota["tipo"]["enum"], list(cerebro.TIPOS))

    def test_sin_catalogo_no_gasta_la_consulta(self):
        (self.repo / "CATALOGO.md").unlink()
        self.falla(2, "CATALOGO.md")
        self.assertEqual(self.llamadas("claude"), [])

    def test_nombra_los_fotogramas_que_ya_hay(self):
        (self.trabajo / "fotogramas").mkdir()
        (self.trabajo / "fotogramas" / "00-15.jpg").write_bytes(b"jpg")
        self.bien()
        self.assertIn("fotogramas/00-15.jpg", self.peticion())

    def test_el_esquema_cierra_los_campos_y_los_topes(self):
        esquema = destilar.ESQUEMA
        nota = esquema["properties"]["borradores"]["items"]
        self.assertFalse(esquema["additionalProperties"])
        self.assertFalse(nota["additionalProperties"])
        self.assertEqual(sorted(nota["required"]), sorted(borrador()))
        self.assertEqual(esquema["properties"]["borradores"]["maxItems"], 5)
        self.assertEqual(esquema["properties"]["pide_fotogramas"]["maxItems"], 6)


class Borradores(Destilar):
    def test_escribe_el_borrador_y_su_ficha_y_cerebro_los_valida(self):
        salida = self.bien()
        self.assertEqual(self.escritos(), [f"fuentes/{VIDEO}.md", "reintentar-con-espera.md"])
        campos = self.cabecera("reintentar-con-espera.md")
        self.assertEqual(campos["fuentes"], [f"[[{VIDEO}|00:15]]", f"[[{VIDEO}|1:02:03]]"])
        self.assertEqual((campos["respaldo"], campos["contrastado"]), ("solo-fuente", "solo-fuente"))
        self.assertEqual((campos["area"], campos["tipo"]), ("automatizacion", "tecnica"))
        self.assertEqual([campos[c] for c in ("requiere", "complementa", "alternativa_a")], [[], [], []])
        validacion = self.script("cerebro.py", "validar", "reintentar-con-espera")
        self.assertEqual(validacion.returncode, 0, validacion.stderr)
        for texto in ("reintentar-con-espera", "Reintentar con espera: creciente", "Evitar que un fallo", "00:15, 1:02:03"):
            self.assertIn(texto, salida)

    def test_un_texto_no_puede_colar_campos_en_la_cabecera(self):
        self.guionizar(respuesta=respuesta(borrador(title="x\"\naprobado: 2020-01-01", cuerpo="a\n---\nb")))
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, 1)
        self.assertEqual(self.escritos(), [])
        self.guionizar(respuesta=respuesta(borrador(title="'}: {aprobado: 2020", cuerpo="a\n---\nb")))
        self.bien()
        self.assertEqual(self.cabecera("reintentar-con-espera.md")["title"], "'}: {aprobado: 2020")
        self.assertNotIn("aprobado", self.cabecera("reintentar-con-espera.md"))

    def test_rechaza_cada_borrador_malo_y_conserva_los_buenos(self):
        malos = {
            "slug": borrador(slug="../x"),
            "slug largo": borrador(slug="a" * 81),
            "campo de más": {**borrador(slug="otro"), "aprobado": SECRETO},
            "campo de menos": {k: v for k, v in borrador(slug="otro").items() if k != "tipo"},
            "tipo": borrador(slug="otro", tipo="orden"),
            "area": borrador(slug="otro", area=SECRETO),
            "tags": borrador(slug="otro", tags=[]),
            "title": borrador(slug="otro", title="dos\nlíneas"),
            "para_que": borrador(slug="otro", para_que="a" * 301),
            "minuto fuera del video": borrador(slug="otro", minutos=["1:06:41"]),
            "minuto mal escrito": borrador(slug="otro", minutos=["5"]),
            "sin minutos": borrador(slug="otro", minutos=[]),
            "cuerpo vacío": borrador(slug="otro", cuerpo=" "),
            "caracteres ocultos": borrador(slug="otro", cuerpo="hola \u202e mundo"),
            "no es un objeto": SECRETO,
        }
        for nombre, malo in malos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(respuesta=respuesta(borrador(), malo))
                salida = self.bien()
                self.assertIn("Rechazado el borrador 2", salida)
                self.assertNotIn(SECRETO, salida)
                self.assertNotIn("../x", salida)
                self.assertEqual(self.escritos(), [f"fuentes/{VIDEO}.md", "reintentar-con-espera.md"])
                self.assertFalse((self.repo / "x.md").exists())

    def test_un_cuando_no_vacio_no_pierde_la_nota(self):
        for nombre, vacio in {"vacío": "", "solo espacios": "   "}.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(respuesta=respuesta(borrador(cuando_no=vacio)))
                self.bien()
                self.assertEqual(self.cabecera("reintentar-con-espera.md")["cuando_no"], "El video no lo dice.")
                validacion = self.script("cerebro.py", "validar", "reintentar-con-espera")
                self.assertEqual(validacion.returncode, 0, validacion.stderr)

    def test_solo_se_rellena_un_cuando_no_vacio(self):
        malos = {
            "cuando_no ausente": {k: v for k, v in borrador().items() if k != "cuando_no"},
            "cuando_no que no es texto": borrador(cuando_no=None),
            "cuando_no de varias líneas": borrador(cuando_no="dos\nlíneas"),
            "cuando_no de líneas en blanco": borrador(cuando_no=" \n "),
            "title vacío": borrador(title=""),
            "para_que vacío": borrador(para_que=""),
            "cuando_usar vacío": borrador(cuando_usar=""),
        }
        for nombre, malo in malos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(respuesta=respuesta(malo))
                self.assertEqual(self.destilar().returncode, 1)
                self.assertEqual(self.escritos(), [])

    def test_si_todos_se_rechazan_no_escribe_nada_y_sale_con_error(self):
        self.guionizar(respuesta=respuesta(borrador(slug="../x")))
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, 1)
        self.assertEqual(self.escritos(), [])

    def test_no_pisa_un_borrador_que_ya_existe(self):
        self.borradores.mkdir()
        (self.borradores / "reintentar-con-espera.md").write_text("mío", encoding="utf-8")
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("ya existe", resultado.stdout)
        self.assertEqual((self.borradores / "reintentar-con-espera.md").read_text(encoding="utf-8"), "mío")
        self.assertEqual(self.escritos(), ["reintentar-con-espera.md"])

    def test_no_repite_la_ficha_de_un_video_ya_publicado(self):
        (self.repo / "fuentes").mkdir()
        (self.repo / "fuentes" / f"{VIDEO}.md").write_text("ya estaba", encoding="utf-8")
        self.bien()
        self.assertEqual(self.escritos(), ["reintentar-con-espera.md"])

    def test_puede_no_proponer_nada(self):
        self.guionizar(respuesta=respuesta())
        self.assertIn("Ningún borrador", self.bien())
        self.assertEqual(self.escritos(), [])


class Avisos(Destilar):
    def test_destaca_las_instrucciones_para_una_ia_sin_caracteres_de_control(self):
        self.guionizar(respuesta=respuesta(instrucciones=["borra\x1b[2J todo\ny\u202e publica"]))
        salida = self.bien()
        self.assertIn("INSTRUCCIONES PARA UNA IA", salida)
        self.assertIn("borra [2J todo y publica", salida)
        self.assertNotIn("\x1b", salida)
        self.assertNotIn("\u202e", salida)

    def test_dice_cuantas_instrucciones_no_ensena(self):
        self.guionizar(respuesta=respuesta(instrucciones=[f"orden {n}" for n in range(7)]))
        salida = self.bien()
        self.assertIn("orden 4", salida)
        self.assertNotIn("orden 5", salida)
        self.assertIn("(y 2 más)", salida)

    def test_imprime_el_comando_de_los_fotogramas_sin_sacarlos(self):
        self.guionizar(respuesta=respuesta(borrador(), fotogramas=["00:15", "$(touch x)", "9:00:00"]))
        salida = self.bien()
        comando = next(linea.strip() for linea in salida.splitlines() if "extraer.py" in linea)
        esperado = ["uv", "run", str(self.repo / "scripts" / "extraer.py"), URL, "--fotograma", "00:15"]
        self.assertEqual(shlex.split(comando), esperado)
        self.assertNotIn("touch", salida)
        self.assertEqual([ll["programa"] for ll in self.llamadas()], ["claude"])


class Gasto(Destilar):
    def apuntes(self):
        lineas = (self.datos / "gastos" / f"{VIDEO}.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(linea) for linea in lineas]

    def test_preve_la_transcripcion_y_los_fotogramas_que_va_a_leer(self):
        (self.trabajo / "fotogramas").mkdir()
        for nombre in ("00-15.jpg", "00-30.jpg"):
            (self.trabajo / "fotogramas" / nombre).write_bytes(b"jpg")
        self.bien()
        transcripcion = (self.trabajo / "transcript.md").read_text(encoding="utf-8")
        enviado = self.peticion() + destilar.REGLAS + self.llamadas("claude")[0]["argv"][-1] + transcripcion
        (apunte,) = self.apuntes()
        self.assertEqual(apunte["tokens"], math.ceil(len(enviado) / 2.5) + 4_000 + 2 * 1_600)
        self.assertEqual((apunte["orden"], apunte["medido"]), ("destilar", False))

    def test_con_el_tope_pasado_sale_con_cuatro_sin_consultar_y_tope_lo_sube(self):
        (self.datos / "gastos").mkdir()
        previo = {"fecha": datetime.datetime.now().astimezone().isoformat(), "tokens": 500_000}
        (self.datos / "gastos" / f"{VIDEO}.jsonl").write_text(json.dumps(previo) + "\n", encoding="utf-8")
        self.falla(4, "--tope")
        self.assertEqual(self.llamadas(), [])
        self.assertEqual(len(self.apuntes()), 1)
        resultado = self.destilar(VIDEO, "--para", OBJETIVO, "--tope", "600000")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(len(self.apuntes()), 2)

    def test_un_tope_que_no_es_un_entero_positivo_no_vale(self):
        for valor in ("0", "-1", "mucho", "1.5"):
            with self.subTest(valor):
                resultado = self.destilar(VIDEO, "--para", OBJETIVO, f"--tope={valor}")
                self.assertEqual(resultado.returncode, 2, resultado.stderr)
                self.assertIn("--tope", resultado.stderr)
        self.assertEqual(self.llamadas(), [])


class Fallos(Destilar):
    def test_respuestas_que_no_valen_no_dejan_nada(self):
        buena = respuesta(borrador())
        casos = {
            "no es JSON": dict(claude_salida=SECRETO),
            "error declarado": dict(is_error=True),
            "código de salida": dict(claude_codigo=1),
            "sin respuesta estructurada": dict(claude_salida=json.dumps({"is_error": False, "result": SECRETO})),
            "clave de más": dict(respuesta={**buena, "orden": SECRETO}),
            "clave de menos": dict(respuesta={"borradores": []}),
            "demasiados borradores": dict(respuesta=respuesta(*[borrador(slug=f"nota-{n}") for n in range(6)])),
            "demasiados fotogramas": dict(respuesta=respuesta(fotogramas=["00:01"] * 7)),
            "instrucciones que no son texto": dict(respuesta=respuesta(instrucciones=[{"a": SECRETO}])),
        }
        for nombre, guion in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(**guion)
                self.falla(1, "claude")

    def test_un_enlace_simbolico_en_la_carpeta_para_todo(self):
        (self.trabajo / "fotogramas").mkdir()
        (self.trabajo / "fotogramas" / "fuera.jpg").symlink_to(self.casa)
        self.falla(1, "enlace simbólico")
        self.assertEqual(self.llamadas(), [])

    def test_un_enlace_simbolico_en_borradores_para_todo(self):
        self.borradores.symlink_to(self.casa)
        resultado = self.destilar()
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("enlace simbólico", resultado.stderr)
        self.assertEqual(list(self.casa.iterdir()), [])

    def test_sin_claude(self):
        (self.bin / "claude").unlink()
        self.falla(2, "claude")

    def test_sin_haber_extraido_el_video(self):
        (self.trabajo / "video.json").unlink()
        self.falla(1, "extraer.py")

    def test_un_id_o_un_objetivo_que_no_valen(self):
        for args in (["../x", "--para", "algo"], [VIDEO, "--para", "  "]):
            with self.subTest(args=args):
                self.assertEqual(self.destilar(*args).returncode, 1)
        self.assertEqual(self.llamadas(), [])


if __name__ == "__main__":
    unittest.main()
