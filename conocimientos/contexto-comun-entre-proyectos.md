---
title: Compartir contexto entre proyectos con una carpeta común
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- contexto
para_que: Que Claude Code conozca tus reglas y tus otros proyectos sin explicárselo en cada uno.
cuando_usar: Cuando tienes varios proyectos en tu equipo y repites en cada uno las mismas explicaciones.
cuando_no: Cuando los proyectos son de clientes distintos o su información no debe mezclarse.
requiere: []
complementa:
- '[[claude-code-en-vs-code-visibilidad]]'
alternativa_a: []
fuentes:
- '[[P2oqfdq0QUc|00:47]]'
- '[[P2oqfdq0QUc|01:11]]'
- '[[P2oqfdq0QUc|01:41]]'
- '[[P2oqfdq0QUc|02:30]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/memory
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** pon tus proyectos dentro de una misma carpeta y escribe en ella un `CLAUDE.md` con lo que vale para todos. Al abrir
cualquiera de ellos, Claude Code lee también ese archivo.

**Cómo se hace:**
1. Crea una carpeta general y mete dentro tus proyectos (01:41). El autor la llama «Universo».
2. Escribe en ella un `CLAUDE.md`: quién eres, cómo trabajas y una línea por proyecto con qué es y dónde está.
3. Deja en el `CLAUDE.md` de cada proyecto solo lo suyo.
4. Abre Claude Code dentro de un proyecto y comprueba con `/context all` que cargó los dos archivos.

**Valores (documentación oficial, diciembre de 2026):**
- Carga el `CLAUDE.md` de la carpeta actual y los de las carpetas de arriba, salvo la raíz del disco. El más cercano se lee al final.
- Menos de 200 líneas por archivo: si es más largo, gasta contexto y se sigue peor.
- Lo que valga para todos los proyectos de tu ordenador, sin mover carpetas: `~/.claude/CLAUDE.md`.

**Errores comunes:**
- Creer que la carpeta basta. Sin el `CLAUDE.md` común, los proyectos siguen aislados.
- Esperar que lea los archivos de los otros proyectos. Para eso hay que darle acceso: `claude --add-dir <carpeta>`.
- Contar con que se hereden los permisos: `.claude/settings.json` no se hereda de las carpetas de arriba.

**Lo que dice el video:** llama «arnés» a un sistema que reparte la información entre proyectos (01:11) y se monta con un prompt
que no enseña (02:07). Esta nota usa en su lugar lo que Claude Code ya trae.
