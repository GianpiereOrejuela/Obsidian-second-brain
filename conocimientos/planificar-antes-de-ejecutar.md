---
title: Pedir un plan antes de que el agente toque el código
area: ia
tipo: practica
tags:
- claude-code
- anthropic
- planificacion
para_que: Decidir tú lo importante antes de que el agente escriba código, y no después.
cuando_usar: Cuando el encargo es amplio y deja decisiones abiertas, como «añade inicio de sesión».
cuando_no: Cuando el cambio es pequeño y ya sabes qué archivo tocar y cómo debe quedar. Pide el cambio directamente.
requiere: []
complementa:
- '[[cuidar-el-contexto-de-la-sesion]]'
alternativa_a: []
fuentes:
- '[[Bf7hfpItrDk|12:22]]'
- '[[Bf7hfpItrDk|13:30]]'
- '[[Bf7hfpItrDk|19:35]]'
- '[[Bf7hfpItrDk|20:46]]'
respaldo: oficial
contrastado: https://code.claude.com/docs/en/permission-modes
aprobado: 2026-12-22
revisar: 2027-06-22
---

**Idea:** cuanto más vago es el encargo, más decide el agente por ti. En modo plan investiga y propone, y tú corriges antes de que
edite.

**Cómo se hace:**
1. Entra en modo plan: `Shift+Tab` hasta verlo en la barra de estado (19:35). Si no aparece ahí, abre con `claude --permission-mode plan`.
2. Responde sus preguntas sobre lo que dejaste abierto (20:46).
3. Lee el plan: bibliotecas, versiones, archivos y pasos (12:22). `Ctrl+G` lo abre en tu editor para cambiarlo.
4. Si algo no te convence, elige seguir planificando y di qué cambiar. Al aprobarlo empieza a editar (13:30).

**Si aún no sabes qué quieres:** pídele que te entreviste hasta poder escribir la especificación, que la guarde en un archivo y
empieza otra sesión con ella.

**Errores comunes:**
- Aprobar sin leer. En el video, el plan proponía una versión antigua de una biblioteca (12:43).
- Creer que el modo plan no puede cambiar nada: normalmente frena las ediciones, pero un comando de terminal sí puede
  modificar archivos.
- Usar `/plan` y darlo por bloqueado. Desde la versión 2.1.346 puede abrir un panel lateral que conserva tus permisos, y ahí sí
  puede editar mientras planifica. Si quieres el bloqueo, abre con `--permission-mode plan`.
- Quitar todos los permisos para ir más rápido (`--dangerously-skip-permissions`, 19:13). La documentación lo reserva para
  contenedores o máquinas virtuales aisladas.
