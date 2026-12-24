# Obsidian Second Brain

Un segundo cerebro en Markdown del que también aprende Claude Code.
Le pasas un video, un documento o una página, Claude propone notas cortas con sus técnicas, un segundo modelo las comprueba y solo te preguntan lo que queda en duda.
Después, cuando construyes algo, Claude busca las notas que aplican y te dice cuáles usó.

## Requisitos

- Linux.
- [Claude Code](https://code.claude.com/docs/en/setup) con la sesión iniciada.
- `git`, `ffmpeg`, `uv` y `node`. Si falta alguno, el paso 2 lo dice y explica cómo instalarlo.

## Uso en 3 pasos

**1. Clona el repo.** Si vas a subir tus notas a tu GitHub, haz antes un fork y clona el tuyo.

```bash
git clone https://github.com/GianpiereOrejuela/Obsidian-second-brain.git
cd Obsidian-second-brain
```

**2. Prepara tu máquina.** Primero dice qué va a hacer y pregunta. Se puede repetir: solo hace lo que falte.

```bash
bash scripts/preparar.sh
```

Instala `yt-dlp` y [claudetube](https://github.com/moazessam376-dev/claudetube) en `~/.local/share/aprender/`, y activa en este
repo un control antes de cada `git push`.

Después abre `~/.local/share/aprender/privadas.txt` y escribe las palabras que nunca deben publicarse, una por línea: clientes,
proyectos, personas, dominios, nombres de tus máquinas. **Con la lista vacía no se publica nada.**

**3. Aprende de un video, un archivo o una página.** Abre Claude Code en la carpeta del repo y pásale la URL o el archivo.

```bash
claude
```

```text
/aprender <URL o archivo>
```

Claude te pregunta para qué quieres aprenderlo. Saca el texto sin meterlo en la conversación, un modelo aislado propone
borradores en `borradores/` y Claude contrasta cada uno con la documentación oficial. Elegir la fuente autoriza a guardar lo que
salga de ella: la nota que un segundo modelo comprueba sin avisos pasa a `conocimientos/`, en un commit, sin preguntarte. Lo
dudoso te lo enseña entero y solo entra con tu «sí». Al final te dice qué publicó y cómo quitarlo. No hace push. Lo que sale de
[una fuente privada](#leer-documentos-y-páginas-web) va a `privado/`, nunca al repo.

Aprender de otro video no repite notas: cada idea sale como nueva, como ampliación de una nota que ya tienes o como repetida, y
lo repetido queda guardado en tu carpeta de datos, sin borrador. Una ampliación parte de la nota publicada, y si al unirla se
pierde una fuente, un enlace o respaldo, no se publica sin que la leas.

No todo lo que dice un video se guarda. El modelo propone todas sus ideas y otra consulta, aparte, las compara y las puntúa (útil
para ti, concreta, comprobable y duradera); se quedan las que suman 6 o más de 8 sin un cero en útil ni en concreta. Lo que caduca
pronto se guarda para revisarlo en un mes. El resto sale en «No llegan», con el motivo, y queda entero en tu carpeta de datos.
Claude rescata lo que de verdad te sirva y te dice qué y por qué; para otra, pídesela o ejecuta
`uv run scripts/destilar.py --rescatar N -- <id>`, que no gasta. Si no se puede puntuar, no se descarta nada y te avisa. La tabla
está en [FORMATO.md](FORMATO.md#qué-se-guarda-de-un-video).

Para que «útil» sea útil para ti, escribe en `~/.local/share/aprender/intereses.md` en qué trabajas y qué te interesa, en unas
líneas y sin nombres de clientes ni datos de una empresa: se envían al modelo que puntúa. El que escribe las notas nunca los ve.
No pueden llevar palabras de `privadas.txt`. Sin ese archivo cuenta solo tu objetivo.

Si el video no tiene subtítulos hace falta Whisper, que descarga varios gigas: `bash scripts/preparar.sh --audio`. Si YouTube
bloquea, se para: no se usan cookies ni se insiste. Se probó en Linux con un video de 9 minutos: sin tarjeta gráfica tardó 24 y
el texto se pareció un 94 % a sus subtítulos.

El formato de una nota está en [FORMATO.md](FORMATO.md). También puedes escribir un borrador a mano en `borradores/<slug>.md`,
revisarlo con `uv run scripts/cerebro.py validar <slug>`, leerlo con `uv run scripts/cerebro.py mostrar <slug>` y publicarlo con
la huella que enseña: `uv run scripts/cerebro.py aprobar <slug> --huella <huella>`. La nota necesita la transcripción del video
que cita o, si cita un documento o una página, su texto leído.

## Leer documentos y páginas web

```bash
uv run scripts/leer.py <archivo o https://…>
```

Deja el texto de un PDF, un Word (`.docx`), un Markdown, un texto o una página web en tu carpeta de datos, con la página o el
apartado delante de cada párrafo para poder citarlo. No lo imprime. No hay OCR, así que un PDF escaneado no se lee.

Con ese texto, `uv run scripts/destilar.py --para '<objetivo>' -- <id>` propone notas como con un video, y
`scripts/verificar.py` las comprueba contra los párrafos que citan; `/aprender` hace las dos cosas. Cada nota
[cita su fuente](FORMATO.md#citar-un-documento-o-una-página) con la página, el apartado o el párrafo, y `cerebro.py` rechaza un
lugar que no esté en el texto.

Hasta 120.000 caracteres se estudia entero. Un documento más largo, como un libro, no se lee entero: otra consulta ve su índice y
su comienzo, elige las partes que sirven a tu objetivo y solo esas se estudian; te dice cuáles, cuántas hay y dónde está el
índice, `partes.md`. Para estudiar las que tú digas, sin elegir: `--partes 4,7-9`. Cómo se parte y cuánto se toma, en
[FORMATO.md](FORMATO.md#documentos-largos).

Cada lectura dice si lo que salga de ella podrá ser público y por qué. Un archivo de tu equipo es privado siempre; una página solo
es pública si su dirección es de un servidor público, sin usuario, firma ni clave, y su texto no trae nada de `privadas.txt` ni
claves. Ante la duda, privada. Para cambiarlo, `uv run scripts/cerebro.py destino <id> publico` (se niega si el texto trae algo
privado, una clave o un correo) o `privado`. Los límites y los detalles, en
[FORMATO.md](FORMATO.md#leer-un-documento-o-una-página).

Los borradores de una fuente privada van a tus [notas privadas](#notas-privadas), nunca al repo. Y si al estudiar una fuente
pública el modelo ve datos de personas, de clientes o de una empresa, la pasa a privada y te dice cómo deshacerlo. Es un juicio
de un modelo: puede no verlos.

## Cómo se comprueba una nota

Antes de publicar sin preguntar, `scripts/verificar.py` le pasa el borrador, línea a línea, a un segundo modelo que no lo
escribió y que no tiene herramientas ni ve tus ajustes. Recibe la documentación, la ficha de la fuente, las otras notas del mismo
tema y los párrafos cercanos a los minutos citados de un video, o a los lugares citados de un documento o una página. El script no
se fía de su respuesta: busca cada cita en su fuente, y una línea que el modelo se salta, o un «consejo» con cifras o código,
cuenta como aviso. Cada comprobación gasta una consulta más de tu cuenta. A un borrador público no lo acompaña documentación de una dirección que sería privada (nube compartida, con
clave o de tu red): la comprobación se detiene sin mandar nada.

De una página de documentación larga (15.000 caracteres o más) no recibe todo: otra consulta, delante, ve la nota y un índice de
sus apartados y elige los que tocan, y el script dice cuántos se leyeron. Con una página muy larga las dos consultas gastan
menos que mandarla entera; con `uv run scripts/verificar.py <slug> --entera` va entera.

Cada video, documento o página tiene un tope de gasto de 500.000 tokens en 24 horas: cuenta lo que se envía a los modelos y lo que responden, no
lo que releen de su caché. Una consulta que pasaría del tope no empieza, y con tu «sí» se repite con `--tope N`. Lo gastado
queda en `~/.local/share/aprender/gastos/`, sin nada del contenido.

La nota se publica sola solo si no hay ningún aviso, no se detectan órdenes para una IA, se comprobó con la página de
`contrastado` (con ninguna, si es `solo-fuente`) y el borrador no ha cambiado desde la comprobación, que tiene que ser del
mismo día.

Cuando no hay documentación, la nota se comprueba solo contra su fuente y la ficha, y se publica igual: empieza diciendo
«según <canal>» (o su autor o su título, si es un documento), queda `solo-fuente`, y el índice y el commit lo dicen. Esa
comprobación asegura que la nota cuenta lo que dice la fuente, no que sea cierto.

**No es infalible.** Que una cita exista no prueba que diga lo mismo que la línea: eso lo juzga el modelo, y puede equivocarse.
La página con la que se contrasta la elige Claude y puede estar anticuada o no ser la buena. De la fuente solo ve lo cercano a
los minutos o lugares citados. Lo publicado así no lo ha leído nadie.

- Para leerlas antes, pídelo al pasar la fuente («quiero leerlas antes de publicar»): entonces te pregunta por todas.
- Para quitar una: `uv run scripts/cerebro.py quitar <slug>`; con varios nombres (`quitar <slug> <slug>…`), todas o ninguna. Es un
  commit nuevo: la nota sigue en el historial de git y, si ya la habías subido, estuvo publicada. Si otra nota la enlaza, o enlaza
  la ficha de un video que se iría con ella, se niega y dice cuál.
- El push sigue siendo solo si lo pides. Es el momento de repasar lo que se va a hacer público: `git log -p @{u}..`.

## Cómo se ordenan las notas

Cada nota tiene **un área**, **un tipo** (herramienta, técnica, práctica, concepto o advertencia) y varios temas, del asunto
concreto a la marca. Además dice qué la respalda: `oficial` (una página oficial del producto), `corroborado` (otra fuente
independiente) o `solo-fuente` (solo lo dice la fuente). `INDICE.md` agrupa por área y cada línea lleva el tipo y los temas.

El catálogo, [CATALOGO.md](CATALOGO.md), define las áreas y los tipos. Para ver todo lo que tienes de algo, pregúntalo:
«¿qué herramientas de Google tengo?». Claude responde con todas las notas del índice que encajan, sin abrirlas, dice cuántas
son y señala las `solo-fuente`.

**Para añadir un área**, escribe su línea en la lista «Áreas» del catálogo, como las demás. No hay que tocar código.

**Para reordenar notas ya publicadas**, escribe un archivo con una línea por nota: slug, área, tipo y temas, separados por
tabuladores (los temas entre sí, por comas). Después:

```bash
uv run scripts/cerebro.py clasificar <archivo.tsv>
```

Es un solo commit y cambia únicamente esos tres campos. Con una línea mala no cambia ninguna nota.

## Notas privadas

Para lo que nunca debe llegar al repo público, `preparar.sh` crea `privado/` dentro de tu carpeta de datos, con su propio git sin
remoto, y la enlaza en el repo como `privado` (en Obsidian, vista «Privadas»). Si ya usabas el repo, ejecútalo una vez: sin esa
carpeta ninguna orden sobre notas funciona. Escribe el borrador en `privado/borradores/<slug>.md`, con un nombre de dos palabras o
más, y usa las mismas órdenes. El control antes del push detiene los nombres y las frases de esas notas, pero no lo que cuentes
con otras palabras, ni menos de 8 palabras seguidas, ni el texto de un PR; y `verificar.py` manda al modelo el borrador privado.
El detalle está en [FORMATO.md](FORMATO.md#notas-privadas).

## Usarlo desde otros proyectos

```bash
bash scripts/preparar.sh --global
```

Enlaza las skills del repo en `~/.claude/skills/` (o en `$CLAUDE_CONFIG_DIR/skills/`). Desde cualquier proyecto tienes:

- `/aprender`, que guarda las notas en este repo.
- `conocimientos`, que busca en el índice las notas que aplican a tu tarea. Para una tarea abre como máximo tres, más las que
  estas requieren. Descarta las que no convienen, avisa de las vencidas o sin contrastar y cita cada una con su minuto, página o
  sección. Solo
  lee y nunca usa borradores. Está descrita para que Claude la use al diseñar automatizaciones, agentes o contenido. También
  puedes preguntar: «¿qué sabes de reintentos?». Si pones delante un área, un tipo o un tema («solo programación: …»), usa
  solo esas notas.

Las notas están fuera de tu proyecto, así que Claude puede pedirte permiso para leerlas. Con `claude -p` no hay nadie que lo dé
y no las lee. Para darlo de una vez, abre Claude Code así:

```bash
claude --add-dir <carpeta de este repo>
```

Si ya tienes una skill con ese nombre, no la pisa y lo avisa. Ejecútalo en la copia principal del repo, no en un worktree. Si
mueves la carpeta, borra los enlaces (mira «Desinstalar») y repite.

## Empezar con tus notas

Puedes quedarte con las notas que trae el repo: no tienes que hacer nada. Para empezar de cero, con `privadas.txt` ya rellena:

```bash
git rm -q -r --ignore-unmatch -- 'conocimientos/*.md' 'fuentes/*.md'
uv run scripts/cerebro.py indice
git add INDICE.md
git commit -m "docs: empezar con mis notas"
```

Las notas borradas siguen en el historial de git. Si el repo no trae ninguna, git dirá que no hay nada que confirmar.

## Verlo en Obsidian

1. En [Obsidian](https://obsidian.md), elige «Abrir carpeta como bóveda» y la carpeta del repo.
2. Abre [conocimientos.base](conocimientos.base): tablas con las notas por área y por tipo, las que toca revisar en 30 días y
   los borradores. Necesita una versión de Obsidian con «Bases».
3. La vista de gráfico enseña cómo se relacionan las notas y de qué video, documento o página sale cada una.

Hay un plugin opcional que ayuda a Claude a escribir Markdown y bases de Obsidian. Se instala con
`claude plugin install obsidian@obsidian-skills --scope project`. Todo funciona sin él.

## Qué se protege y qué no

Se protege:

- La transcripción, los fotogramas y el texto de un documento se quedan en tu carpeta de datos, fuera del repo. Los lee un modelo
  de Claude con tu cuenta: el de un video, encerrado en su carpeta y sin poder más que leer; el de un documento va entero en la
  consulta, sin herramientas. El que comprueba las notas recibe solo los párrafos cercanos a lo citado.
- `borradores/` no entra en git. Una nota se publica sin que la veas solo si pasa la comprobación de
  [arriba](#cómo-se-comprueba-una-nota); las demás, solo con tu «sí».
- Al aprobar se rechazan las palabras de tu lista, correos, claves conocidas, rutas de `/home/` con un nombre y copias de 12 o más
  palabras seguidas de la transcripción o del documento (repetir el título del documento no cuenta).
- Antes de cada push se revisa lo que sube: tu lista, claves, rutas de `/home/` y borradores. Se salta con `--no-verify`, y no
  está activo si `preparar.sh` avisó de que no lo activaba.

No se protege todo. Un nombre que no está en tu lista pasa. Una clave de un formato que no conoce, también. Una frase copiada
con un par de cambios puede no contar como copia. La comprobación del segundo modelo mira si la nota es cierta, no si es
privada. **La última barrera es que repases lo que subes antes de pedir el push.**

## Mantenimiento

**Actualizar `yt-dlp`** cuando YouTube cambie y deje de bajar: pon la versión nueva en la línea `YT_DLP=` de
[scripts/preparar.sh](scripts/preparar.sh), tal como la imprime `yt-dlp --version`, y vuelve a ejecutar
`bash scripts/preparar.sh`. La versión también está en `pruebas/test_preparar.py`.

**Pruebas**, sin red:

```bash
uv run -q --no-project --with pyyaml --with pypdfium2 python -m unittest discover -s pruebas
```

## Desinstalar

Primero mira qué son: borra solo los enlaces que apuntan a este repo.

```bash
ls -l ~/.claude/skills/
rm ~/.claude/skills/aprender ~/.claude/skills/conocimientos
```

La carpeta de datos se borra con `rm -rf ~/.local/share/aprender` (o la que indique `APRENDER_DIR`). **Se pierden tu
`privadas.txt`, las transcripciones y tus notas privadas, que no tienen copia en ningún otro sitio.** Por último, borra la carpeta
del repo. Con ella se van tus borradores y los commits que no hayas subido. `uv`, `ffmpeg` y los demás programas se quedan.

## Lo que no está probado

- macOS.

Las pruebas usan programas de mentira: no llaman a YouTube ni a Claude.

## Licencias

- Código: [MIT](LICENSE).
- Notas (`conocimientos/` y `fuentes/`): [CC BY 4.0](LICENSE-NOTAS). Puedes reutilizarlas citando la autoría.
