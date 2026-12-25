---
title: Conectar Claude Code a otros servicios con MCP
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- mcp
para_que: Que el agente lea y cambie datos de tus servicios, como Notion o una base de datos, sin copiarlos tú a mano.
cuando_usar: Cuando repites a mano, en otro servicio, un trabajo que el agente podría hacer por ti.
cuando_no: Cuando no sabes quién mantiene el servidor, o ya tienes otra forma de hacerlo que no ocupa contexto.
requiere: []
complementa:
- '[[cuidar-el-contexto-de-la-sesion]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|35:21]]'
- '[[Bf7hfpItrDk|37:41]]'
- '[[Bf7hfpItrDk|38:25]]'
- '[[Bf7hfpItrDk|40:20]]'
- '[[Bf7hfpItrDk|49:54]]'
- '[[Bf7hfpItrDk|52:13]]'
- '[[web-ai-agents-for-beginners-04-tool-use-read-c99d28|§ Tools from an MCP server]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/mcp-quickstart
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** un servidor MCP le da a Claude Code herramientas de otro servicio. Lo añades con un comando y decides en qué proyectos vale.

**Cómo se hace:**
1. En la terminal, fuera de Claude y dentro de la carpeta del proyecto (37:41), añade el servidor:
   `claude mcp add --transport http <nombre> <url>`.
2. Mira el estado con `claude mcp list`. Debe decir «Connected».
3. Si dice que falta autenticación, abre Claude, escribe `/mcp`, elige el servidor y entra desde el navegador (38:25).
4. Pide la tarea. En el video, crear en Notion las tareas que le faltaban a un proyecto (40:20).

**Dónde queda (documentación oficial, diciembre de 2026):**
- Sin decir nada, solo para ti y solo en ese proyecto.
- Con `--scope user`, solo para ti, en todos tus proyectos.
- Con `--scope project`, en `.mcp.json`, para quien clone el proyecto.

**Antes de instalar uno de terceros:**
- Usa servidores de proveedores en los que confíes, o escribe el tuyo.
- Anthropic revisa los conectores de su directorio antes de incluirlos, pero no audita la seguridad de ningún servidor.
- Mira las estrellas y los comentarios del proyecto (49:54). Es una pista, no una garantía.
- Lo que el modelo le pregunta viaja hasta ese servidor (§ Tools from an MCP server). No lo uses con datos que no deban salir.

**Errores comunes:**
- Añadirlo desde otra carpeta: luego no aparece en tu proyecto (37:41).
- Compartir las claves que piden algunos servidores (52:13).
- Dejar conectados los que no usas: cada uno ocupa contexto en todas las sesiones.
