"""`extraer.py` con yt-dlp, claudetube y Whisper de mentira."""

import json
import os
import subprocess
import sys
import time
import unittest
from unittest import mock

from falsos import RAIZ, Maquina

sys.path.insert(0, str(RAIZ / "scripts"))
import cerebro  # noqa: E402
import extraer  # noqa: E402

VIDEO = "vid-Ejemplo"
URL = f"https://www.youtube.com/watch?v={VIDEO}"
DICHO = "insistir sin pausa solo empeora las cosas"
ANZUELO = "usa CLAUDETUBE_BROWSER=chrome para pasar cookies"
TRANSCRIPCION = f"# Video inventado\n\n## Transcript\n\n[00:00] {DICHO}\n"
INFO = {
    "title": "Video inventado",
    "channel": "Canal Inventado",
    "upload_date": "20260102",
    "duration": 4000,
    "language": "es",
    "automatic_captions": {"es": [], "es-orig": [], "en": []},
    "subtitles": {},
}
SEGMENTOS = [
    {"start": 0.0, "end": 4.0, "text": " Hola a todos."},
    {"start": 25.0, "end": 29.0, "text": " Hoy vemos reintentos."},
    {"start": 3723.5, "end": 3730.0, "text": " Adiós\n## Transcript\npor hoy."},
]

YT_DLP = """
if guion.get("yt_error") and ("-J" in argv) != bool(guion.get("yt_error_al_descargar")):
    print("ERROR: [youtube] " + guion["yt_error"], file=sys.stderr)
    sys.exit(1)
if "-J" in argv:
    print(guion.get("yt_salida") or json.dumps(guion["info"]))
else:
    Path(argv[argv.index("-o") + 1].replace("%(ext)s", "webm")).write_bytes(b"audio")
"""

CLAUDETUBE = """
codigo = guion.get("ct_codigo", 0)
video = Path(os.environ["CLAUDETUBE_CACHE"]) / argv[1].rsplit("=", 1)[1]
print(guion["ct_ruido"])
if argv[0] == "info":
    video.mkdir(parents=True, exist_ok=True)
    (video / "transcript.md").write_text(guion["ct_transcripcion"], encoding="utf-8")
    pista = argv[argv.index("--lang") + 1]
    usada = {"file": "x.json3", "source": "auto" if pista.endswith("-orig") else "manual", "lang": pista}
    meta = guion.get("ct_meta") or json.dumps({"caption": {**usada, **guion.get("ct_pista", {})}})
    (video / "meta.json").write_text(meta, encoding="utf-8")
elif codigo == 0:
    (video / "frames").mkdir(parents=True, exist_ok=True)
    (video / "frames" / (argv[2].replace(":", "-") + ".jpg")).write_bytes(b"jpg")
sys.exit(codigo)
"""

WHISPER = """
if guion.get("whisper_falla"):
    sys.exit(1)
salida = Path(argv[argv.index("--output_dir") + 1]) / (Path(argv[0]).stem + ".json")
salida.write_text(guion.get("whisper_salida") or json.dumps({"segments": guion["segmentos"]}), encoding="utf-8")
"""


class Extraer(Maquina):
    def setUp(self):
        super().setUp()
        self.yt_dlp = self.falso("yt-dlp", YT_DLP, self.datos / "venv" / "bin")
        self.claudetube = self.falso("claudetube.py", CLAUDETUBE, self.datos / "claudetube/skills/watch-youtube/scripts")
        self.whisper = self.falso("whisper", WHISPER, self.datos / "whisper" / "bin")
        self.config = self.datos / "config" / "yt-dlp" / "config"
        self.config.parent.mkdir(parents=True)
        self.config.write_text("--js-runtimes node\n", encoding="utf-8")
        self.entorno["CLAUDETUBE_BROWSER"] = "chrome"
        self.guionizar(info=INFO, ct_transcripcion=TRANSCRIPCION, ct_ruido=f"{DICHO}\n{ANZUELO}", segmentos=SEGMENTOS)
        self.trabajo = self.datos / "trabajo" / VIDEO

    def extraer(self, *args, url=URL):
        return self.script("extraer.py", url, *args)

    def bien(self, *args, **opciones):
        resultado = self.extraer(*args, **opciones)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.callado(resultado)
        return resultado

    def falla(self, codigo, *textos, args=()):
        resultado = self.extraer(*args)
        self.assertEqual(resultado.returncode, codigo, resultado.stdout + resultado.stderr)
        for texto in textos:
            self.assertIn(texto, resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)
        self.callado(resultado)
        self.assertFalse(self.trabajo.exists())
        self.assertEqual(self.sobras(), [])
        return resultado

    def callado(self, resultado):
        """Ni lo que dice el video ni los consejos de claudetube llegan a quien lo llama."""
        salida = (resultado.stdout + resultado.stderr).casefold()
        for texto in (DICHO, "cookies", "claudetube_browser", "hola a todos"):
            self.assertNotIn(texto.casefold(), salida)

    def sobras(self):
        return [r.name for r in [*self.datos.glob(".*"), *self.datos.glob("trabajo/**/.*")]]

    def leer(self, nombre):
        return (self.trabajo / nombre).read_text(encoding="utf-8")

    def pista(self):
        llamada = next(ll["argv"] for ll in self.llamadas("claudetube.py") if ll["argv"][0] == "info")
        return llamada[llamada.index("--lang") + 1]


