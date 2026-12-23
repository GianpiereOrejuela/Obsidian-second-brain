---
title: 'Builder: construir un objeto complejo paso a paso'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- creacional
para_que: Crear objetos con muchas opciones de forma legible, sin un constructor enorme.
cuando_usar: Cuando un constructor acumula muchos parámetros, sobre todo opcionales, y al leerlo no se sabe qué es cada uno.
cuando_no: Cuando el objeto tiene pocos datos, porque son clases de más que mantener.
requiere: []
complementa:
- '[[patron-factory-method]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|09:03]]'
- '[[rqOaZf4xMlI|09:23]]'
- '[[rqOaZf4xMlI|09:44]]'
respaldo: oficial
contrastado: https://docs.oracle.com/en/java/javase/21/docs/api/java.net.http/java/net/http/HttpRequest.html
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** otro objeto, el builder, reúne los datos por partes y al final entrega el objeto terminado (09:23).

**Cómo se hace** (09:23-09:44):
1. Crea el builder con una función por cada dato u opción.
2. Haz que cada función devuelva el propio builder, para llamarlas en cadena.
3. Termina con una función como `build`, que entrega el objeto.

**Cómo se usa hoy:**
- En Java, una petición web se crea así: `HttpRequest.newBuilder().uri(...).build()`.
- En .NET, una aplicación web empieza con `WebApplication.CreateBuilder(args)` y termina de armarse con `builder.Build()`.
- Python permite nombrar los argumentos al llamar a una función. Ahí muchas veces basta con eso.

**Errores comunes:**
- Seguir sumando parámetros al constructor: con 10 o 20, entre `true`, `false` y arrays vacíos, no se entiende sin revisarlos uno a uno (09:03).
