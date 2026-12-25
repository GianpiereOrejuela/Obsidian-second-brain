---
title: Firmar un recibo de cada acción del agente
area: ia
tipo: tecnica
tags:
- auditoria
- seguridad
- agentes
para_que: Que otra persona pueda comprobar con qué clave se firmó el registro de tu agente y que nadie lo ha cambiado.
cuando_usar: Cuando un tercero, como un cliente o un auditor, debe revisar las acciones del agente sin fiarse de tus registros.
cuando_no: Si el registro es solo para ti, basta con guardar trazas.
requiere: []
complementa:
- '[[trazas-y-spans-de-un-agente]]'
- '[[aprobacion-antes-de-ejecutar-herramientas]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ What is a Cryptographic Receipt?]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Producing a Receipt in Python]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Verifying a Receipt and Detecting Tampering]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Chaining Receipts for Multi-Step Agents]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ What Receipts Prove (and What They Do Not)]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Production Checklist]]'
- '[[web-ai-agents-for-beginners-18-securing-ai-a-9cc61e|§ Knowledge Check]]'
respaldo: corroborado
contrastado: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** un registro normal lo puede editar cualquiera con acceso al archivo. Si cada acción deja un recibo firmado y enlazado con
el anterior, un cambio se nota.

**Cómo se hace:**
1. Por cada llamada a una herramienta, crea un JSON con el agente, la herramienta, la fecha, un número de orden y el hash del recibo anterior.
2. No metas los datos: pon el hash de los argumentos y del resultado, y guarda el contenido aparte (§ Knowledge Check).
3. Pasa el JSON a su forma única (JCS, RFC 8785). Sin eso, dos programas escriben el mismo contenido con bytes distintos y la firma no
   coincide. En Python lo hace el paquete `jcs`.
4. Firma esos bytes con una clave Ed25519.

**No es una idea solo de agentes:** si activas la validación en AWS CloudTrail, cada hora firma un resumen con los hashes de sus
registros, y cada resumen incluye la firma del anterior.

**Al comprobarlo:**
- Usa una clave pública que tengas de antes, nunca la que viene en el recibo: quien lo falsifica puede poner la suya.
- Revisa también cada enlace con el anterior. Así se ve si falta un recibo del medio.
- Guarda aparte el último hash. Sin él no se nota que falten los del final (§ What is a Cryptographic Receipt?).

**En producción** (§ Production Checklist): la clave privada va en un almacén de claves, nunca en el código, y los recibos, donde no
se puedan reescribir.

**Lo que no prueba** (§ What Receipts Prove): que la acción fuera correcta, que llegara a hacerse ni quién la autorizó. Solo dice qué
clave firmó y que el contenido no ha cambiado.
