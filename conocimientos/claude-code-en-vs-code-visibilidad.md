---
title: Usar Claude Code dentro de VS Code para ver los archivos del proyecto
area: ia
tipo: herramienta
tags:
- claude-code
- anthropic
- vscode
para_que: Conversar con Claude Code y, a la vez, ver los archivos y el estado del proyecto.
cuando_usar: Al desarrollar con Claude Code webs, agentes, automatizaciones u otras aplicaciones.
cuando_no: Cuando trabajas en un servidor sin escritorio o la terminal con tu editor de siempre ya te basta.
requiere: []
complementa: []
alternativa_a: []
fuentes:
- '[[P2oqfdq0QUc|04:44]]'
- '[[P2oqfdq0QUc|05:57]]'
- '[[P2oqfdq0QUc|06:23]]'
- '[[P2oqfdq0QUc|06:53]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/vs-code
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** el chat de Claude Code queda al lado de tus archivos, y ves lo que cambia mientras conversas.

**Cómo se hace:**
1. Instala VS Code, gratis (07:17). Hay versión para Windows, Mac y Linux.
2. En extensiones, busca «Claude Code» e instala la oficial, de Anthropic (05:35).
3. Desde Archivo, abre la carpeta del proyecto (05:57).
4. Abre un archivo, pulsa el icono de Claude arriba a la derecha e inicia sesión.
5. Habla con Claude mientras revisas los archivos en el panel izquierdo (06:23).

**Valores (documentación oficial, diciembre de 2026):**
- VS Code 1.94.0 o posterior. También funciona en Cursor.
- Plan de pago de Claude, o una cuenta de Claude Console si pagas por uso.
- Claude ve el archivo que tienes abierto y el texto que seleccionas.

**Error común:** esperar que pida permiso antes de cada cambio. Desde la versión 2.1.283 las conversaciones suelen empezar en
modo automático. Para aprobar cada edición, cambia a modo Manual.

**Comparación:**
- App de escritorio: el autor dice que solo queda un chat (04:44–05:19). La documentación actual lo desmiente: tiene paneles de
  cambios, terminal y editor de archivos. También sirve.
- Terminal: según el autor, se pierde mucha visibilidad (06:53).
