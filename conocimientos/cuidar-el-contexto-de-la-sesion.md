---
title: Cuidar el contexto de una sesión larga de Claude Code
area: ia
tipo: practica
tags:
- claude-code
- anthropic
- contexto
para_que: Que Claude responda bien en sesiones largas y no gastes de más en releer lo que ya no hace falta.
cuando_usar: Al cambiar de tarea en la misma sesión, cuando se alarga mucho o cuando repite el mismo error.
cuando_no: Cuando sigues en la misma tarea y todavía necesitas los detalles de la conversación.
requiere: []
complementa:
- '[[memoria-entre-sesiones]]'
- '[[contexto-comun-entre-proyectos]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|08:11]]'
- '[[Bf7hfpItrDk|22:00]]'
- '[[Bf7hfpItrDk|24:45]]'
- '[[Bf7hfpItrDk|25:06]]'
- '[[Bf7hfpItrDk|26:15]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/best-practices
aprobado: 2026-12-23
revisar: 2027-06-23
---

**Idea:** cada mensaje vuelve a enviar toda la conversación. Una sesión con tareas mezcladas cuesta más y distrae al agente.

**Cómo se hace:**
1. Mira qué ocupa espacio con `/context` (25:06) y qué gasta más con `/usage`.
2. Al cambiar de tarea, empieza de cero con `/clear` (26:15). Con un nombre, `/clear pagos`, la encuentras luego en `/resume`.
3. Si sigues en la misma tarea, resume con `/compact` (08:11) y di qué conservar: `/compact guarda los cambios de la API`.
4. Lo que valga para siempre, en `CLAUDE.md`. `/init` crea uno inicial a partir del proyecto (24:45).

**Valores (documentación oficial, diciembre de 2026):**
- La mayoría de los modelos actuales admite 1 millón de tokens. El video, de febrero, muestra 200 mil.
- Claude Code resume solo antes de llenarse: quedarse sin espacio es raro. Lo que se nota es el gasto.
- `/compact` en una sesión larga también gasta, porque lee la conversación entera.
- En los planes de pago, `/usage` también reparte el gasto reciente entre skills, subagentes y cada servidor MCP.

**Errores comunes:**
- Buscar qué herramienta gasta de más en el contador que sale mientras trabaja (22:00). Solo cuenta lo que Claude escribe en ese turno,
  no lo que lee. Para eso está `/usage`.
- Corregir una tercera vez lo mismo. Tras dos intentos fallidos, `/clear` y un encargo mejor escrito.
- Creer que `/clear` borra la conversación para siempre: se recupera con `/resume`.
- Tener conectados servidores MCP que no usas: cada uno ocupa contexto.
