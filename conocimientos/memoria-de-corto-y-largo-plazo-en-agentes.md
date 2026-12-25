---
title: Dar memoria a tu propio agente
area: ia
tipo: tecnica
tags:
- memoria
- agentes
para_que: Que un agente que programas tú recuerde datos y preferencias de una conversación a otra.
cuando_usar: Cuando tu agente atiende a la misma persona o el mismo proyecto varias veces y siempre empieza de cero.
cuando_no: Si cada tarea es independiente y no gana nada con lo que pasó en la anterior.
requiere: []
complementa:
- '[[describir-bien-las-herramientas]]'
- '[[contexto-justo-para-un-agente]]'
alternativa_a:
- '[[memoria-entre-sesiones]]'
fuentes:
- '[[2B9QTg_-nyc|36:45]]'
- '[[2B9QTg_-nyc|37:06]]'
- '[[2B9QTg_-nyc|37:30]]'
- '[[2B9QTg_-nyc|40:21]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Short Term Memory]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Long Term Memory]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Structured RAG (Retrieval Augmented Generation)]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Making AI Agents Self-Improve]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Optimizations for Memory]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Mem0]]'
- '[[web-ai-agents-for-beginners-13-agent-memory-575fcf|§ Cognee]]'
respaldo: corroborado
contrastado: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** lo que hay en la conversación se pierde al cerrarla. Lo que deba durar se guarda fuera y se trae solo cuando hace falta.

**Cómo se hace:**
1. Dale dos herramientas, una para guardar y otra para recordar, con buenas descripciones. En el video son `remember` y `recall`.
2. Guarda en algo sencillo: archivos, una tabla o una base de datos. El video usa archivos JSON con etiquetas.
3. Ten un índice que diga qué hay en cada archivo. El agente lo mira primero y abre solo el que necesita.
4. Lo que tenga campos claros, como una reserva, guárdalo por campos: destino, fecha, hora. Así responde preguntas exactas
   (§ Structured RAG).

**Quién decide qué se guarda:**
- El propio agente, con esas herramientas.
- Otro agente que lee la conversación, saca lo que vale la pena y lo resume (§ Making AI Agents Self-Improve).
- Si eso la vuelve lenta, un modelo barato mira antes si hay algo que guardar o buscar (§ Optimizations for Memory).

**Si no quieres montarlo tú:** Mem0 extrae los recuerdos y decide si añade, cambia o borra (§ Mem0). Cognee, de código abierto, los
guarda como un grafo (§ Cognee).

**Cuidados:**
- Quita los datos delicados antes de escribir en la memoria. No confíes en que el modelo se niegue siempre.
- Si guardas en archivos, rechaza cualquier ruta fuera de la carpeta de memoria.

**Error común:** creer que la sesión guarda algo. Se borra al terminar o al reiniciar el programa (§ Short Term Memory).
