---
title: Que el agente busque, evalúe y vuelva a buscar antes de responder
area: ia
tipo: tecnica
tags:
- rag
- agentes
- busqueda
para_que: Que el agente no conteste con lo primero que encuentra cuando consulta tus documentos o tus datos.
cuando_usar: Cuando una sola búsqueda no basta, o la primera suele traer documentos que no vienen al caso.
cuando_no: En preguntas que se resuelven siempre con la misma consulta.
requiere: []
complementa:
- '[[bucle-del-agente]]'
- '[[describir-bien-las-herramientas]]'
- '[[solo-lectura-para-sql-de-un-agente]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-05-agentic-rag-r-c85ea9|§ Defining Agentic Retrieval-Augmented Generation (Agentic RAG)]]'
- '[[web-ai-agents-for-beginners-05-agentic-rag-r-c85ea9|§ Iterative Loops, Tool Integration, and Memory]]'
- '[[web-ai-agents-for-beginners-05-agentic-rag-r-c85ea9|§ Handling Failure Modes and Self-Correction]]'
respaldo: corroborado
contrastado: https://claude.com/blog/building-agents-with-the-claude-agent-sdk
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** el agente reúne información, comprueba si le basta y, si no, busca de otra manera. Solo responde cuando tiene con qué.

**Cómo se hace:**
1. Dale el objetivo y varias formas de buscar: en documentos, en tablas con SQL, en la web o en tus propias API.
2. Tras cada resultado, pídele que decida si basta para responder.
3. Si no basta, que cambie algo: la consulta, la herramienta o el sitio donde busca.
4. Guarda lo que ya probó y qué salió, y pásaselo en cada vuelta. Así no repite lo que falló (§ Iterative Loops, Tool Integration, and Memory).
5. Pon un final: si falla varias veces o el asunto es delicado, que diga que no está seguro y pregunte (§ Handling Failure Modes).

**Por dónde empezar:** Anthropic aconseja la búsqueda en la que el propio agente explora los archivos. La búsqueda por significado se
añade después, si hace falta más velocidad o más variedad de resultados.

**Cómo comprobar lo que trae:** dale reglas claras y, cuando algo no las cumpla, dile cuál falló y por qué.

**Errores comunes:**
- Dar por buena la primera consulta, sobre todo si es SQL escrito por el modelo.
- No poner un límite de vueltas.
