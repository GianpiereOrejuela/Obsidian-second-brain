---
title: Proteger un agente de quien quiera usarlo en tu contra
area: ia
tipo: practica
tags:
- seguridad
- agentes
- inyeccion-de-instrucciones
para_que: Que un texto malicioso, un dato manipulado o un abuso no conviertan a tu agente en una puerta de entrada.
cuando_usar: Cuando tu agente lee cosas que no escribiste tú, o puede actuar en sistemas con datos que importan.
cuando_no: En un agente sin herramientas ni datos delicados, que solo habla contigo.
requiere: []
complementa:
- '[[aprobacion-antes-de-ejecutar-herramientas]]'
- '[[solo-lectura-para-sql-de-un-agente]]'
- '[[conectar-servicios-con-mcp]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-06-building-trus-0dabe1|§ Access to Critical Systems]]'
- '[[web-ai-agents-for-beginners-06-building-trus-0dabe1|§ Resource and Service Overloading]]'
- '[[web-ai-agents-for-beginners-06-building-trus-0dabe1|§ Knowledge Base Poisoning]]'
- '[[web-ai-agents-for-beginners-06-building-trus-0dabe1|§ Cascading Errors]]'
respaldo: corroborado
contrastado: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** lo que el agente lee de fuera puede traer órdenes escondidas. Limita también lo que puede hacer si se las cree.

**Qué limitar:**
- **Herramientas:** las mínimas para su tarea, y cada una con el permiso justo. Separa leer de escribir.
- **Sistemas:** conéctalo solo a los que necesita, siempre con autenticación (§ Access to Critical Systems).
- **Gasto:** pon un tope de tokens, de dinero, de reintentos y de herramientas encadenadas.
- **Peticiones:** pon un máximo a las que hace a cada servicio, y no solo a las que recibe (§ Resource and Service Overloading).
- **Entorno:** ejecútalo aislado, por ejemplo en un contenedor, para que un fallo no pase a lo demás (§ Cascading Errors).

**Qué no creerse:**
- Trata como no fiable todo lo de fuera: mensajes, documentos, correos y respuestas de otras API.
- Separa con marcas claras tus instrucciones de esos datos.
- Revisa cada cierto tiempo los datos que consulta y quién puede cambiarlos (§ Knowledge Base Poisoning).
- Valida lo que se guarda en su memoria, y no la compartas entre personas.

**Qué vigilar:** registra cada decisión, cada herramienta usada y su resultado, y avisa si hace algo raro.

**Error común:** confiar la seguridad a las instrucciones del modelo. Un límite en tu código o en los permisos no se deja convencer.
