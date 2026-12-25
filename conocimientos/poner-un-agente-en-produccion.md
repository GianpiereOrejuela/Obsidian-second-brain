---
title: Preparar un agente para que aguante el uso real
area: ia
tipo: practica
tags:
- produccion
- agentes
- despliegue
para_que: Que tu agente no pierda conversaciones, no se caiga con carga y no se publique roto.
cuando_usar: Cuando pasas un agente que funciona en tu equipo a un servicio que usa más gente.
cuando_no: En un agente que usas solo tú y lanzas a mano.
requiere:
- '[[evaluar-un-agente]]'
complementa:
- '[[trazas-y-spans-de-un-agente]]'
- '[[calcular-coste-por-tokens]]'
- '[[solo-lectura-para-sql-de-un-agente]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-16-deploying-sca-7e2e9d|§ From Prototype to Production: What Actually Changes]]'
- '[[web-ai-agents-for-beginners-16-deploying-sca-7e2e9d|§ Scaling Strategies]]'
- '[[web-ai-agents-for-beginners-16-deploying-sca-7e2e9d|§ Enterprise Deployment Considerations]]'
- '[[web-ai-agents-for-beginners-16-deploying-sca-7e2e9d|§ Walkthrough]]'
- '[[web-ai-agents-for-beginners-16-deploying-sca-7e2e9d|§ Validating a Deployed Agent with Smoke Tests]]'
respaldo: oficial
contrastado: https://platform.claude.com/docs/en/api/errors
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** un prototipo guarda todo en memoria, usa tu cuenta y tú ves los errores en pantalla. En producción nada de eso vale.

**Cómo se hace:**
1. **Guarda las conversaciones fuera del programa**, en una base de datos. Así no se pierden al reiniciar y puedes tener varias
   copias atendiendo a la vez.
2. **Limita cuántas llamadas haces a la vez** al proveedor del modelo.
3. **Reintenta con cabeza.** En la API de Claude, si la respuesta trae `retry-after`, espera ese tiempo; si no, espera cada vez más
   y pon un máximo de intentos.
4. **Ten una respuesta para cuando no se pueda.** «Tu petición está en cola» es mejor que un error (§ Scaling Strategies).
5. **Dale una identidad propia**, con los permisos justos, y no tu usuario (§ Enterprise Deployment Considerations).

**Antes y después de publicar:**
- Antes, pasa tus casos de prueba y no publiques si no llegan al mínimo. En el ejemplo de la lección es 0,8 (§ Walkthrough).
- Después, manda unas pocas preguntas a la dirección real y comprueba las respuestas (§ Validating a Deployed Agent).

**Errores comunes:**
- Creer que funciona porque el despliegue acabó en verde. Puede faltar una dependencia o haber caducado una conexión.
- Reintentar siempre. Si llegaste a tu tope de gasto mensual, la API sigue fallando hasta que se renueve.
