---
title: Avisos y reglas automáticas con hooks
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- hooks
para_que: Que algo ocurra siempre en un momento dado, como avisarte cuando Claude te espera, sin depender de que se acuerde.
cuando_usar: Para avisos, dar formato tras cada edición o bloquear cambios en archivos protegidos.
cuando_no: Cuando basta con que Claude lo tenga en cuenta. Para eso va una instrucción en CLAUDE.md o una skill.
requiere: []
complementa:
- '[[crear-una-skill]]'
- '[[memoria-entre-sesiones]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|28:39]]'
- '[[Bf7hfpItrDk|29:30]]'
- '[[Bf7hfpItrDk|31:08]]'
- '[[Bf7hfpItrDk|33:22]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/hooks-guide
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** un hook es un comando tuyo que Claude Code ejecuta en un momento fijo (28:39). Una instrucción se puede olvidar; un hook
no.

**Cómo se hace:**
1. Pídeselo a Claude: «crea un hook que me avise cuando me necesites». O edita tú `~/.claude/settings.json`:

```json
{
  "hooks": {
    "Notification": [
      { "matcher": "", "hooks": [
        { "type": "command", "command": "notify-send 'Claude Code' 'Te necesita'" }
      ] }
    ]
  }
}
```

2. Prueba antes el comando suelto en la terminal. `notify-send` es de Linux (31:08); en Mac y Windows cambia.
3. Comprueba con `/hooks` que aparece en la lista. Solo muestra: para cambiarlo se edita el archivo.

**Momentos más útiles (documentación oficial, diciembre de 2026):**
- `Notification`: Claude espera tu permiso o tu respuesta. `Stop`: terminó de responder.
- `PreToolUse`: antes de usar una herramienta. Si el comando sale con código 2, la bloquea.
- `PostToolUse`: después de usarla. Sirve para dar formato, pero ya no puede deshacer nada.

**Dónde se guarda:** `~/.claude/settings.json` vale para todos tus proyectos; `.claude/settings.json`, para uno y se comparte.

**Errores comunes:**
- Sustituir el bloque `hooks` que ya tenías. Añade el evento nuevo dentro.
- Bloquear con código 1: la acción sigue adelante. Es el 2.
- Copiar un hook ajeno sin leerlo: se ejecuta con todos tus permisos de usuario.
