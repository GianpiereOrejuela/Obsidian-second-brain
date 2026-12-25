---
title: Pedir aprobación antes de que el agente ejecute algo
area: ia
tipo: practica
tags:
- agentes
- seguridad
- herramientas
para_que: Que un agente no pague, borre ni envíe nada sin que lo autorices.
cuando_usar: Cuando un agente o una automatización puede hacer algo caro, delicado o que no se deshace.
cuando_no: En lo que solo lee. Si preguntas por todo, acabas diciendo que sí sin mirar.
requiere: []
complementa:
- '[[bucle-del-agente]]'
- '[[avisos-y-reglas-con-hooks]]'
alternativa_a: []
fuentes:
- '[[2B9QTg_-nyc|22:52]]'
- '[[2B9QTg_-nyc|23:19]]'
- '[[2B9QTg_-nyc|24:12]]'
- '[[2B9QTg_-nyc|24:47]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Binding an Approver''s Signature to the Exact Action]]'
respaldo: corroborado
contrastado: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** el modelo pide y tu código ejecuta, así que el control va justo en medio: antes de cada ejecución.

**Cómo se hace:**
1. En la función que ejecuta las herramientas, para y enseña qué se va a hacer.
2. Con un sí, se ejecuta.
3. Con un no, no se hace nada y se le dice al modelo que la persona no lo permitió.
4. Pide aprobación explícita para lo de mucho impacto o irreversible, y ajusta la libertad del agente al riesgo de cada acción.

**Si la aprobación llega más tarde o por otro canal:**
- Átala a la acción exacta: quién, qué herramienta, sobre qué, con qué datos y hasta cuándo vale.
- Gástala una sola vez. Quien ejecuta apunta que ya se usó, en un registro que no se pierda (§ Binding an Approver's Signature).
- Distingue tres resultados: salió bien, falló o no se sabe.

**Errores comunes:**
- Repetir un pago cuando no sabes si el primero llegó a hacerse. Compruébalo antes.
- Tomar el sí de la persona como prueba de que la acción se hizo.
