---
title: 'Factory Method: crear objetos sin atar el código a una clase concreta'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- creacional
- inyeccion-de-dependencias
para_que: Que el código que usa un objeto no tenga que saber qué clase concreta se crea ni cómo se construye.
cuando_usar: Cuando no sabes de antemano qué tipo exacto de objeto hará falta, o quieres añadir tipos nuevos sin tocar el código que los usa.
cuando_no: Cuando no tienes ese problema. Puede llenar el código de subclases y complicarlo.
requiere: []
complementa:
- '[[patron-strategy]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|00:52]]'
- '[[rqOaZf4xMlI|01:18]]'
- '[[rqOaZf4xMlI|01:41]]'
- '[[rqOaZf4xMlI|02:05]]'
- '[[rqOaZf4xMlI|14:04]]'
respaldo: oficial
contrastado: https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** crear el objeto es trabajo de una fábrica; el resto del código solo conoce la interfaz (00:52, 02:05).

**Cómo se hace** (01:41-02:05):
1. Define una fábrica abstracta con una función que crea el objeto, por ejemplo un vehículo.
2. Escribe una fábrica concreta por tipo: coches, motos y camiones.
3. El código que lo usa se lo pide a la fábrica y no hace `new` de una clase concreta (01:18).

**Cómo se usa hoy:**
- Con inyección de dependencias, el framework crea los objetos por ti: registras la interfaz con su implementación y la recibes en el constructor. Para cambiarla, basta
  cambiar el registro.
- En .NET, `IHttpClientFactory` crea los `HttpClient` ya configurados.

**Errores comunes:**
- Aplicarlo sin tener el problema que resuelve: es sobreingeniería (14:04).
