---
title: Convertir instrucciones repetidas en una skill
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- skills
para_que: Escribir un procedimiento una vez y lanzarlo con una orden, sin volver a explicarlo.
cuando_usar: Cuando pegas en el chat las mismas instrucciones, una lista de control o un proceso de varios pasos.
cuando_no: Cuando es un dato o una regla corta que vale siempre (va en CLAUDE.md) o algo que harás una sola vez.
requiere: []
complementa:
- '[[cuidar-el-contexto-de-la-sesion]]'
- '[[contexto-comun-entre-proyectos]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|58:56]]'
- '[[Bf7hfpItrDk|1:00:10]]'
- '[[Bf7hfpItrDk|1:00:59]]'
- '[[Bf7hfpItrDk|1:02:13]]'
- '[[Bf7hfpItrDk|1:05:16]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/skills
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** una skill es una carpeta con un archivo de pasos. Claude solo ve su descripción hasta que la necesita, así que casi no
ocupa contexto (1:02:13).

**Cómo se hace:**
1. Crea `.claude/skills/<nombre>/SKILL.md` en el proyecto (1:00:10), o en `~/.claude/skills/` para usarla en todos.
2. Arriba, entre dos líneas `---`, escribe `description`: qué hace y cuándo usarla. Claude decide con esa frase.
3. Debajo, los pasos y los límites. En el video: compilar, leer los errores, corregir y repetir, sin tocar las reglas del
   revisor de código (1:00:59).
4. Llámala con `/<nombre>`, o pide algo que encaje con su descripción.

**Valores (documentación oficial, diciembre de 2026):**
- `SKILL.md`, menos de 500 líneas. Lo largo va en otros archivos de la misma carpeta, que se leen si hacen falta.
- De la descripción se ven como máximo 1.536 caracteres: lo importante, primero.
- No hace falta reiniciar. Si no aparece, `/reload-skills`.

**Errores comunes:**
- Dejar que Claude lance sola una skill que publica, envía o borra. Ponle `disable-model-invocation: true` y solo la lanzas tú.
- Una descripción vaga: no se activa cuando toca, o se activa cuando no.
- Instalar una skill ajena sin leerla (1:04:27). Puede darse permisos a sí misma con `allowed-tools`.
