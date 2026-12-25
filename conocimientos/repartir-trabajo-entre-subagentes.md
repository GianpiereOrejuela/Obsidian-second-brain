---
title: Repartir trabajo entre subagentes
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- subagentes
para_que: Hacer varias tareas independientes a la vez y mantener tu conversación limpia.
cuando_usar: Cuando las tareas no dependen entre sí, generan mucha salida o quieres una revisión de alguien que no vio el trabajo.
cuando_no: Cuando el cambio es pequeño, las tareas tocan los mismos archivos o necesitas ir y venir con el agente.
requiere: []
complementa:
- '[[cuidar-el-contexto-de-la-sesion]]'
- '[[crear-una-skill]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|1:08:20]]'
- '[[Bf7hfpItrDk|1:09:03]]'
- '[[Bf7hfpItrDk|1:09:27]]'
- '[[Bf7hfpItrDk|1:10:11]]'
- '[[Bf7hfpItrDk|1:10:39]]'
- '[[2B9QTg_-nyc|27:48]]'
- '[[2B9QTg_-nyc|28:20]]'
- '[[2B9QTg_-nyc|30:27]]'
- '[[2B9QTg_-nyc|31:09]]'
- '[[2B9QTg_-nyc|31:33]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/sub-agents
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** un subagente es un ayudante con su propia conversación. Hace su parte y te devuelve solo el resumen (1:08:20).

**Cómo se hace:**
1. Para algo puntual, pídelo sin preparar nada: «investiga en paralelo los pagos y los avisos con subagentes separados».
2. Si repites el mismo encargo, crea uno fijo: «crea un subagente que revise código, solo lectura». Queda en
   `.claude/agents/<nombre>.md`, o en `~/.claude/agents/` para todos tus proyectos.
3. Dale solo las herramientas que necesita (1:09:03). Con `tools: Read, Grep, Glob` puede revisar, pero no editar.
4. En un mismo mensaje, di qué hace cada uno (1:10:11) y pide respuestas cortas.
5. Si es uno fijo, escribe en su `description` qué sabe hacer. Claude la usa para decidir cuándo pasarle una tarea.

**Qué modelo darle a cada uno:** si no dices nada, usa el mismo que tu conversación. Cámbialo con `model` en su archivo:
- `opus`: escribir código complejo o de varios pasos.
- `sonnet`: tareas más ligeras y bien definidas. Cuesta menos que Opus. En el video lo usan para programar por tareas (1:09:03).
- `haiku`: encargos pequeños y concretos (1:09:27).

Para ver con qué modelo trabaja cada uno, `/tasks`.

**Valores (documentación oficial, diciembre de 2026):**
- Cada subagente gasta por su cuenta y del mismo límite que tú. En el video, 21.000 y 15.000 tokens (1:10:39).
- Para tareas sencillas, `model: haiku` sale más barato.
- Trabajan en segundo plano: puedes seguir mientras tanto.

**Errores comunes:**
- Dar por hecho que sabe de qué hablabas. Empieza de cero, sin tu conversación ni los archivos que Claude ya leyó: ponle en el
  encargo lo que necesita.
- Esperar una respuesta más lista: por defecto es el mismo modelo o uno menor. Ganas tiempo o una mirada nueva, no más inteligencia.
- Poner a dos a editar los mismos archivos. Sepáralos por archivos o pide una copia de trabajo (*worktree*) para cada uno.
- Buscar el asistente de `/agents` que sale en tutoriales antiguos (1:08:41). Ahora solo recuerda que se lo pidas a Claude.
