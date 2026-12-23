---
title: 'Decorator: añadir comportamiento envolviendo el código, sin tocarlo'
area: programacion
tipo: tecnica
tags:
- patrones-de-diseno
- estructural
para_que: Sumar registros, permisos o caché a una función o una clase sin cambiar su código.
cuando_usar: Cuando quieres añadir lo mismo a varias funciones, como comprobar el permiso en cada ruta de una API.
cuando_no: Cuando harían falta muchas capas. Cuesta quitar una de en medio, y el orden puede cambiar el resultado.
requiere: []
complementa:
- '[[patron-strategy]]'
alternativa_a: []
fuentes:
- '[[rqOaZf4xMlI|06:24]]'
- '[[rqOaZf4xMlI|06:48]]'
- '[[rqOaZf4xMlI|07:14]]'
respaldo: oficial
contrastado: https://flask.palletsprojects.com/en/stable/patterns/viewdecorators/
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** una envoltura hace el trabajo extra alrededor del código original, que no cambia (06:48).

**Cómo se hace** (06:48):
1. Parte de lo que ya tienes: una clase que lanza consultas a una base de datos.
2. Envuélvela con otra que registre algo antes y después de cada consulta.
3. El resto del código llama a la envoltura.

**Cómo se usa hoy:**
- En Flask, `@login_required` encima de una ruta envía a la página de acceso a quien no ha iniciado sesión. Ese decorador lo escribes tú; la documentación trae el código.
- También en Flask, `@app.route` va siempre como el decorador más externo.
- En TypeScript, los decoradores estándar llegaron con la versión 5.0; los antiguos piden la opción `experimentalDecorators`.

**Errores comunes:**
- En Python, olvidar `functools.wraps`: la función envuelta pierde la información de la original.
