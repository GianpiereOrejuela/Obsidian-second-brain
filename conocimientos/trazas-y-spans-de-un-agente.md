---
title: 'Trazas: ver por dentro lo que hace un agente'
area: ia
tipo: tecnica
tags:
- observabilidad
- agentes
- opentelemetry
para_que: Saber en qué paso falla, tarda o gasta un agente, en vez de adivinarlo por la respuesta final.
cuando_usar: Cuando tu agente hace varias llamadas o usa herramientas, y sobre todo antes de ponerlo en marcha de verdad.
cuando_no: En una prueba rápida de una sola llamada; basta con imprimir la petición y la respuesta.
requiere: []
complementa:
- '[[bucle-del-agente]]'
alternativa_a: []
fuentes:
- '[[2B9QTg_-nyc|43:27]]'
- '[[2B9QTg_-nyc|43:57]]'
- '[[2B9QTg_-nyc|44:52]]'
- '[[2B9QTg_-nyc|46:00]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Traces and Spans]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Instrument your Agent]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Key Metrics to Track]]'
respaldo: oficial
contrastado: https://opentelemetry.io/docs/concepts/signals/traces/
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** una traza es una tarea completa del agente. Cada paso, como una llamada al modelo o a una herramienta, es un *span*.

**Cómo se hace:**
1. Usa OpenTelemetry, un estándar abierto: lo que registres vale para distintas plataformas.
2. Mira si tu framework ya lo trae o si hay una librería que lo añada. Donde no llegue, crea los spans a mano.
3. Ponles atributos para poder filtrar: usuario, sesión, versión del modelo (§ Instrument your Agent). Mejor al crear el span.
4. Si un paso falla, márcalo como `Error`. Sin marcar, el estado queda en `Unset`, que significa que acabó sin errores.

**Qué mirar:**
- Lo que recibe de verdad el modelo: cuánto ocupan las instrucciones, cuántos mensajes se acumulan y qué queda tras resumir la
  conversación. El autor del video abre cada petición en un visor de su propio programa (43:27).
- El paso más lento. Si son 20 segundos de llamadas al modelo, prueba uno más rápido o lánzalas a la vez (§ Key Metrics to Track).
- Las llamadas que apenas mejoran el resultado: quizá sobren (§ Key Metrics to Track).

**Error común:** mirar solo la respuesta final. No dice en qué paso empezó el fallo.
