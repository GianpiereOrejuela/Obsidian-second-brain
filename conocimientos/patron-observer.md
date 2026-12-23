---
title: 'Observer: avisar a varios interesados cuando algo cambia'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- comportamiento
para_que: Que un objeto avise de sus cambios a otros y cada uno reaccione a su manera.
cuando_usar: Cuando un cambio en un sitio, como un pedido o un botón, debe provocar acciones en otros, y la lista de interesados puede variar.
cuando_no: Cuando importa el orden en que se enteran, o quien recibe necesita marcar su propio ritmo.
requiere: []
complementa: []
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|04:41]]'
- '[[rqOaZf4xMlI|05:05]]'
- '[[rqOaZf4xMlI|05:36]]'
respaldo: oficial
contrastado: https://learn.microsoft.com/en-us/dotnet/standard/events/observer-design-pattern
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** quien cambia guarda una lista de interesados y los avisa (05:05).

**Cómo se hace** (05:05-05:36):
1. Quien avisa deja que los demás se suscriban y guarda la lista.
2. Todos los suscriptores cumplen la misma interfaz para recibir el aviso.
3. Cuando ocurre algo, recorre la lista y avisa a cada uno.
4. Dales también una forma de darse de baja.

**Cómo se usa hoy:**
- En interfaces: Angular trabaja con observables (04:41).
- En .NET, para avisos sencillos dentro de una aplicación, la documentación prefiere los eventos del lenguaje.
- Entre sistemas separados se usa publicar y suscribirse: un intermediario reparte los mensajes, y quien los envía no sabe quién los recibe.

**Errores comunes:**
- Contar con un orden: no está definido cuál de los suscriptores se entera primero.
