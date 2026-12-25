---
title: Saber cuánto cuesta un agente y gastar menos
area: ia
tipo: tecnica
tags:
- costes
- agentes
- tokens
para_que: Conocer el coste real de cada tarea de tu agente y bajarlo sin perder calidad.
cuando_usar: Cuando tu agente o automatización llama a un modelo por API y pagas por tokens.
cuando_no: Si pagas una cuota fija por usar el modelo, en vez de pagar por tokens.
requiere: []
complementa:
- '[[trazas-y-spans-de-un-agente]]'
alternativa_a: []
fuentes:
- '[[2B9QTg_-nyc|35:31]]'
- '[[2B9QTg_-nyc|35:59]]'
- '[[2B9QTg_-nyc|36:23]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Key Metrics to Track]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Managing Costs]]'
respaldo: oficial
contrastado: https://platform.claude.com/docs/en/about-claude/pricing
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** cada respuesta de la API dice cuántos tokens gastó. Multiplícalos por el precio del modelo y súmalos por tarea.

**Cómo se calcula:**
1. Guarda una tabla de precios por modelo.
2. Lee de cada respuesta los tokens de entrada, de salida y de caché. Cada tipo tiene su precio.
3. Suma todas las llamadas de la misma tarea, y las API de pago que use (§ Key Metrics to Track).

Ejemplo con Claude Opus 5.6, en diciembre de 2026: 50.000 tokens de entrada a 4 $ el millón y 15.000 de salida a 20 $ son 0,50 $.

**Cómo bajarlo:**
- Manda lo sencillo, como clasificar o extraer datos, a un modelo pequeño. Compáralo antes con tus pruebas (§ Managing Costs).
- Guarda en la caché de la API lo que se repite, como las instrucciones. En Claude, leerlo de ahí cuesta como mucho el 10 % de la
  entrada normal; escribirlo cuesta algo más que la entrada normal.
- Lo que no corre prisa, por lotes: en la API de Claude vale la mitad.
- Si te preguntan siempre lo mismo, responde con una respuesta guardada, sin llamar al agente (§ Managing Costs).

**Errores comunes:**
- No actualizar la tabla: los precios cambian (36:23).
- Contar solo los mensajes. Las definiciones de las herramientas y sus resultados también se pagan como entrada.
- No vigilar las subidas bruscas. Pueden ser un fallo que repite llamadas (§ Key Metrics to Track).
