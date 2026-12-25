# Formato de una nota

Una nota es un archivo Markdown en `conocimientos/` que explica **una sola técnica**, con palabras propias. Tiene una cabecera YAML
(las propiedades de Obsidian) y un cuerpo corto. El archivo completo no pasa de **80 líneas**.

## Nombre del archivo

El nombre es el *slug*: minúsculas, números y guiones (`[a-z0-9]+(-[a-z0-9]+)*`), más `.md`. El de una nota no puede tener la forma
del [id de un documento](#leer-un-documento-o-una-página): `doc-…` o `web-…` acabado en 6 cifras hexadecimales.

## Cabecera

Los campos van en este orden. Los enlaces `[[…]]` van siempre entre comillas.

| Campo | Valor |
|---|---|
| `title` | texto en una línea |
| `area` | una sola de las de [CATALOGO.md](CATALOGO.md) |
| `tipo` | `herramienta`, `tecnica`, `practica`, `concepto` o `advertencia`; qué es cada uno, en [CATALOGO.md](CATALOGO.md) |
| `tags` | lista con uno o más temas: minúsculas, sin espacios y con alguna letra; primero el asunto concreto (`google-flow`), luego la marca (`google`) |
| `para_que` | una frase |
| `cuando_usar` | una frase |
| `cuando_no` | una frase |
| `requiere` | lista de `"[[slug]]"`; puede ir vacía |
| `complementa` | lista de `"[[slug]]"`; puede ir vacía |
| `alternativa_a` | lista de `"[[slug]]"`; puede ir vacía |
| `fuentes` | lista de citas, de videos, de [documentos o páginas](#citar-un-documento-o-una-página) o de ambos: enlazan la ficha y muestran el minuto o el lugar |
| `respaldo` | `oficial`, `corroborado` o `solo-fuente` |
| `contrastado` | una URL `https://` o `solo-fuente` |
| `aprobado` | fecha; la pone `cerebro.py` |
| `revisar` | fecha; la pone `cerebro.py` (seis meses después, salvo que el borrador ya traiga una, como la [corta](#qué-se-guarda-de-un-video)) |

No hay más campos. El id de un video son 11 caracteres (`[A-Za-z0-9_-]`) y puede empezar por `-`; el de un documento o una página
es el que da [`leer.py`](#leer-un-documento-o-una-página), siempre más largo. La cita de un video es `"[[<id-video>|MM:SS]]"` o
`"[[<id-video>|H:MM:SS]]"`.

### Citar un documento o una página

La cita lleva el id y, tras la primera barra, el lugar:

| Cita | Lugar |
|---|---|
| `"[[<id>\|p. 12]]"` | la página de un PDF |
| `"[[<id>\|§ Título]]"` | un apartado; si el título se repite, `§ Título (2)` |
| `"[[<id>\|párr. 14]]"` | el número de un párrafo |

Un video solo admite minutos y un documento, nunca. El título puede llevar `|`, `#`, paréntesis o acentos: el id acaba en la
primera barra.

**El lugar tiene que existir:** se escribe tal cual encabeza un párrafo de `trabajo/<id>/texto.md`, de una lectura terminada.
`validar`, `mostrar`, `aprobar` y `clasificar` rechazan uno que no está, y el motivo dice el lugar y el id, salvo que sean
privados. Sin ese texto, por ejemplo en otra copia del repo, un borrador no se aprueba; en lo ya publicado, `validar` avisa de
que no comprobó la copia ni los lugares, sin fallar. En `fuentes` va siempre el título entero; en el cuerpo, `verificar.py` admite
además [su comienzo](#cómo-se-comprueba-un-borrador).

## Qué respalda una nota

`respaldo` dice cuánto fiarse y `contrastado`, con qué se comparó:

| `respaldo` | Cuándo | `contrastado` |
|---|---|---|
| `oficial` | la confirma una página oficial del producto | su URL |
| `corroborado` | la confirma otra fuente, independiente de la original | su URL |
| `solo-fuente` | nadie la comparó: solo lo dice la fuente | `solo-fuente` |

Van juntos: `respaldo: solo-fuente` si y solo si `contrastado: solo-fuente`. Subir la confianza de una nota publicada pide volver a
pasarla por borrador, comprobación y `aprobar`; `clasificar` no toca ninguno de los dos.

Una nota `solo-fuente` atribuye lo que cuenta: su primer párrafo, la idea, dice «según» y el nombre de una de las fuentes que
cita, con cuatro palabras en medio como mucho. El nombre de un video es el `canal` de su ficha; el de un documento o una página,
el `autor` de la suya o, si no lo tiene, su `title`. Por ejemplo: «según Canal Inventado», «según el canal Canal Inventado», «según explica Canal
Inventado». Entre «según» y el canal no puede haber punto, coma ni otro signo que corte la frase. Si falta, `validar` y `aprobar`
la rechazan, también al revisar lo publicado.

El nombre va entero y con sus signos, tal como está en la ficha: con `canal: C++` vale «según C++» y no «según C». No importan
mayúsculas, acentos ni espacios repetidos. Si el nombre lleva un lema, basta la forma corta: lo que va antes del primer separador
con espacios a los lados (` | `, ` - `, ` – `, ` — ` o ` · `), si tiene al menos tres letras o cifras. De «Ana Inventada | Recetas y
Trucos» vale «según Ana Inventada» y no «según Ana»; un guion sin espacios («Auto-Ayuda») no separa nada.

## Qué se guarda de un video

`destilar.py` hace dos consultas, porque quien propone una idea casi siempre le pone la nota más alta:

1. La que **propone** lee el video y da **todas** las ideas que se puedan aprender y usar, hasta 15. No puntúa.
2. La que **puntúa**, sin herramientas, recibe esas ideas, menos las repetidas y las rechazadas por su formato, y las compara
   entre sí. No ve el video ni escribe notas. Si no queda ninguna idea, no se hace.

La primera no empieza si en el tope de gasto del video no caben las dos.

El código suma y decide.

| Criterio | 0 | 1 | 2 |
|---|---|---|---|
| `util` | no tiene que ver con tus intereses ni con el objetivo | tiene que ver, pero da igual tenerla o no | cambia una decisión o un resultado en algo que nombran |
| `concreta` | define, opina o enumera, o quien la cuenta no la ha probado | dice qué hacer | pasos, cifras o un error con su arreglo |
| `comprobable` | opinión sin datos | experiencia contada con detalle | se puede mirar en documentación, o el video lo mide |
| `dura` | caduca en semanas | vale meses | vale años |

Cada punto lleva su motivo en una frase. **Se guarda con 6 o más de 8 y sin ningún 0 en `util` ni en `concreta`.** Una ampliación
compite igual que una nota nueva; una repetida nunca se guarda.

Si no se puede puntuar, no se filtra nada: todas las que no están repetidas van a borrador, y `destilar.py` avisa de que falta
puntuarlas. Pasa con el tope de gasto, con un error o si la respuesta no trae una entrada por cada idea pedida, ni una más, con
enteros de 0 a 2 y su motivo en una línea.

Una idea con `dura` en 0 lleva en su borrador `revisar` a un mes, sea una nota nueva o una ampliación.

Un tema sin ninguna letra, como `202`, se quita de la idea si le queda otro que valga; si no le queda ninguno, la idea se rechaza.
Cualquier otro tema mal escrito la rechaza.

Lo que no llega o está repetido no se pierde: queda entero en `ideas/` y `destilar.py --rescatar N -- <id>` convierte en borrador
la idea `N` de la última lista de ese video, sin consultar ningún modelo ni gastar. Pasa las mismas comprobaciones que cualquier
otra contra las notas de hoy, y no necesita puntos. Una repetida se rescata como nueva, con su propio slug, y si ese slug ya está
publicado se niega y dice en qué nota; una rechazada por su formato sigue sin valer.

Para juzgar `util` se usa, además del objetivo, `intereses.md`, opcional, en tus [datos locales](#datos-locales). Son privados:

- van, como datos, solo en la consulta que puntúa. La que escribe las notas no los recibe, así que no puede copiarlos: por eso ya
  no se rechaza una nota por parecerse a ellos;
- los motivos de los puntos pueden hablar de ellos: quedan en `ideas/`, el de `util` sale en pantalla junto a cada idea que no
  llega y ninguno pasa a un borrador;
- un motivo, o el objetivo, que repita 8 palabras seguidas de ellos no se guarda en `ideas/`, sea la fuente pública o privada: una
  pública puede dejar de serlo, la lista de una privada cuenta como algo privado y, con la frase dentro, no se podría volver a
  consultar con tus intereses. En pantalla sale igual;
- si tienen una palabra de tu lista privada (o una clave, o una ruta de `/home/`), no se hace ninguna consulta.

De un documento o una página se decide igual.

## Estudiar un documento o una página

`destilar.py --para '<objetivo>' -- <id>` propone borradores de un documento o una página ya
[leídos](#leer-un-documento-o-una-página), y hace lo mismo que con un video: una consulta propone, otra puntúa y el código decide.

- **Cómo llega el texto.** Va dentro de la petición, sin herramientas y en una carpeta vacía que se borra, entre las líneas
  `=== Empieza el texto del documento ===` y `=== Termina el texto del documento ===`. Toda línea de `texto.md` empieza por
  `[lugar] ` o por `#`, así que el documento no puede imitarlas. Sin fotogramas.
- **Cuánto cabe.** Hasta 120.000 caracteres va entero. Con más, se estudian [las partes que sirven](#documentos-largos). Sin una
  lectura terminada, sale con 1 y pide ejecutar `leer.py`, sin repetir el nombre del archivo.
- **Las reglas** de las dos consultas salen por código de las de video: «video» pasa a «documento», «minuto» a «lugar», y se
  cambian las frases de la transcripción, los fotogramas y el formato del minuto. Lo de un video no cambia.
- **La respuesta** trae `lugares` en vez de `minutos`, no pide fotogramas y añade `datos_privados`, una lista cerrada de
  `personas`, `clientes` y `empresa`: datos que su dueño no querría publicar: de personas particulares (teléfono, correo,
  dirección, salud, sueldo), de clientes o contratos, o cifras y planes internos de una empresa. El autor, un personaje público
  o la empresa que el documento anuncia no cuentan.
- **Lugares.** Uno que no encabeza ningún párrafo rechaza la idea. Solo se arregla lo evidente: corchetes alrededor y espacios
  de más.
- **Órdenes para una IA.** Se dice cuántas vio, sin repetirlas: el texto de un documento no se imprime.
- **La ficha** del borrador sale de `trabajo/<id>/ficha.json`, con los campos de
  [su clase](#ficha-de-un-documento-o-de-una-página). El gasto y las [ideas](#datos-locales) se apuntan con su id.

### Documentos largos

Uno de más de 120.000 caracteres no se lee entero: una consulta barata elige las partes que sirven al objetivo, el código toma
las que caben y solo entonces se hace la consulta que propone, con esas partes. Lo que cabe entero, y los videos, no cambian.

- **Las partes.** Las mismas en que `verificar.py` corta una [página larga](#cómo-se-comprueba-un-borrador): por títulos y líneas
  enteras, de hasta 3.000 caracteres, salvo una sola línea más larga. Van numeradas desde 1 y juntas dan el texto entero. El
  mismo `texto.md` da siempre los mismos números.
- **Su índice**, `trabajo/<id>/partes.md`: una línea por parte, `[n] <todos sus títulos, separados por « > »> — <primer lugar> →
  <último lugar> — <cómo empieza, hasta 120 caracteres>`. Se escribe antes de consultar, también si luego algo falla. Es para ti:
  es texto del documento, así que no se imprime ni lo abre la skill.
- **Antes de elegir** se comprueba todo lo que no gasta (el objetivo, el catálogo, lo privado nombrado en notas públicas) y que
  en el tope de gasto quepa **el total**: elegir, estudiar 120.000 caracteres y puntuar. Si no cabe, sale con 4 sin gastar. Sale
  con 2, sin gastar, si ninguna parte cabe en 120.000 caracteres o si el índice pasa de 200.000; en este caso, con `--partes` sí
  se puede.
- **Elegir.** Una consulta aparte, sin herramientas y en una carpeta vacía, recibe solo el objetivo, el índice y los primeros
  6.000 caracteres cortados en línea entera, los dos entre las líneas que delimitan el documento. No recibe notas, el catálogo ni
  tus intereses. Responde `{"partes": [enteros]}`, del que más sirve al que menos. Los números que no existen o se repiten se
  ignoran. Con otra forma, o si no elige ninguno o ninguno cabe, sale con 1, no escribe nada y dice las salidas: otro objetivo o
  `--partes`.
- **Cuánto se toma.** En el orden en que se eligieron, mientras quepan en 120.000 caracteres contando títulos y marcas. La que no
  cabe se salta y se sigue con la siguiente. Se mandan en el orden del documento.
- **Lo que se dice**, sin una palabra del documento y antes de la consulta grande: cuántas partes tiene, cuáles se leen, sus
  páginas si es un PDF, cuáles se eligieron y no cupieron, dónde está `partes.md` y el gasto previsto.
- **Lo que recibe quien propone**: las partes elegidas, con `[…]` donde falta algo y, delante de una suelta, los títulos que le
  faltan, en una línea que empieza por `#`: toda línea del texto sigue empezando por `[` o `#`. La petición dice que son partes de
  un documento más largo y que no dé por ausente lo que no está en ellas.
- **Lugares.** Uno que está en el documento pero no en lo que se mandó rechaza la idea: no lo ha leído. La lista de ideas guarda
  `partes` y `--rescatar` mira los lugares contra esas mismas partes.

**`--partes`** estudia las que digas, sin elegir: números y rangos, como `4`, `4,7` o `4,7-9`, los de `partes.md`. Sale con 2 y sin
gastar si está mal escrito, si un número no existe, con un rango al revés, si suman más de 120.000 caracteres (dice cuántos), con
un video o un documento que cabe entero (no hace falta) y junto a `--rescatar`. Una sola línea de más de 120.000 caracteres no
cabe nunca.

**Dos límites.** `verificar.py` manda enteros los párrafos del lugar citado. Un `§ Título` con un capítulo muy largo debajo gasta
más al comprobar la nota, o no cabe. Y `datos_privados` solo habla de las partes que se leyeron: lo que haya en las demás no se
detecta hasta leerlas.

## Índice y temas

`INDICE.md` agrupa las notas por área y cada línea lleva el tipo y los temas:
`- [[slug]] (tecnica · reintentos, webs): para qué · Cuándo usar: …`. La de una nota `solo-fuente` añade su marca:
`- [[slug]] (concepto · tema, tema · solo-fuente): …`. Las `oficial` y `corroborado` no llevan ninguna.

Reutiliza los temas que ya hay. `validar <slug>` avisa, sin fallar, de un tema que ninguna nota publicada usa y nombra los
parecidos: así no conviven dos formas de decir lo mismo.

## Reclasificar

`clasificar <archivo.tsv>` cambia `area`, `tipo` y `tags` de notas ya publicadas. Cada línea del archivo es
`slug`, tabulador, área, tabulador, tipo, tabulador, temas separados por comas. Rehace el índice, en un commit; el resto de cada
nota queda byte a byte, fechas incluidas. O cambian todas o ninguna: una sola línea mala lo detiene.

## Ampliar o reemplazar una nota

Para ampliar una nota, su borrador parte de la publicada y trae al final una sección `## Por unir` con lo nuevo. `validar`,
`mostrar` y `aprobar` rechazan un borrador con esa sección: antes hay que unirla con el resto de la nota y quitarla.

Un borrador que reemplaza una nota publicada no puede perder sin que la persona lo vea:

- una fuente,
- un enlace de `requiere`, `complementa` o `alternativa_a`, ni
- bajar de `respaldo` (de `oficial` a `corroborado` o `solo-fuente`, o de `corroborado` a `solo-fuente`).

Si pierde algo de eso, `aprobar --verificada` se niega y lo nombra; con `--huella` se puede, y `mostrar` lo enseña arriba.
`validar <slug>` y `mostrar` avisan además, sin fallar, de las líneas del cuerpo anterior que ya no están, y las enseñan.

## Cuerpo

1. La idea en una frase.
2. Cómo se hace.
3. Valores exactos y versiones.
4. Errores comunes.

## Ejemplo de nota

El borrador va en `borradores/reintentar-con-espera.md`:

```markdown
---
title: Reintentar con espera creciente
area: automatizacion
tipo: tecnica
tags:
  - reintentos
para_que: Evitar que un fallo pasajero detenga un flujo.
cuando_usar: Cuando un servicio externo falla de vez en cuando.
cuando_no: Cuando el error es de los datos y repetir no lo arregla.
requiere: []
complementa: []
alternativa_a: []
fuentes:
  - "[[vid-Ejemplo|02:15]]"
respaldo: solo-fuente
contrastado: solo-fuente
---

Según Canal Inventado, conviene esperar cada vez más entre un intento y el siguiente, y rendirse a tiempo.

## Cómo

1. Reintenta solo errores pasajeros: tiempo agotado o códigos 429 y 503.
2. Duplica la espera en cada intento.
3. Al rendirte, guarda el caso para revisarlo.

## Valores

- Primera espera: 2 segundos. Máximo: 5 intentos.

## Errores comunes

- Reintentar una operación que cobra o envía algo sin una clave que evite repetirla.
```

## Ficha del video

Si el video es nuevo, junto al borrador va su ficha en `borradores/fuentes/<id>.md`. Solo lleva la cabecera:

```markdown
---
title: Cómo reintentar sin molestar
canal: Canal Inventado
fecha: 2026-01-02
url: https://example.com/video
---
```

`destilar.py` la escribe junto a los borradores. Al aprobar, la ficha pasa a `fuentes/<id>.md`. La lista de notas que salieron
del video la escribe `cerebro.py`.

## Ficha de un documento o de una página

Va en el mismo sitio y sigue las mismas reglas que la de un video, con otros campos:

| Campo | Valor |
|---|---|
| `title` | texto en una línea |
| `autor` | opcional: quién lo firma, o el sitio; en un repo de GitHub, [su dueño o nada](#leer-un-documento-o-una-página) |
| `fecha` | opcional: la del documento |
| `consultado` | fecha en que se leyó |
| `url` | solo `web-…`: su dirección `https://` |
| `archivo` | solo `doc-…`: el nombre del archivo, sin `/` ni `\` |

La forma del id decide la ficha: un `doc-…` lleva `archivo` y un `web-…`, `url`, nunca los dos. Los valores salen de
`trabajo/<id>/ficha.json`: `destilar.py` escribe con ellos la ficha del borrador; para una nota a mano, se escribe a mano.

```yaml
---
title: Manual inventado de esperas
autor: Taller Inventado
consultado: 2026-01-03
url: https://example.com/manual
---
```

## Cómo se comprueba un borrador

`verificar.py` comprueba una nota que cita videos, documentos o páginas, o varios a la vez. Antes de bajar o gastar nada, sale con
2 si un lugar citado no está en su documento (en `fuentes` o en el cuerpo) o si falta el texto de una fuente.

**Lo que recibe de un documento o una página.** Los párrafos de los lugares citados, en `fuentes` y en el cuerpo (`(p. 12)`,
`(§ Título)`, `(párr. 14)`, o varios en un mismo paréntesis), y hasta 1.500 caracteres vecinos a cada lado, en párrafos enteros,
con sus títulos a la vista y `[…]` donde falta algo. Una cita del revisor se busca en cada tramo seguido, sin lugares ni títulos:
vale si cruza de página, y no si une dos tramos separados o si solo está en un título.

**Varias páginas.** En el cuerpo valen también `(p. 4-5)`, `(p. 4–5)`, `(pp. 4-5)`, `(p. 4 y 5)` y `(p. 4, 5)`: cuentan como cada
una de sus páginas y todas tienen que existir. Un intervalo al revés no vale. Lo que no se entiende, como
`(p. 2 y siguientes)`, se rechaza diciendo cómo se escribe. En `fuentes`, un lugar por cita.

**Un apartado sin escribir su título entero.** En el cuerpo, `(§ X)` vale también si `X` es el comienzo de **un solo** título de los
documentos que cita la nota y acaba donde acaba una palabra o su numeración: detrás de `X` viene, si acaso, un signo (`.`, `:`, `)`
o `-`) y luego un espacio. Así `(§ 9.2.2)` es «9.2.2. Idempotent Methods», `(§ Artículo 14)` es «Artículo 14. Plazos» y `(§ 9.2)`
es «9.2. Common…», nunca «9.2.1. Safe…». Cuenta como ese lugar para todo (qué párrafos se mandan y que un lugar entre paréntesis no
es un dato) y vale en listas: `(§ 9.2.2, § 10.2.3 y § 15.6.4)`.

El título entero manda siempre. Si `X` vale para dos títulos, del mismo documento o de dos, sale con 2 antes de gastar, dice que hay
más de uno y pide escribirlo entero; si no vale para ninguno, es un lugar que no está. En `fuentes`, siempre el título entero.

**Con algún documento**, las reglas y el veredicto dicen «original» donde con videos dicen «video» (`documentacion` ya es la
documentación oficial), también por código, y una frase dice qué es el original y qué es un lugar. Solo con videos, las de
siempre. Un lugar entre paréntesis no convierte un consejo en un dato, como un minuto. El commit de `aprobar --verificada` cuenta
las líneas con veredicto «original» como comprobadas con su documento.

`verificar.py` hace una o dos consultas, porque mandar entera una página larga cuesta mucho y casi nada de ella toca a la nota:

1. La que **elige**, solo si alguna página de documentación llega a 15.000 caracteres. Sin herramientas y en una carpeta vacía,
   recibe la nota numerada y el índice de apartados de las páginas largas, y devuelve `{"lineas": [{"n": entero, "apartados":
   [enteros]}]}`. No recibe el texto de las páginas, la ficha ni el video. De su respuesta solo salen números: con otra forma,
   sale con 2.
2. La que **revisa**, siempre. Recibe la documentación (de una página larga, solo los apartados elegidos), las fichas, las otras
   notas del tema, los párrafos de cada video o documento citado y la nota.

**Qué se manda entero:** una página de menos de 15.000 caracteres, y todas con `--entera`. Si ninguna llega a esa cifra, o con
`--entera`, hay una sola consulta.

**Apartados.** Una página larga se parte por sus títulos de Markdown (`#` a `######`). Un `#` dentro de un bloque de código no es
un título; de una página HTML se conservan `h1` a `h6` y `<pre>` cuenta como bloque de código. Un apartado de más de 3.000
caracteres se parte por líneas enteras, y una línea más larga no se corta. Cada trozo sabe sus títulos, del más general al suyo,
y entre todos dan la página entera.

**Índice.** Una línea `# <URL>` por página y, por trozo, `[n] <títulos sin el primero, separados por « > »> — <hasta 6 nombres
de código distintos>`, con una sola numeración. Un nombre de código es lo que va entre comillas invertidas, de 2 a 40
caracteres; sin ninguno, van los primeros 70 caracteres del texto. Si el trozo tiene los mismos títulos que el anterior, pone
`(sigue)` en su lugar.

**Elegidos.** De cada línea de la nota valen los 3 primeros que existan en el índice (la consulta pide hasta 4). Si no queda
ninguno en ninguna página larga, sale con 2 y propone `--entera`: no se revisa sin documentación creyendo que la había. De una
página larga llegan los elegidos en su orden, los seguidos juntos, con sus títulos delante y `[…]` donde falta algo; de una sin
ninguno, una frase que lo dice. Una cita de documentación se busca en lo enviado: no vale si solo está en los títulos añadidos o
si salta un `[…]`.

**Lo que se dice.** Por cada página recortada, `leídos 14 de 206 apartados de <URL>` en pantalla y en
[`apartados`](#datos-locales) del registro.

**Gasto y tamaño.** La primera no empieza si en el tope de gasto del video no cabe también la segunda, contada con lo máximo que
puede ocupar; la segunda vuelve a mirar el tope con su petición real. Ninguna petición pasa de 500.000 caracteres, medida ya
recortada. Si no cabe por lo que ocupa lo citado de los documentos (sin ello cabría y no es menos que la documentación), el aviso
dice cuántos caracteres trae lo citado y pide citar un apartado más concreto; en otro caso, pide documentación más corta.

**Qué notas recibe.** De un borrador público, solo notas y borradores públicos; de uno [privado](#notas-privadas), los de las dos
raíces. Un borrador público que cita una fuente privada no se comprueba: no se manda nada. El registro dice en `borrador` la ruta
real del que miró, y `aprobar --verificada` exige que sea ese.

**Qué documentación recibe.** De un borrador público, solo la de direcciones que serían públicas según la
[tabla de destinos](#el-destino-de-una-fuente): la de `contrastado` y las de `--doc`. Si una sería privada (nube compartida,
usuario, firma, clave o código en la dirección, una red no pública en algún salto, o un texto con algo de tu lista privada o una
clave), o si su texto no se puede leer (otra codificación), sale con 2 y no manda nada. Decide la misma función que en `leer.py`,
que busca en el texto con y sin sus títulos. De un borrador privado vale cualquier dirección `https`. Si una página falla, el aviso
nombra solo el servidor: la dirección entera puede llevar una firma.

## Leer un documento o una página

`leer.py <archivo o https://…>` convierte un documento (PDF, Word `.docx`, Markdown, texto o HTML) o una página web en texto con
lugares citables, dentro de tus [datos locales](#datos-locales). Una nota puede [citarlos](#citar-un-documento-o-una-página).
Se pueden [estudiar](#estudiar-un-documento-o-una-página). Nunca imprime lo que dice el documento: da el id, el tipo, cuánto
leyó, el destino, por qué y cómo cambiarlo.

**Id.** De un archivo, `doc-<nombre>-<6 primeros de la huella SHA-256 del contenido>`; de una página,
`web-<nombre>-<6 primeros de la huella de la dirección sin lo que va tras #>`. `<nombre>` son como mucho 40 caracteres en
minúsculas, números y guiones, del nombre del archivo o del título de la página. Siempre pasa de 11 caracteres: no se confunde
con un id de video. Leer otra vez lo mismo no repite el trabajo: para rehacerlo, borra `trabajo/<id>/` (el destino se conserva).

**`texto.md`** lleva un párrafo por línea, con su lugar delante:

| Lugar | Cuándo |
|---|---|
| `[p. 12]` | PDF: la página del archivo, no la impresa |
| `[§ Título]` | bajo un título; si el mismo título se repite, `[§ Título (2)]` |
| `[párr. 14]` | sin título encima: el número de párrafo |

Los títulos van además en su propia línea, como `#` a `######`. En un PDF salen de sus marcadores y van al principio de su página;
un párrafo acaba en una línea corta que cierra una frase, y una palabra partida a fin de línea se une. En Word, del estilo de título o del nivel de esquema, con listas y tablas en orden de
lectura. De HTML solo entra el texto visible, y un salto de línea del código dentro de un bloque cuenta como un espacio, como en el
navegador: separan los bloques y `<br>`, y solo dentro de `<pre>` cada línea sigue siendo la suya. Los lugares no cuentan como
palabras al buscar copias: no parten una frase.

En Word y en HTML, una fila de tabla es una línea, con sus celdas separadas por ` | `: `[§ Horarios] Filtro | 20 soles`. Los
párrafos de una celda se juntan y una celda vacía conserva su sitio. Salen en párrafos sueltos, en orden, la tabla que nunca tiene
dos celdas con texto en la misma fila (es maquetación) y la fila que lleva dentro un título u otra tabla, que sigue esta misma
regla. Las barras tampoco parten una frase al buscar algo privado.

**Lo que no se lee.** Sale con 2, dice por qué y no guarda nada si el archivo está cifrado, roto, vacío o es de otro tipo, o si
un PDF parece escaneado: menos de la mitad de sus páginas tienen 40 letras o más (no hay OCR). Una página web con menos de 50
palabras tampoco se guarda, y el aviso dice cuántas halló: casi siempre la pinta JavaScript y llega casi vacía. En un archivo de
este equipo no hay mínimo. No se siguen enlaces ni se inicia sesión. Sale con 1 si lo que falla no es el documento: no existe, no se
pudo bajar, falta la biblioteca que abre los PDF o no se pudo acotar la memoria para abrirlo.

**Límites.** Un archivo, 50 MB; un PDF, además, 1.000 páginas, y se abre en otro proceso con 120 segundos y 2 GiB de memoria como
mucho, o menos si el sistema ya impone un tope menor; si no se puede fijar ese límite, el PDF no se abre. Un `.docx`, 50 MB ya
descomprimido y sin declaraciones `DTD`, así que sin entidades externas. Una página se baja con 60 segundos y 5 MB como mucho
(50 MB si es un PDF).

**Lo que guarda** en `trabajo/<id>/`:

- `texto.md`;
- `ficha.json`: `title`, `autor` (o el sitio; si no se sabe, no va), `fecha` si consta, `consultado`, y `url` (la final) o
  `archivo` (solo el nombre, nunca la ruta);
- `documento.json`, el último: `tipo`, `paginas` o `apartados`, `caracteres`, `huella` del original, el destino decidido con su
  motivo y `terminado`. Sin él, la lectura no terminó.

**El autor de un repo de GitHub.** Ahí el sitio no es quien escribe. Vale para una página HTML de `github.com` (la dirección
final) sin `<meta name="author">` cuyo título trae `dueño/repo`, los dos primeros tramos de su ruta (sin distinguir
mayúsculas). En la portada del repo y en `blob`, `tree`, `wiki` y `releases`, `autor` es el dueño, escrito como en el título.
En las demás (`issues`, `pull`, `discussions`…) escribió otra persona: la ficha va sin `autor`, y «según» nombra el `title`.
Las otras páginas, de GitHub o de fuera, siguen como arriba.

## Cómo se aprueba

Hay dos formas, y se pide exactamente una:

- **Comprobada** (`--verificada`), sin preguntar. `verificar.py` pasa el borrador a un segundo modelo, sin herramientas, que
  juzga cada línea; el script busca sus citas en la documentación que se le envió, la ficha y el video o documento. `aprobar` exige que esa
  comprobación sea de los mismos bytes del borrador, de hoy, sin avisos, sin órdenes para una IA y con la URL de `contrastado` entre sus
  documentos. No es infalible: que una cita exista no prueba que diga lo mismo.
  Sin documentación, una nota `solo-fuente` se comprueba solo contra su fuente (el video o el documento, y la ficha) y se publica
  igual con `--verificada`. **Ser fiel a la fuente no es ser verdad**: esa comprobación dice que la nota cuenta lo que dice la
  fuente, no que sea cierto. Por eso la nota lo atribuye, el índice la marca y el commit lo dice. Si la comprobación usó documentos, no
  vale: la URL que respalde la nota va en `contrastado` con su `respaldo`; si ninguna la respalda, se repite sin `--doc`.
  Con una URL en `contrastado`, alguna línea tiene que quedar en `documentacion` con una cita que esté en lo enviado **de esa
  página**: cuenta dónde está la cita, no la página que nombre el revisor, y lo que solo está en otra de `--doc` no sirve. Si
  ninguna, es un aviso de la nota entera, `contraste_sin_apoyo`: suma uno a los avisos, así que `--verificada` se niega, y no
  entra en el `recuento`, que es de líneas. Se arregla poniendo en `contrastado` la página que sí la respalda o dejando la nota
  en `solo-fuente`; si esa página salió [recortada](#cómo-se-comprueba-un-borrador), y solo entonces, cabe probar antes `--entera`.
- **Leída** (`--huella`), tras ver lo que enseña `mostrar`. Es la que toca si la nota contradice otra, quedan avisos tras tres
  vueltas de corregirla, el video trae órdenes para una IA, pierde algo de la nota que reemplaza o la persona pidió leerlas
  antes.

`quitar <slug> [<slug>…]` retira notas publicadas en un solo commit, con el índice y las fichas al día; una ficha sin notas también
se va. Todas o ninguna, y de la misma raíz: un nombre que no existe o de la otra raíz lo rechaza todo, y uno repetido cuenta una
vez. Los enlaces entre las que se van no impiden nada; si otra nota enlaza una de ellas o una ficha que se iría, se niega y dice
cuál. El commit de una sola lleva su título; el de varias es «nota: quitar N notas».

## Notas privadas

Para lo que nunca debe llegar al repo público hay una segunda raíz, `privado/`, dentro de tu [carpeta de datos](#datos-locales).
Tiene la misma forma que el repo (`conocimientos/`, `fuentes/`, `borradores/`, que su git ignora, e `INDICE.md`), su propio git sin
remoto y las mismas órdenes. La crea `bash scripts/preparar.sh`, que además enlaza `privado` en el repo para verla desde Obsidian.

**Privada no quiere decir que no salga del equipo:** `destilar.py` manda al modelo el texto de la fuente y las notas privadas que
necesita, y `verificar.py`, el borrador privado, sus fichas y las notas privadas de su mismo tema, igual que mandan lo público.

La raíz vale solo si es la raíz de su propio git, no tiene remotos, y su ruta real no está dentro del repo público ni lo contiene.
Si falta o no vale, **toda** orden sobre notas se niega, también las que no tocan nada privado: que falte no significa que no haya
nada privado.

### Dónde actúa cada orden

| Orden | Raíz |
|---|---|
| `destilar.py`, también con `--rescatar` | la del [destino](#el-destino-de-una-fuente) de la fuente |
| `validar <slug>`, `mostrar`, `aprobar` y `verificar.py` | donde está el borrador |
| `quitar` y `clasificar` | donde está la nota publicada; una lista con notas de las dos se rechaza entera |
| `indice` y `validar` sin nombre | las dos |

El commit de una nota privada va al git privado, con las mismas garantías: o queda entero o no queda nada. Un nombre de nota o
borrador no puede estar en las dos raíces. Las fichas sí se repiten: cada raíz tiene la de toda fuente que citan sus notas.

### Qué es privado y qué no se mezcla

`destinos/<id>`, en la carpeta de datos, dice `publico` o `privado`. Está fuera de `trabajo/<id>/` para que borrar lo extraído no
convierta en público algo privado. Sin ese archivo, un id de video es público; el de un documento o una página, solo si su ficha
ya se publicó, y cualquier otro, privado. Publicada quiere decir que está en algún commit de una rama remota conocida: así quien
clona el repo puede validar lo que trae. Un commit que todavía no se ha subido no prueba nada, y si no se puede comprobar, privado.
Con archivo manda el archivo: con otro contenido, o si no se puede leer, privado. Una nota pública no puede citar una fuente
privada, enlazar una nota privada ni usar una ficha que solo está en la raíz privada. Una privada sí puede enlazar notas públicas, y `quitar` una pública que una privada enlaza se niega.

### Estudiar una fuente privada

`destilar.py` mira el [destino](#el-destino-de-una-fuente) de la fuente, sea un video, un documento o una página. De una privada:

- Los borradores y la ficha van a `privado/borradores/`, nunca a la pública. La consulta recibe los índices de las dos raíces y,
  enteras, las notas de las dos que ya la citan. De una fuente pública, solo lo público.
- Si amplía una nota **privada**, es un borrador de ampliación en la privada. Si amplía una **pública**, no la toca: es una nota
  privada nueva con esa pública en `complementa`.
- Si el nombre propuesto no vale para una privada (una sola palabra, ya está en el repo público o en un borrador público, es el
  de la nota que amplía o ya es el de otra nota privada), se le añade `-privada`. Si así tampoco vale, la idea se rechaza con su
  motivo.

**Datos privados en una fuente pública.** Si quien lee un documento o una página pública responde con `datos_privados`, o no lo
dice como se le pide, la fuente pasa a `privado` antes de guardar la lista de ideas o un borrador y sigue por el camino privado.
Lo dice bien visible, con el tipo de dato y la orden para deshacerlo, y nombra las notas y borradores públicos que ya la citan:
no validan mientras siga privada.

**Una nota pública que nombra algo ahora privado** lleva ese nombre, y a veces lo que decía, en lo que se manda. Por eso
`destilar.py` con una fuente pública, y `verificar.py` con un borrador público, no consultan ni gastan si algo de lo que iban a
mandar nombra una fuente o una nota privada, esté donde esté: en su nombre, en `fuentes`, en un `[[enlace]]`, suelto en una frase, dentro
de una dirección o entre comillas de código. `destilar.py` manda el índice de todas las notas públicas; `verificar.py`, el propio borrador
y las notas y borradores públicos del mismo tema. Salen con 2, nombran esas notas, sin decir qué es lo privado, y dicen las salidas:

- Un borrador: corregirlo o borrarlo.
- Las notas publicadas: **una** sola orden `cerebro.py quitar <slug> [<slug>…]` con todas las que nombran algo privado, viajen o no
  en esa petición. Así se va también lo que comparten, sea una fuente ahora privada o algo privado en sus líneas del índice. Si el
  propio nombre de una nota es lo privado, no se repite: se dice aparte, para añadirlo a la orden. Si otra nota enlaza una de ellas,
  `quitar` se niega y dice cuál, como siempre.
- Si lo privado es una fuente que puede ser pública: `cerebro.py destino <id> publico`.

El destino se vuelve a mirar justo antes de escribir: si mientras tanto pasó a privado, manda privado. `--rescatar` usa el destino
de ese momento y las mismas reglas.

### El destino de una fuente

`leer.py` lo decide al leer y lo escribe antes que el texto. Si ya había uno, no lo cambia.

| Qué | Destino |
|---|---|
| Un archivo de este equipo | privado, siempre |
| Una dirección `https` cuya dirección final, tras las redirecciones, es de un servidor público, sin firma ni clave, y cuyo texto no trae nada de `privadas.txt` ni claves | publico |
| Nube compartida, dirección con usuario, firma, clave o un código imposible de adivinar, o que en algún salto resuelve a una red no pública | privado, por duda |

**Nube compartida** es un servicio donde cada cual guarda lo suyo; que un enlace se abra sin sesión no lo hace público. La lista
está en `NUBES`, en `scripts/descarga.py`: Google Drive, Docs y Sites, Dropbox, OneDrive, SharePoint, iCloud, Box, MEGA, pCloud,
WeTransfer, Notion, Airtable, Atlassian, Coda, Evernote, Loom, Typeform, DocSend, los formularios de Microsoft, los archivos de
Slack, Pastebin, HackMD, los gists de GitHub y las conversaciones de ChatGPT, Claude, Gemini y Perplexity. De Canva, Figma, Miro y
Trello, solo las rutas de diseños y tableros; de Zoom, solo las grabaciones (`/rec`).

La documentación oficial de esos servicios no es nube compartida. Es otra lista cerrada, `DOCUMENTACION`, en el mismo archivo:
sitios enteros (`developers.notion.com`, `docs.perplexity.ai`, `support.box.com`) o rutas (`notion.com/help`,
`airtable.com/developers`). No basta con que el nombre empiece por `docs.` o `help.`: en varias nubes lo elige el cliente. Las
demás comprobaciones (firma, código, red y texto) le valen igual.

**Un código imposible de adivinar** en la ruta quiere decir que la página es de quien tenga el enlace. Lo es un UUID, o un trozo de
16 o más letras y cifras seguidas con al menos una de cada; un guion, un punto, `_` o `~` separan trozos, así que un título con
guiones y un año no lo es. Excepción: 40 cifras hexadecimales en `github.com` y `raw.githubusercontent.com`, que son un commit.

La dirección se mira en cada salto. Cuenta como firma o clave un parámetro (también tras `#`) cuyo nombre sea de firma, clave,
testigo, sesión o contraseña, un valor largo que mezcla letras y cifras, o una clave conocida en cualquier parte. Lo que no se
pueda comprobar (un nombre que no se resuelve, `privadas.txt` sin leer) deja `privado`. La misma página leída de nuevo, aunque
haya cambiado de título, sigue privada si lo era.

`cerebro.py destino <id>` dice el destino, y con `publico` o `privado` lo cambia. A `publico` se niega, sin repetir lo hallado, si
el texto extraído o su ficha traen algo de `privadas.txt`, una clave o un correo, o si no hay texto que revisar. Si alguna nota o
borrador privado cita esa fuente, avisa de cuáles seguirán siendo privados. Un id que no existe se rechaza.

### Reglas dentro de la raíz privada

Las de formato de este documento y las de [lo que no se publica](#lo-que-no-se-publica) sobre claves, caracteres ocultos y copia de
la transcripción. **No** se miran tu lista privada, los correos ni las rutas de `/home/`: ahí pueden estar, y no hace falta
`privadas.txt`. El nombre de una nota privada tiene dos palabras o más y no aparece ya, como palabra entera, en los archivos del
último commit del repo público.

### El control del push

Mira cada commit que sube, aunque uno posterior lo borre, y sus avisos no repiten el nombre ni el texto hallado. Detiene el push:

- un enlace simbólico, en cualquier ruta;
- el nombre de una nota o un borrador privado, o el id de una fuente privada, como palabra entera (con letras, cifras, `_` o `-`
  pegados no cuenta), en contenido, rutas, mensajes, autores, ramas o etiquetas. Cuentan los de hoy y los de todo el historial del
  git privado, aunque la nota ya se haya retirado;
- la ficha de un documento o una página de destino privado, o una nota que los cita, aunque de ellos no quede nada en la carpeta
  de datos;
- un tramo de 8 palabras seguidas de una nota o un borrador privado, de su historial, o del texto de una fuente privada
  (`trabajo/<id>/transcript.md`, `texto.md`, su ficha y cada texto de sus listas `ideas/<id>/*.json`, aunque de ella ya solo quede
  esa carpeta). Se compara el cuerpo y cada texto de la cabecera por separado, sin URL ni nombres de campo: dos notas que citan la
  misma página no son una copia. Tampoco cuentan los lugares del principio de línea (`[p. 12]`, `[§ Título]`, `[párr. 14]`): una
  frase que en `texto.md` cruza de página se sigue viendo entera. Un tramo que ya está en una rama remota conocida no cuenta: ya
  era público;
- un correo en `conocimientos/`, `fuentes/` o `INDICE.md`;
- una raíz privada que falte o no valga, o algo privado que no se pueda leer o no tenga la forma esperada.

De un enlace `[[…]]` solo se ignora el destino, y solo si es el nombre de una nota o el id de una fuente: enlazar la misma nota o
citar el mismo video no es copiar. Lo que va tras `#` o tras `|`, y cualquier otro destino, es texto y se compara.

El título de un apartado de una página pública tampoco es privado: si una nota privada la cita en `fuentes`, esa cita no cuenta
como texto privado. Cuenta si el documento es privado, si falta su texto o si el lugar no está en él, y también si la misma cita
se repite en otro campo o en el cuerpo.

Nombres, claves, correos y tu lista privada se buscan en el archivo tal como está escrito y, además, en cada texto ya interpretado
de su cabecera YAML, sea nombre de campo o valor, de cualquier tipo y aunque el campo se repita: ahí un escape (`"\x74arifa"`) se lee
como la letra que esconde. Una cabecera que no se puede interpretar se mira solo tal como está escrita; si además lleva una barra
invertida (`\`), podría esconder un escape y el push se detiene.

Los controles de nombres y de tramos se pasan también al `validar`, `mostrar` y `aprobar` una nota pública, con su título y su
mensaje de commit: así se ve antes de tener un commit que rehacer.

**Lo que no cubre:** el control es contra descuidos, no contra quien quiera esconder algo. Esto lo revisas tú:

- menos de 8 palabras seguidas y lo privado contado con otras palabras;
- el texto de un PR (título y descripción);
- texto escapado fuera de la cabecera: `\uXXXX` en un JSON o en código, `&#…;` de HTML o `%XX` en una URL;
- los archivos de `privado/` que no sean `.md` de `conocimientos/`, `fuentes/` o `borradores/`: lo que digan no se compara.

## Lo que no se publica

`cerebro.py` rechaza una nota o una ficha pública si:

- falta un campo, está vacío (salvo los tres de relación) o su valor no es el permitido, o el YAML no es válido;
- `respaldo` y `contrastado` no concuerdan, o `CATALOGO.md` falta o no trae áreas;
- una nota `solo-fuente` no dice en su primer párrafo «según» y el nombre de una de sus fuentes;
- el slug, un tema o el id de una fuente están mal formados, o el nombre de la nota tiene la forma del id de un documento;
- cita un lugar que no está en el texto de su documento, o falta ese texto y es un borrador;
- un `[[…]]`, en la cabecera o en el cuerpo, no lleva a una nota aprobada o a una ficha (tampoco vale un borrador). Dentro de un
  bloque de código (entre ```` ``` ```` o `~~~`) o de código en línea no es un enlace, como en Obsidian. El código por sangría no se
  reconoce: un `[[…]]` ahí se rechaza como enlace roto;
- tiene caracteres que no se ven: de control (salvo salto de línea y tabulador), de ancho cero o de dirección del texto. El
  mensaje da la línea y el código Unicode. Los emojis compuestos con un unificador de ancho cero (U+200D) tampoco pasan;
- la nota pasa de 80 líneas;
- el borrador conserva la sección `## Por unir`;
- contiene un correo, una clave (PEM, AWS, GitHub, OpenAI, Anthropic, Slack, Google, JWT) o una ruta de `/home/` con un nombre
  real (`usuario`, `user`, `username` y `node` sí valen);
- contiene una palabra de tu lista privada (no importan mayúsculas, acentos ni saltos de línea, tampoco dentro del código);
- copia 12 o más palabras seguidas de la transcripción de uno de sus videos, o del texto de uno de sus documentos o páginas. De
  este se miran los párrafos, también el que sigue en otra página, sin sus líneas de título: citar en `fuentes` un apartado de
  título largo no es copiar. Repetir esa cita en otro campo o en el cuerpo, sí. Tampoco es copia el título del propio documento:
  no cuentan los tramos que caen enteros dentro del `title` de su `trabajo/<id>/ficha.json`; lo que siga al título, sí;
- hay un enlace simbólico en `borradores/`, `conocimientos/` o `fuentes/`;
- nombra algo privado o copia 8 palabras seguidas de algo privado, o cita una fuente privada ([notas privadas](#notas-privadas)).

El control antes del push detiene además cualquier commit que añada o cambie algo en `borradores/`, aunque otro posterior lo borre,
y lo que dice [El control del push](#el-control-del-push).

## Datos locales

Viven fuera del repo, en `~/.local/share/aprender/` (la variable `APRENDER_DIR` cambia la carpeta):

- `privadas.txt`: una palabra o frase por línea; `#` empieza un comentario. **Sin esta lista, o si está vacía, no se publica nada.**
  Se busca tal cual: «Cliente Ficticio» y `cliente-ficticio` van en dos líneas.
- `privado/`: la raíz de las [notas privadas](#notas-privadas), con su propio git sin remoto.
- `trabajo/<id>/transcript.md`: la transcripción del video. Después de la línea `## Transcript` van párrafos `[MM:SS] texto` o
  `[H:MM:SS] texto`, con títulos de capítulo `### …` entre medias. **Sin la transcripción de un video citado, la nota no se aprueba.**
- `trabajo/<id>/texto.md`, `ficha.json` y `documento.json`: lo que deja [`leer.py`](#leer-un-documento-o-una-página). **Sin el
  texto de un documento citado, la nota no se aprueba.**
- `trabajo/<id>/partes.md`: el índice por partes de un [documento largo](#documentos-largos). Lo escribe `destilar.py`.
- `destinos/<id>`: opcional, `publico` o `privado` ([el destino de una fuente](#el-destino-de-una-fuente)).
- `verificaciones/<slug>.json`: lo que dejó `verificar.py`: huella SHA-256 del borrador, `borrador` (su ruta real), fecha, URL de
  los documentos, recuento (de líneas), número de avisos (los de líneas y el de la [nota entera](#cómo-se-aprueba)), si había
  órdenes para una IA y `apartados`: `{URL: [leídos, total]}`, solo de las páginas recortadas; sin ninguna, `{}`.
- `intereses.md`: opcional, en qué trabajas y qué te interesa. Sin nombres de clientes ni datos de una empresa.
- `ideas/<id>/<fecha y hora>.json`: **todas** las ideas de un video, documento o página, cada una con su número, estado (`nueva`, `amplia`,
  `no-llega`, `repetida` o `rechazada`), motivo, puntos con sus motivos y total sobre 8 (vacíos si no se puntuó) y la idea tal
  como llegó; de un documento largo, además, `partes`: las que se leyeron. Un archivo por cada vez que se destila y hay ideas. Se
  escribe antes de puntuar: si se corta ahí, quedan con el estado `sin-puntuar`, sin borrador, y se pueden rescatar. Si la
  respuesta de quien propone no tiene la forma pedida, no se escribe ningún borrador y se guarda aquí entera, con el estado
  `respuesta-rechazada` y su motivo.
- `gastos/<id>.jsonl`: una línea por consulta a un modelo: fecha con zona, orden, tokens, si son medidos o previstos y, si
  viene, el coste en USD. Nada del contenido. Suman para el tope de esa fuente; si no se puede leer, no se consulta.

## Órdenes

Las órdenes sobre notas son las mismas para las [privadas](#notas-privadas), y todas necesitan la raíz privada.

```bash
uv run scripts/leer.py <archivo o https://…>          # deja el texto con sus lugares en trabajo/<id>/; no lo imprime
uv run scripts/cerebro.py destino <id> [publico|privado]   # dice o cambia adónde pueden ir las notas de esa fuente
uv run scripts/destilar.py --para '<objetivo>' -- <id>   # borradores de un video, un documento o una página ya leídos
uv run scripts/destilar.py --para '<objetivo>' --partes 4,7-9 -- <id>   # de un documento largo, las partes que digas
uv run scripts/destilar.py --rescatar N -- <id>       # borrador con la idea N de la última lista de esa fuente; no gasta
uv run scripts/cerebro.py validar <slug>              # revisa un borrador
uv run scripts/cerebro.py validar                     # revisa todo lo publicado y el índice
uv run scripts/cerebro.py mostrar <slug>              # enseña lo que se publicaría y su huella; no escribe nada
uv run scripts/verificar.py <slug> [--doc URL] [--entera] [--tope N]   # comprueba cada línea; sale con 0, 1 (avisos), 2 (falta algo) o 4 (tope de gasto)
uv run scripts/cerebro.py aprobar <slug> --huella H   # publica en un commit lo que leíste; nunca hace push
uv run scripts/cerebro.py aprobar <slug> --verificada # publica en un commit lo comprobado; nunca hace push
uv run scripts/cerebro.py quitar <slug> [<slug>…]     # retira una o varias notas en un commit
uv run scripts/cerebro.py clasificar <archivo.tsv>    # cambia área, tipo y temas de notas publicadas en un commit
uv run scripts/cerebro.py indice                      # genera INDICE.md
```

La huella cubre los bytes exactos que viste. Si algo cambió desde `mostrar` (también el día), `aprobar` se niega y hay que volver a
mostrar.
