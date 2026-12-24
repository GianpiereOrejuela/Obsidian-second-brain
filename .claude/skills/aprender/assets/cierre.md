Fuente: <título> · <duración, o páginas y apartados> · <subtítulos, audio, archivo o página web> · destino: <público o privado>
Documento largo: <partes leídas, con sus páginas, y cuántas quedan; su índice está en `partes.md`; con `--partes` se estudian las que digas. Si cabe entero, quita esta línea>

| Nota | Para qué | Estado |
|---|---|---|
| <slug> | <para_que> | publicada tras comprobarla / publicada tras leerla / ampliada / borrador / descartada |

Repetidas, sin nota nueva: <idea → [[nota]] que ya la cubre, o ninguna>
Rescatadas de «No llegan»: <número y título de cada una y por qué sirve, o ninguna; si las ideas quedaron sin puntuar, dilo aquí>
No llegaron, guardadas: <número y título de cada una, o ninguna>. Para rescatar una: `uv run "<RAIZ>/scripts/destilar.py" --rescatar N -- <id>`
Contrastado con documentación: <qué notas, o ninguna>
Solo según su fuente (`solo-fuente`): <qué notas y qué se buscó para cada una, o ninguna>
Privado: <qué quedó en `privado/` (fuente, borradores o notas) y por qué, o nada>
Pendiente: <borradores sin aprobar y por qué, fotogramas que faltaron o nada>
Gastado en este video, documento o página en las últimas 24 horas: <tokens de la última línea «gasto:»>
Para quitar una: `uv run "<RAIZ>/scripts/cerebro.py" quitar <slug>`
Sin push: las notas están en commits locales. Antes de pedirlo, repasa lo que se hará público.
