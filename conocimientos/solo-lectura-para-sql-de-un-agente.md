---
title: Dar solo lectura al agente que escribe SQL
area: programacion
tipo: tecnica
tags:
- bases-de-datos
- seguridad
- agentes
- postgresql
para_que: Que una consulta escrita por el modelo no pueda borrar ni cambiar tus datos.
cuando_usar: Cuando una herramienta de tu agente ejecuta SQL que ha escrito el modelo.
cuando_no: Si el agente tiene que escribir, dale una función cerrada para cada cambio en vez de SQL libre.
requiere: []
complementa:
- '[[aprobacion-antes-de-ejecutar-herramientas]]'
- '[[describir-bien-las-herramientas]]'
alternativa_a: []
fuentes:
- '[[web-ai-agents-for-beginners-04-tool-use-read-c99d28|§ What are the special considerations for using the Tool Use Design Pattern to build trustworthy AI agents?]]'
respaldo: oficial
contrastado: https://www.postgresql.org/docs/current/sql-grant.html
aprobado: 2026-12-24
revisar: 2027-06-24
---

**Idea:** el freno se pone en la base de datos, no en las instrucciones del modelo. Si su usuario solo puede leer, una consulta
dañina falla.

**Cómo se hace en PostgreSQL**, cuando el agente ya tiene su propio usuario:

```sql
-- «agente» es el nombre de ese usuario
GRANT USAGE ON SCHEMA public TO agente;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO agente;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO agente;
```

- La segunda orden vale para las tablas que ya existen. La tercera, solo para las que cree después el mismo usuario que la
  ejecuta: lánzala con el que crea tus tablas.
- Si hay tablas que no debe ver, da `SELECT` tabla por tabla en vez de usar `ALL TABLES`.
- El rol `pg_read_all_data` es más corto, pero abre la lectura de todas las tablas de todos los esquemas.

**Errores comunes:**
- Conectar el agente con el usuario de tu aplicación, que puede escribir y borrar.
- Confiar en una frase como «no borres nada» en las instrucciones.
