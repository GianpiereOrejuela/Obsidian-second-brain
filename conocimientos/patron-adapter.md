---
title: 'Adapter: traducir entre dos sistemas que no se entienden'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- estructural
- integraciones
para_que: Conectar dos sistemas con formatos distintos sin cambiar ninguno de los dos.
cuando_usar: Cuando integras un sistema antiguo, una librería o una API de otros cuyo formato no encaja con el tuyo.
cuando_no: Cuando puedes cambiar el otro lado y resulta más sencillo que mantener una pieza nueva.
requiere: []
complementa:
- '[[patron-decorator]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|07:39]]'
- '[[rqOaZf4xMlI|08:08]]'
- '[[2B9QTg_-nyc|15:49]]'
- '[[2B9QTg_-nyc|16:51]]'
- '[[2B9QTg_-nyc|17:40]]'
- '[[2B9QTg_-nyc|18:39]]'
- '[[2B9QTg_-nyc|20:00]]'
respaldo: oficial
contrastado: https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** una pieza intermedia convierte lo que entrega un lado en lo que espera el otro (07:39-08:08).

**Cómo se hace:**
1. Aclara qué entrega un lado, como un JSON antiguo o un XML, y qué necesita el otro (07:39).
2. Pon ahí toda la traducción, y nada de reglas de negocio.
3. Tu código habla con el adaptador usando siempre tu propio modelo de datos.

**Cómo se usa hoy:**
- Entre sistemas completos se llama capa anticorrupción. Microsoft la propone para migrar por etapas un sistema antiguo sin dejar de usarlo.
- A esa escala tiene un costo: añade latencia y un servicio más que mantener.

**Ejemplo, un agente que puede usar varios modelos de IA:**
- Defines tus propios tipos para mensajes, herramientas y respuestas.
- Escribes un archivo por proveedor, que traduce de tus tipos a su librería y de vuelta.
- Cada librería se importa solo en su archivo. Para cambiar de proveedor no tocas el resto.

**Errores comunes:**
- Dejar pasar los datos sin validarlos. Si un lado es menos fiable, ese es el sitio para comprobarlos.
- Copiar el diagrama de clases al pie de la letra en vez de entender el problema (08:08).
