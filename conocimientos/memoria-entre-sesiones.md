---
title: Memoria entre sesiones de Claude Code, y dónde encaja Obsidian
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- contexto
para_que: No tener que explicar de nuevo en cada sesión lo que ya le contaste a Claude Code.
cuando_usar: Cuando repites correcciones, preferencias o decisiones que Claude Code ya debería conocer.
cuando_no: Cuando es una regla que debe cumplirse siempre (va en un hook) o un dato secreto.
requiere: []
complementa:
- '[[contexto-comun-entre-proyectos]]'
alternativa_a: []
fuentes:
- '[[P2oqfdq0QUc|02:42]]'
- '[[P2oqfdq0QUc|03:05]]'
- '[[P2oqfdq0QUc|03:37]]'
- '[[P2oqfdq0QUc|03:59]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/memory
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** Claude Code ya guarda memoria entre sesiones y la trae activada. Primero aprende a usarla; Obsidian es un añadido para
leerla y ordenarla, no un requisito.

**Cómo se hace:**
1. Pídeselo tal cual: «recuerda que las pruebas necesitan la base de datos local». Lo guarda para la próxima sesión.
2. Escribe `/memory` para ver, corregir o borrar lo guardado, y para activar o desactivar la memoria.
3. Pon las reglas fijas en `CLAUDE.md`: «añade esto a CLAUDE.md».
4. Si quieres verla en Obsidian (03:37), son archivos Markdown normales. Con `autoMemoryDirectory` en
   `.claude/settings.local.json` eliges en qué carpeta se guardan, por ejemplo una dentro de tu bóveda.

**Valores (documentación oficial, diciembre de 2026):**
- Se guarda en `~/.claude/projects/<proyecto>/memory/`: un índice, `MEMORY.md`, y un archivo por tema.
- Al empezar solo se cargan las primeras 200 líneas o 25 KB del índice. Los archivos por tema se leen cuando hacen falta.
- Cada proyecto tiene la suya: lo que aprende en uno no pasa a los demás.

**Errores comunes:**
- Montar un sistema aparte sin saber que ya hay uno.
- Tomarla como una garantía: es contexto, y Claude decide qué vale la pena guardar.
- Guardarla en una carpeta que se publica. La memoria puede tener datos privados.

**Lo que dice el video:** pedirle a Claude Code que instale Obsidian y cree una bóveda como memoria, con un registro diario o por
horas (03:05–03:59). No explica cómo se logra que Claude la lea y la actualice. El paso 4 es una propuesta sin probar.
