---
title: Describir bien las herramientas de un agente
area: ia
tipo: tecnica
tags:
- herramientas
- agentes
para_que: Que el agente elija la herramienta correcta y la llame con los datos que toca.
cuando_usar: Cuando das una herramienta o un subagente a tu agente, o no usa el que esperabas.
cuando_no: Si la herramienta falla también cuando la ejecutas tú, el problema no es la descripción.
requiere: []
complementa:
- '[[bucle-del-agente]]'
- '[[repartir-trabajo-entre-subagentes]]'
- '[[conectar-servicios-con-mcp]]'
alternativa_a: []
fuentes:
- '[[2B9QTg_-nyc|13:39]]'
- '[[2B9QTg_-nyc|14:02]]'
- '[[2B9QTg_-nyc|30:27]]'
- '[[2B9QTg_-nyc|37:30]]'
- '[[web-ai-agents-for-beginners-04-tool-use-read-c99d28|§ Function/Tool Calling]]'
- '[[web-ai-agents-for-beginners-04-tool-use-read-c99d28|§ Microsoft Agent Framework]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Common Issues]]'
respaldo: oficial
contrastado: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** el modelo decide qué herramienta usar por su descripción. Para Anthropic, es lo que más influye en que la use bien.

**Qué poner en cada una:**
- Qué hace, cuándo usarla y cuándo no.
- Qué devuelve, y qué no devuelve si puede dar lugar a dudas.
- Cada parámetro con su tipo, qué significa y un ejemplo de valor. Marca los obligatorios.
- Tres o cuatro frases como mínimo; más si es compleja.

**Cómo organizarlas:**
- Junta las operaciones parecidas en una sola, con un parámetro `action`. Menos herramientas, menos dudas al elegir.
- Si usas varios servicios, empieza el nombre por el servicio: `github_list_prs`, `slack_send_message`.
- Devuelve solo los datos que hacen falta para el paso siguiente. Lo que sobra ocupa contexto y estorba.

**No escribas el esquema a mano si tu framework lo hace:** en Python, algunos lo sacan de los tipos y del texto de la función con un
decorador (§ Microsoft Agent Framework).

**Si no acierta:** ejecuta la herramienta sin el agente y mira su salida. Si está bien, corrige los parámetros, el nombre y la
descripción (§ Common Issues).

**Error común:** una descripción de una línea, como «da el precio de una acción». No dice cuándo usarla ni qué devuelve.
