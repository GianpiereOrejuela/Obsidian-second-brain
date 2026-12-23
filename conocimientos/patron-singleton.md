---
title: 'Singleton: una sola instancia, pero sin acceso global'
area: programacion
tipo: advertencia
tags:
- patrones-de-diseno
- creacional
- inyeccion-de-dependencias
para_que: Compartir un recurso único, como la conexión a una base de datos, sin complicar las pruebas ni esconder dependencias.
cuando_usar: Cuando algo es caro de crear o tiene que compartirse en toda la aplicación.
cuando_no: Cuando solo lo quieres para poder pedirlo desde cualquier parte del código.
requiere: []
complementa:
- '[[patron-factory-method]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|10:52]]'
- '[[rqOaZf4xMlI|11:15]]'
- '[[rqOaZf4xMlI|11:37]]'
- '[[rqOaZf4xMlI|12:02]]'
- '[[rqOaZf4xMlI|12:27]]'
- '[[rqOaZf4xMlI|12:50]]'
respaldo: oficial
contrastado: https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** tener una sola instancia está bien; el peligro es poder pedirla desde cualquier sitio (10:52-11:15).

**Qué sale mal con la versión clásica:**
- Cuesta probar el código: no puedes darle otra base de datos sin trucos (11:37).
- Las dependencias quedan ocultas, porque no entran por el constructor (11:37-12:02).
- Con varios hilos hay que protegerla para que no se cree más de una vez.

**Cómo se usa hoy:**
1. Crea la instancia una vez, fuera, y pásala a quien la necesite (12:27).
2. Mejor con inyección de dependencias (12:27-12:50): la registras como única y el framework la entrega. En .NET, con `AddSingleton`.
3. En Spring es lo que ocurre por defecto: una instancia por contenedor, no una clase que se controla a sí misma.

**Ojo, no aconsejan lo mismo:** Spring la recomienda para lo que no guarda estado; .NET pide evitarla justo en ese caso.

**Errores comunes:**
- Que una instancia única guarde un servicio de vida más corta: lo retiene mucho más de lo previsto.
