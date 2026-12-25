---
title: Dar a cada paso del agente solo el contexto que necesita
area: ia
tipo: practica
tags:
- contexto
- agentes
- herramientas
para_que: Que tu agente no se distraiga, no elija mal la herramienta y no arrastre un error de un paso a otro.
cuando_usar: Cuando tu agente da muchos pasos, tiene muchas herramientas o empieza bien y acaba perdido.
cuando_no: Si tu programa hace una sola llamada corta al modelo, sin herramientas.
requiere: []
complementa:
- '[[cuidar-el-contexto-de-la-sesion]]'
- '[[repartir-trabajo-entre-subagentes]]'
- '[[trazas-y-spans-de-un-agente]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-12-context-engin-45a9cd|§ Managing Context]]'
- '[[web-ai-agents-for-beginners-12-context-engin-45a9cd|§ Context Poisoning]]'
- '[[web-ai-agents-for-beginners-12-context-engin-45a9cd|§ Context Distraction]]'
- '[[web-ai-agents-for-beginners-12-context-engin-45a9cd|§ Context Confusion]]'
respaldo: corroborado
contrastado: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** el contexto se gasta. Cuanto más metes, peor recuerda el modelo lo que hay dentro, aunque todavía quepa.

**Cómo se hace:**
- **Datos:** pasa la ruta, la consulta o el enlace, y que el agente abra lo que necesite. No lo cargues todo antes de empezar.
- **Salidas grandes:** ejecuta el código o lee el documento en un entorno aparte y devuelve solo el resultado (§ Managing Context).
- **Herramientas:** da solo las que sirven para esa tarea. Claude empieza a elegir peor a partir de 30 a 50.
- **Historial:** pon un disparador, por número de turnos o por tamaño, que resuma lo importante y quite el resto.
- **Resultados viejos de herramientas:** es lo primero que puedes borrar sin mucho riesgo.

**Señales de que sobra contexto:** repite acciones que ya hizo o vuelve a detalles antiguos que no vienen al caso
(§ Context Distraction).

**Un error que se queda dentro** (§ Context Poisoning): el agente inventa un dato, lo guarda y sigue trabajando sobre él.
- Comprueba los datos antes de añadirlos al contexto o a la memoria.
- Si sospechas que ya hay uno malo, empieza un hilo nuevo.

**Error común:** dar dos herramientas que se parecen. Si una persona duda cuál usar, el modelo también.
