---
title: 'El bucle del agente: qué pasa desde que pides algo hasta que termina'
area: ia
tipo: concepto
tags:
- agentes
- herramientas
para_que: Entender por qué un agente da varios pasos ante una sola petición, y dónde poner tus controles si programas uno.
cuando_usar: Cuando programas un agente sin framework, o necesitas depurar uno que no termina o termina antes de tiempo.
cuando_no: Si tu automatización hace una sola llamada al modelo, sin herramientas, no hay bucle que entender.
requiere: []
complementa: []
alternativa_a: []
fuentes:
- '[[2B9QTg_-nyc|04:18]]'
- '[[2B9QTg_-nyc|05:33]]'
- '[[2B9QTg_-nyc|07:04]]'
- '[[2B9QTg_-nyc|08:10]]'
- '[[2B9QTg_-nyc|10:50]]'
- '[[web-ai-agents-for-beginners-04-tool-use-read-c99d28|§ Function/Tool Calling]]'
respaldo: oficial
contrastado: https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** un agente son dos bucles. El de fuera habla contigo; el de dentro habla con el modelo hasta acabar la tarea. El modelo
no ejecuta nada: pide una herramienta y la ejecuta tu código.

**Cómo funciona el de dentro, con la API de Claude:**
1. Envías el mensaje de la persona y la lista de herramientas.
2. Si la respuesta trae `stop_reason: "tool_use"`, el modelo está pidiendo una o varias herramientas, con sus argumentos.
3. Tu código las ejecuta y prepara un `tool_result` para cada una.
4. Vuelves a llamar con todo: los mensajes de antes, la respuesta del modelo y esos resultados.
5. Repites mientras el motivo de parada sea `tool_use`.

**En la Responses API de OpenAI** es lo mismo con otros nombres: la petición llega con un `call_id` y el resultado se devuelve
como `function_call_output` con ese mismo `call_id` (§ Function/Tool Calling).

**Errores comunes:**
- Tomar la primera respuesta como la final: puede ser solo la petición de una herramienta.
- Dar por buena cualquier parada. `max_tokens` o `refusal` también cierran el bucle, y tu código tiene que tratarlos aparte.
- No contar con que el modelo conteste sin pedir ninguna herramienta.
