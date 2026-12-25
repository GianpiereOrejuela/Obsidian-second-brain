---
title: Evaluar un agente con casos de respuesta conocida
area: ia
tipo: tecnica
tags:
- evaluacion
- agentes
- pruebas
para_que: Saber si un cambio de instrucciones o de modelo mejora el agente o lo empeora, sin fiarte de tu impresión.
cuando_usar: Antes de poner en marcha un agente, y cada vez que cambies sus instrucciones, sus herramientas o el modelo.
cuando_no: En una prueba de usar y tirar, o si todavía no sabes decir qué es una buena respuesta.
requiere: []
complementa:
- '[[trazas-y-spans-de-un-agente]]'
- '[[calcular-coste-por-tokens]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Offline Evaluation]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Online Evaluation]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Combining the two]]'
- '[[web-ai-agents-for-beginners-10-ai-agents-pro-62f0f7|§ Key Metrics to Track]]'
respaldo: oficial
contrastado: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** reúne casos de los que sabes la respuesta, pásalos con cada cambio y añade a ellos los fallos que veas en el uso real.

**Cómo se hace:**
1. Escribe qué es acertar, de forma concreta y medible.
2. Junta casos parecidos a los de verdad. Incluye los difíciles: datos que faltan, textos muy largos, preguntas ambiguas.
3. Automatiza la nota: comparar con la respuesta esperada, una regla de código o un modelo que haga de juez.
4. Ten un grupo pequeño para probar rápido y otro grande para medir bien (§ Offline Evaluation).
5. Pásalos en cada cambio, antes de publicar.
6. Cuando ya lo use gente, convierte cada fallo nuevo en un caso (§ Combining the two).

**Si un modelo hace de juez:**
- Mejor uno distinto del que escribió la respuesta.
- Dale el criterio por escrito y pídele una salida cerrada: «sí» o «no», o un número.

**Señales de que falla, aunque nadie se queje:** la persona repite la pregunta, la escribe de otra forma o pulsa reintentar
(§ Key Metrics to Track).

**Errores comunes:**
- Cuidar mucho unos pocos casos. Rinden más muchos, aunque la nota automática sea menos fina.
- No renovar los casos: la nota sigue alta y el uso real ya es otro.