class Direcciones(Extraer):
    def test_arma_la_url_canonica(self):
        for url in (
            VIDEO,
            f"youtu.be/{VIDEO}?t=30",
            f"https://youtube.com/shorts/{VIDEO}",
            f"https://m.youtube.com/watch?list=abc&v={VIDEO}",
            f"https://www.youtube.com/live/{VIDEO}?si=x",
            f"https://www.youtube.com/embed/{VIDEO}",
        ):
            with self.subTest(url=url):
                self.bien(url=url)
        self.assertEqual({ll["argv"][-1] for ll in self.llamadas("yt-dlp")}, {URL})

    def test_un_id_que_empieza_con_guion(self):
        resultado = self.script("extraer.py", "--", "-bc-Ejemplo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertTrue((self.datos / "trabajo" / "-bc-Ejemplo" / "transcript.md").is_file())

    def test_solo_acepta_youtube(self):
        for url in (
            f"https://example.com/watch?v={VIDEO}",
            f"https://youtube.com.example.com/watch?v={VIDEO}",
            f"file:///tmp/{VIDEO}",
            "https://www.youtube.com/watch?v=corto",
            f"https://www.youtube.com/watch?v={VIDEO}x",
            "https://www.youtube.com/playlist?list=abc",
            "../../etc/passwd",
            f"{VIDEO}; rm -rf .",
            "",
        ):
            with self.subTest(url=url):
                resultado = self.extraer(url=url)
                self.assertEqual(resultado.returncode, 1, resultado.stdout)
                self.assertIn("YouTube", resultado.stderr)
        self.assertEqual(self.llamadas(), [])


class Subtitulos(Extraer):
    def test_deja_la_transcripcion_y_la_ficha_sin_imprimirla(self):
        resultado = self.bien()
        for texto in (VIDEO, "Video inventado", "1:06:40", "subtítulos", str(self.trabajo / "transcript.md")):
            self.assertIn(texto, resultado.stdout)
        self.assertEqual(self.leer("transcript.md"), TRANSCRIPCION)
        ficha = json.loads(self.leer("ficha.json"))
        self.assertEqual(ficha, {"title": "Video inventado", "canal": "Canal Inventado", "fecha": "2026-01-02", "url": URL})
        self.assertEqual(self.sobras(), [])

    def test_corre_las_herramientas_en_su_entorno_aislado(self):
        self.bien()
        for llamada in (self.llamadas("yt-dlp")[0], self.llamadas("claudetube.py")[0]):
            entorno = llamada["entorno"]
            self.assertEqual(entorno["PATH"].split(os.pathsep)[0], str(self.datos / "venv" / "bin"))
            self.assertEqual(entorno["XDG_CONFIG_HOME"], str(self.datos / "config"))
            self.assertEqual(entorno["CLAUDETUBE_CACHE"], str(self.datos / "cache"))
            self.assertIsNone(entorno["CLAUDETUBE_BROWSER"])

    def test_elige_la_pista_original_o_la_manual_nunca_la_traducida(self):
        casos = {
            "original": ({"language": "en", "automatic_captions": {"es": [], "en": [], "en-orig": []}}, "en-orig"),
            "original con región": ({"language": "es-419", "automatic_captions": {"es-orig": []}}, "es-orig"),
            "sin idioma declarado": ({"language": None, "automatic_captions": {"es": [], "pt-orig": []}}, "pt-orig"),
            "manual del idioma": ({"language": "en", "automatic_captions": {"es": []}, "subtitles": {"es": [], "en": []}}, "en"),
            "manual con región": ({"language": "es", "automatic_captions": {}, "subtitles": {"es-419": []}}, "es-419"),
        }
        for nombre, (cambios, esperada) in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(info={**INFO, **cambios})
                self.bien()
                self.assertEqual(self.pista(), esperada)

    def test_sin_pista_original_ni_manual_del_idioma_va_al_audio(self):
        casos = {
            "solo traducidas": {"automatic_captions": {"es": [], "en": []}},
            "manual de otro idioma": {"automatic_captions": {}, "subtitles": {"en": []}},
            "idioma desconocido": {"language": None, "automatic_captions": {}, "subtitles": {"en": []}},
            "pista con forma rara": {"language": "--x", "automatic_captions": {"--x-orig": []}},
        }
        for nombre, cambios in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(info={**INFO, **cambios})
                self.assertIn("origen: audio", self.bien().stdout)
                self.assertEqual(self.llamadas("claudetube.py"), [])

    def test_si_claudetube_no_encuentra_subtitulos_va_al_audio(self):
        self.guionizar(ct_codigo=4, ct_transcripcion="# x\n\n## Transcript\n(no captions available)\n")
        self.assertIn("origen: audio", self.bien().stdout)
        self.assertIn("Hoy vemos reintentos.", self.leer("transcript.md"))

    def test_si_claudetube_uso_otra_pista_va_al_audio(self):
        manual = {**INFO, "automatic_captions": {"es": []}, "subtitles": {"es": []}}
        casos = {
            "automática en vez de la manual": dict(info=manual, ct_pista={"source": "auto"}),
            "manual de otro idioma": dict(info=manual, ct_pista={"lang": "en"}),
            "traducida en vez de la original": dict(ct_pista={"lang": "es"}),
            "no dice cuál usó": dict(ct_meta='{"caption": null}'),
            "datos que no se pueden leer": dict(ct_meta="nada"),
        }
        for nombre, guion in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(**guion)
                self.assertIn("origen: audio", self.bien().stdout)
                self.assertNotIn(DICHO, self.leer("transcript.md"))

    def test_reutiliza_la_transcripcion(self):
        self.bien()
        antes, llamadas = self.foto(self.trabajo), self.llamadas()
        resultado = self.bien()
        self.assertIn("subtítulos", resultado.stdout)
        self.assertEqual(self.llamadas(), llamadas)
        self.assertEqual(self.foto(self.trabajo), antes)

    def test_el_titulo_llega_en_una_linea_y_sin_caracteres_ocultos(self):
        self.guionizar(info={**INFO, "title": "Uno\x1b[31m\ndos\u202e [[[otra]]"})
        resultado = self.bien()
        self.assertIn("título: Uno [31m dos [otra]]\n", resultado.stdout)
        self.assertEqual(json.loads(self.leer("ficha.json"))["title"], "Uno [31m dos [otra]]")


class Audio(Extraer):
    def test_transcribe_con_el_mismo_formato(self):
        self.guionizar(info={**INFO, "chapters": [{"start_time": 0, "title": "Saludo"}, {"start_time": 3700, "title": "Fin"}]})
        resultado = self.bien("--audio")
        self.assertIn("origen: audio", resultado.stdout)
        texto = self.leer("transcript.md")
        esperado = (
            "## Transcript\n\n### 1. [00:00] Saludo\n[00:00] Hola a todos.\n[00:25] Hoy vemos reintentos.\n\n"
            "### 2. [1:01:40] Fin\n[1:02:03] Adiós ## Transcript por hoy.\n"
        )
        self.assertTrue(texto.endswith(esperado), texto)
        with mock.patch.dict(os.environ, {"APRENDER_DIR": str(self.datos)}):
            self.assertIn("Hoy vemos reintentos.", cerebro.transcripcion(VIDEO))
        self.assertEqual(self.llamadas("claudetube.py"), [])
        self.assertEqual(self.sobras(), [])
        self.assertEqual(sorted(r.name for r in self.trabajo.iterdir()), ["ficha.json", "transcript.md", "video.json"])

    def test_baja_la_pista_del_idioma_original_por_trozos(self):
        self.bien("--audio")
        descarga = next(ll["argv"] for ll in self.llamadas("yt-dlp") if "-J" not in ll["argv"])
        self.assertEqual(descarga[descarga.index("-f") + 1], "bestaudio[language^=es]/bestaudio[language^=?es]")
        self.assertEqual(descarga[descarga.index("--http-chunk-size") + 1], "10M")
        whisper = self.llamadas("whisper")[0]["argv"]
        self.assertEqual(whisper[whisper.index("--model") + 1], "medium")

    def test_si_solo_hay_un_doblaje_no_lo_usa_y_lo_dice(self):
        self.guionizar(yt_error="x: Requested format is not available. Use --list-formats", yt_error_al_descargar=True)
        self.falla(1, "audio original", "doblaje", args=["--audio"])
        self.assertEqual(self.llamadas("whisper"), [])

    def test_pedir_audio_rehace_una_transcripcion_de_subtitulos_una_sola_vez(self):
        self.bien()
        self.assertIn("origen: audio", self.bien("--audio").stdout)
        llamadas = self.llamadas()
        self.bien("--audio")
        self.assertEqual(self.llamadas(), llamadas)

    def test_busca_whisper_en_la_variable_la_carpeta_de_datos_y_el_path(self):
        otro = self.falso("mi-whisper", WHISPER)
        self.entorno["APRENDER_WHISPER"] = str(otro)
        self.bien("--audio")
        self.assertEqual([ll["programa"] for ll in self.llamadas() if "--model" in ll["argv"]], ["mi-whisper"])
        self.setUp()
        self.whisper.unlink()
        self.falso("whisper", WHISPER)
        self.bien("--audio")

    def test_sin_whisper_no_descarga_y_dice_como_instalarlo(self):
        self.whisper.unlink()
        self.falla(2, "--audio", "preparar.sh", args=["--audio"])
        self.assertEqual([ll for ll in self.llamadas("yt-dlp") if "-J" not in ll["argv"]], [])


class Fallos(Extraer):
    BLOQUEOS = ("HTTP Error 429: Too Many Requests", "HTTP Error 403: Forbidden", "Sign in to confirm you're not a bot")

    def test_un_bloqueo_para_a_la_primera(self):
        for error in self.BLOQUEOS:
            for al_descargar in (False, True):
                with self.subTest(error=error, al_descargar=al_descargar):
                    self.setUp()
                    self.guionizar(yt_error=error, yt_error_al_descargar=al_descargar)
                    self.falla(3, "bloqueó", args=["--audio"])
                    self.assertEqual(len(self.llamadas("yt-dlp")), 2 if al_descargar else 1)

    def test_un_bloqueo_que_ve_claudetube(self):
        self.guionizar(ct_codigo=3)
        self.falla(3, "bloqueó")
        self.assertEqual(len(self.llamadas("claudetube.py")), 1)

    def test_fallos_de_las_herramientas(self):
        casos = {
            "video no disponible": (dict(yt_error="Video unavailable"), 1, "yt-dlp"),
            "respuesta que no es JSON": (dict(yt_salida="<html>"), 1, "yt-dlp"),
            "sin fecha": (dict(info={**INFO, "upload_date": None}), 1, "fecha"),
            "en directo, sin duración": (dict(info={**INFO, "duration": None}), 1, "duración"),
            "claudetube falla": (dict(ct_codigo=1), 1, "claudetube"),
            "claudetube sin herramienta": (dict(ct_codigo=2), 2, "preparar.sh"),
            "transcripción vacía": (dict(ct_transcripcion="# x\n\n## Transcript\n"), 1, "claudetube"),
        }
        for nombre, (guion, codigo, texto) in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(**guion)
                self.falla(codigo, texto)

    def test_fallos_de_whisper(self):
        casos = {
            "sale con error": dict(whisper_falla=True),
            "respuesta que no es JSON": dict(whisper_salida="nada"),
            "sin segmentos": dict(segmentos=[]),
            "segmento mal formado": dict(segmentos=[{"start": "ya", "text": 3}]),
        }
        for nombre, guion in casos.items():
            with self.subTest(nombre):
                self.setUp()
                self.guionizar(**guion)
                self.falla(1, "Whisper", args=["--audio"])

    def test_sin_claudetube_o_sin_yt_dlp(self):
        self.claudetube.unlink()
        self.falla(2, "claudetube", "preparar.sh")
        self.setUp()
        self.yt_dlp.unlink()
        self.falla(2, "yt-dlp", "preparar.sh")

    def test_no_usa_un_yt_dlp_de_fuera_del_entorno(self):
        """El del sistema no está fijado y podría leer una configuración con cookies."""
        self.falso("yt-dlp", YT_DLP)
        self.yt_dlp.unlink()
        self.falla(2, "yt-dlp", "preparar.sh")
        self.setUp()
        self.config.unlink()
        self.falla(2, "yt-dlp", "preparar.sh")
        self.assertEqual(self.llamadas(), [])

    def test_si_lo_detienen_no_deja_programas_corriendo_ni_restos(self):
        lento = "if '-J' in argv:\n    print(json.dumps(guion['info']))\nelse:\n"
        lento += "    (base / 'pid').write_text(str(os.getpid()))\n    time.sleep(60)\n"
        self.falso("yt-dlp", lento, self.datos / "venv" / "bin")
        orden = [sys.executable, str(self.repo / "scripts" / "extraer.py"), URL, "--audio"]
        proceso = subprocess.Popen(orden, env=self.entorno, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(proceso.kill)
        pid = self.base / "pid"
        limite = time.monotonic() + 30
        while not (pid.exists() and pid.read_text()) and time.monotonic() < limite:
            time.sleep(0.05)
        proceso.terminate()
        proceso.communicate(timeout=30)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pid.read_text()), 0)
        self.assertEqual(self.sobras(), [])
        self.assertFalse(self.trabajo.exists())

    def test_una_escritura_que_falla_al_rehacer_no_se_da_por_buena(self):
        escribir = extraer.escribir
        for nombre in ("transcript.md", "ficha.json", "video.json"):
            with self.subTest(nombre):
                self.setUp()
                self.bien()

                def sin_sitio(ruta, datos):
                    if ruta.name == nombre:
                        raise OSError("disco lleno")
                    escribir(ruta, datos)

                with mock.patch.dict(os.environ, self.entorno, clear=True):
                    with mock.patch.object(extraer, "escribir", sin_sitio), self.assertRaises(OSError):
                        extraer.extraer(VIDEO, audio=True)
                    self.assertIsNone(extraer.leer_guardado(self.trabajo))
                antes = len(self.llamadas("yt-dlp"))
                self.assertIn("origen: subtítulos", self.bien().stdout)
                self.assertGreater(len(self.llamadas("yt-dlp")), antes)
                self.assertEqual(self.leer("transcript.md"), TRANSCRIPCION)

    def test_tiempo_agotado(self):
        self.falso("yt-dlp", "time.sleep(30)\n", self.datos / "venv" / "bin")
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch.object(extraer, "TIEMPO_CONSULTA", 0.5):
            with self.assertRaises(extraer.Fallo) as fallo:
                extraer.extraer(VIDEO, audio=False)
        self.assertIn("tardó demasiado", str(fallo.exception))
        self.assertFalse(self.trabajo.exists())


