---
title: 'Inyección de dependencias: recibir lo que necesitas, no crearlo dentro'
area: programacion
tipo: tecnica
tags:
- inyeccion-de-dependencias
- patrones-de-diseno
- pruebas
para_que: Poder cambiar una pieza, como la base de datos, y probar cada clase por separado sin tocar su código.
cuando_usar: Cuando una clase usa algo que podrías querer cambiar o sustituir en las pruebas, como una base de datos o una API.
cuando_no: Cuando es un detalle interno que nunca vas a cambiar ni a simular; pasarlo desde fuera solo añade ruido.
requiere: []
complementa:
- '[[patron-singleton]]'
- '[[patron-factory-method]]'
- '[[patron-strategy]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|11:37]]'
- '[[rqOaZf4xMlI|12:27]]'
- '[[rqOaZf4xMlI|12:50]]'
respaldo: oficial
contrastado: https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection
aprobado: 2026-12-23
revisar: 2027-06-23
---

**Idea:** la clase no crea lo que necesita. Se lo entregan desde fuera (12:27).

**Cómo se hace:**
1. Pide en el constructor lo que la clase necesita siempre (11:37).
2. Deja los métodos *setter* para lo opcional.
3. Pide una interfaz, no una clase concreta. Así puedes entregar otra sin cambiar a quien la usa.
4. Crea los objetos al arrancar el programa y pásalos hacia abajo (12:27).
5. Cuando pasarlos a mano canse, usa el sistema del framework: registras cada pieza una vez y él la entrega. Lo traen .NET, Spring
   y Angular; el video pone Angular como buen ejemplo (12:50).

**Qué ganas:**
- En las pruebas entregas una versión falsa en lugar de la base de datos real.
- Al leer el constructor ves de qué depende la clase.

**Errores comunes:**
- Crear la dependencia dentro con `new`, o pedirla a un acceso global (11:37): para cambiarla hay que tocar la clase.
- Un constructor con muchos parámetros. Suele decir que la clase hace demasiado: divídela.
