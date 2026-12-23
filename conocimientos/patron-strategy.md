---
title: 'Strategy: cambiar cómo se hace algo sin llenar el código de condiciones'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- comportamiento
para_que: Que una misma acción tenga varias formas de hacerse y puedas cambiar de una a otra sin tocar el resto.
cuando_usar: Cuando un condicional enorme elige entre variantes del mismo algoritmo, o hay que cambiarlas mientras el programa corre.
cuando_no: Cuando solo hay un par de variantes y casi nunca cambian.
requiere: []
complementa: []
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|02:57]]'
- '[[rqOaZf4xMlI|03:19]]'
- '[[rqOaZf4xMlI|03:45]]'
- '[[rqOaZf4xMlI|04:08]]'
- '[[rqOaZf4xMlI|13:14]]'
- '[[rqOaZf4xMlI|13:42]]'
respaldo: oficial
contrastado: https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** el objeto no hace la acción él mismo; se la encarga a una pieza que se puede cambiar por otra (02:57, 04:08).

**Cómo se hace:**
1. Define qué sabe hacer la pieza. En el video, un arma que ataca (03:19).
2. Escribe una versión por variante: espada y lanza (03:45).
3. El objeto guarda la que le toque y le pasa el trabajo (03:45-04:08).

**Cómo se usa hoy:**
- Con funciones. Si el lenguaje permite pasarlas como parámetro, no hacen falta clases (04:08, 13:14).
- En Java, `Collections.sort` ordena según el `Comparator` que le pases, que puede ser una lambda.

**Errores comunes:**
- Montar la jerarquía de clases sin mirar antes si basta una función (13:42).
- Ocultar en qué se diferencian las variantes: quien elige una tiene que saberlo.