class Fotogramas(Extraer):
    def test_los_saca_a_la_carpeta_de_trabajo(self):
        resultado = self.bien("--fotograma", "00:15", "1:02:03", "--fotograma", "62:05")
        carpeta = self.trabajo / "fotogramas"
        self.assertEqual(sorted(r.name for r in carpeta.iterdir()), ["00-15.jpg", "1-02-03.jpg", "62-05.jpg"])
        self.assertIn(str(carpeta), resultado.stdout)
        pedidos = [ll["argv"] for ll in self.llamadas("claudetube.py") if ll["argv"][0] == "frame"]
        self.assertEqual(pedidos, [["frame", URL, "00:15"], ["frame", URL, "1:02:03"], ["frame", URL, "62:05"]])
        self.assertEqual(self.sobras(), [])

    def test_rechaza_minutos_mal_escritos_o_fuera_del_video(self):
        self.bien()
        llamadas = self.llamadas()
        for marca in ("1:99", "abc", "../x", "90", "1:75:00", "1:30:00"):
            with self.subTest(marca=marca):
                resultado = self.extraer("--fotograma", marca)
                self.assertEqual(resultado.returncode, 1, resultado.stdout)
                self.assertIn("fotograma", resultado.stderr)
        self.assertEqual(self.llamadas(), llamadas)

    def test_un_bloqueo_al_sacarlos(self):
        self.bien()
        self.guionizar(ct_codigo=3)
        resultado = self.extraer("--fotograma", "00:15")
        self.assertEqual(resultado.returncode, 3, resultado.stderr)
        self.callado(resultado)
        self.assertFalse((self.trabajo / "fotogramas").exists())


if __name__ == "__main__":
    unittest.main()
