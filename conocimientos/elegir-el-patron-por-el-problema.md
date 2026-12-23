---
title: Elegir el patrón por el problema, no al revés
area: programacion
tipo: practica
tags:
- patrones-de-diseno
- sobreingenieria
para_que: Usar un patrón solo cuando resuelve algo, y no llenar el código de piezas que nadie necesita.
cuando_usar: Antes de añadir un patrón a un proyecto, o al revisar código de un agente que trae más capas de las que pide el problema.
cuando_no: Cuando el proyecto ya usa un patrón y funciona; no hace falta quitarlo por principio.
requiere: []
complementa:
- '[[patron-strategy]]'
- '[[patron-factory-method]]'
- '[[patron-singleton]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|13:14]]'
- '[[rqOaZf4xMlI|13:42]]'
- '[[rqOaZf4xMlI|14:04]]'
respaldo: corroborado
contrastado: https://refactoring.guru/design-patterns/criticism
aprobado: 2026-12-23
revisar: 2027-06-23
---

**Idea:** primero el problema concreto y después, si hace falta, el patrón (14:04). Muchas veces basta con código más simple.

**Cómo se hace:**
1. Escribe el problema en una frase (13:42). Si no te sale, todavía no necesitas un patrón.
2. Mira si lo resuelve una función que recibe otra función (13:42). En la mayoría de los lenguajes actuales, Strategy cabe en una
   función anónima.
3. Si trabajas con objetos y no basta, busca el patrón que encaja (13:42).
4. Adáptalo a tu proyecto. No hay que copiarlo al pie de la letra.

**Por qué:** los patrones clásicos se pensaron cuando casi todo se programaba con objetos. Hoy la mayoría de los lenguajes mezcla
varias formas de programar (13:14).

**Para pedírselo a un agente:** «Dime qué problema resuelve cada patrón que propongas y cómo quedaría sin él. Si sin él queda claro, no
lo uses».

**Errores comunes:**
- Aprender los patrones y querer usarlos en todas partes, también donde bastaba algo más sencillo.
- Añadir uno por si acaso.
