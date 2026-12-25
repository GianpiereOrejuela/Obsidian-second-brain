# Índice

<!-- Lo genera scripts/cerebro.py. No se edita a mano. -->

## ia

- [[aprobacion-antes-de-ejecutar-herramientas]] (practica · agentes, seguridad, herramientas): Que un agente no pague, borre ni envíe nada sin que lo autorices. · Cuándo usar: Cuando un agente o una automatización puede hacer algo caro, delicado o que no se deshace.
- [[avisos-y-reglas-con-hooks]] (herramienta · claude-code, anthropic, hooks): Que algo ocurra siempre en un momento dado, como avisarte cuando Claude te espera, sin depender de que se acuerde. · Cuándo usar: Para avisos, dar formato tras cada edición o bloquear cambios en archivos protegidos.
- [[bucle-de-busqueda-y-evaluacion]] (tecnica · rag, agentes, busqueda): Que el agente no conteste con lo primero que encuentra cuando consulta tus documentos o tus datos. · Cuándo usar: Cuando una sola búsqueda no basta, o la primera suele traer documentos que no vienen al caso.
- [[bucle-del-agente]] (concepto · agentes, herramientas): Entender por qué un agente da varios pasos ante una sola petición, y dónde poner tus controles si programas uno. · Cuándo usar: Cuando programas un agente sin framework, o necesitas depurar uno que no termina o termina antes de tiempo.
- [[calcular-coste-por-tokens]] (tecnica · costes, agentes, tokens): Conocer el coste real de cada tarea de tu agente y bajarlo sin perder calidad. · Cuándo usar: Cuando tu agente o automatización llama a un modelo por API y pagas por tokens.
- [[claude-code-en-vs-code-visibilidad]] (herramienta · claude-code, anthropic, vscode): Conversar con Claude Code y, a la vez, ver los archivos y el estado del proyecto. · Cuándo usar: Al desarrollar con Claude Code webs, agentes, automatizaciones u otras aplicaciones.
- [[conectar-servicios-con-mcp]] (herramienta · claude-code, anthropic, mcp): Que el agente lea y cambie datos de tus servicios, como Notion o una base de datos, sin copiarlos tú a mano. · Cuándo usar: Cuando repites a mano, en otro servicio, un trabajo que el agente podría hacer por ti.
- [[contexto-comun-entre-proyectos]] (herramienta · claude-code, anthropic, contexto): Que Claude Code conozca tus reglas y tus otros proyectos sin explicárselo en cada uno. · Cuándo usar: Cuando tienes varios proyectos en tu equipo y repites en cada uno las mismas explicaciones.
- [[contexto-justo-para-un-agente]] (practica · contexto, agentes, herramientas): Que tu agente no se distraiga, no elija mal la herramienta y no arrastre un error de un paso a otro. · Cuándo usar: Cuando tu agente da muchos pasos, tiene muchas herramientas o empieza bien y acaba perdido.
- [[crear-una-skill]] (herramienta · claude-code, anthropic, skills): Escribir un procedimiento una vez y lanzarlo con una orden, sin volver a explicarlo. · Cuándo usar: Cuando pegas en el chat las mismas instrucciones, una lista de control o un proceso de varios pasos.
- [[cuidar-el-contexto-de-la-sesion]] (practica · claude-code, anthropic, contexto): Que Claude responda bien en sesiones largas y no gastes de más en releer lo que ya no hace falta. · Cuándo usar: Al cambiar de tarea en la misma sesión, cuando se alarga mucho o cuando repite el mismo error.
- [[describir-bien-las-herramientas]] (tecnica · herramientas, agentes): Que el agente elija la herramienta correcta y la llame con los datos que toca. · Cuándo usar: Cuando das una herramienta o un subagente a tu agente, o no usa el que esperabas.
- [[evaluar-un-agente]] (tecnica · evaluacion, agentes, pruebas): Saber si un cambio de instrucciones o de modelo mejora el agente o lo empeora, sin fiarte de tu impresión. · Cuándo usar: Antes de poner en marcha un agente, y cada vez que cambies sus instrucciones, sus herramientas o el modelo.
- [[memoria-entre-sesiones]] (herramienta · claude-code, anthropic, contexto): No tener que explicar de nuevo en cada sesión lo que ya le contaste a Claude Code. · Cuándo usar: Cuando repites correcciones, preferencias o decisiones que Claude Code ya debería conocer.
- [[planificar-antes-de-ejecutar]] (practica · claude-code, anthropic, planificacion): Decidir tú lo importante antes de que el agente escriba código, y no después. · Cuándo usar: Cuando el encargo es amplio y deja decisiones abiertas, como «añade inicio de sesión».
- [[repartir-trabajo-entre-subagentes]] (herramienta · claude-code, anthropic, subagentes): Hacer varias tareas independientes a la vez y mantener tu conversación limpia. · Cuándo usar: Cuando las tareas no dependen entre sí, generan mucha salida o quieres una revisión de alguien que no vio el trabajo.
- [[trazas-y-spans-de-un-agente]] (tecnica · observabilidad, agentes, opentelemetry): Saber en qué paso falla, tarda o gasta un agente, en vez de adivinarlo por la respuesta final. · Cuándo usar: Cuando tu agente hace varias llamadas o usa herramientas, y sobre todo antes de ponerlo en marcha de verdad.

## marketing

- [[probar-miniaturas-en-youtube]] (herramienta · youtube, miniaturas, pruebas-ab): Quedarte con la portada y el título que hacen que la gente vea más tiempo tu video. · Cuándo usar: Cuando tienes dos o tres portadas distintas para un video largo y dudas cuál funciona mejor.

## programacion

- [[elegir-el-patron-por-el-problema]] (practica · patrones-de-diseno, sobreingenieria): Usar un patrón solo cuando resuelve algo, y no llenar el código de piezas que nadie necesita. · Cuándo usar: Antes de añadir un patrón a un proyecto, o al revisar código de un agente que trae más capas de las que pide el problema.
- [[inyeccion-de-dependencias]] (tecnica · inyeccion-de-dependencias, patrones-de-diseno, pruebas): Poder cambiar una pieza, como la base de datos, y probar cada clase por separado sin tocar su código. · Cuándo usar: Cuando una clase usa algo que podrías querer cambiar o sustituir en las pruebas, como una base de datos o una API.
- [[patron-adapter]] (tecnica · patrones-de-diseno, estructural, integraciones): Conectar dos sistemas con formatos distintos sin cambiar ninguno de los dos. · Cuándo usar: Cuando integras un sistema antiguo, una librería o una API de otros cuyo formato no encaja con el tuyo.
- [[patron-builder]] (tecnica · patrones-de-diseno, creacional): Crear objetos con muchas opciones de forma legible, sin un constructor enorme. · Cuándo usar: Cuando un constructor acumula muchos parámetros, sobre todo opcionales, y al leerlo no se sabe qué es cada uno.
- [[patron-decorator]] (tecnica · patrones-de-diseno, estructural): Sumar registros, permisos o caché a una función o una clase sin cambiar su código. · Cuándo usar: Cuando quieres añadir lo mismo a varias funciones, como comprobar el permiso en cada ruta de una API.
- [[patron-factory-method]] (tecnica · patrones-de-diseno, creacional, inyeccion-de-dependencias): Que el código que usa un objeto no tenga que saber qué clase concreta se crea ni cómo se construye. · Cuándo usar: Cuando no sabes de antemano qué tipo exacto de objeto hará falta, o quieres añadir tipos nuevos sin tocar el código que los usa.
- [[patron-observer]] (tecnica · patrones-de-diseno, comportamiento): Que un objeto avise de sus cambios a otros y cada uno reaccione a su manera. · Cuándo usar: Cuando un cambio en un sitio, como un pedido o un botón, debe provocar acciones en otros, y la lista de interesados puede variar.
- [[patron-singleton]] (advertencia · patrones-de-diseno, creacional, inyeccion-de-dependencias): Compartir un recurso único, como la conexión a una base de datos, sin complicar las pruebas ni esconder dependencias. · Cuándo usar: Cuando algo es caro de crear o tiene que compartirse en toda la aplicación.
- [[patron-strategy]] (tecnica · patrones-de-diseno, comportamiento): Que una misma acción tenga varias formas de hacerse y puedas cambiar de una a otra sin tocar el resto. · Cuándo usar: Cuando un condicional enorme elige entre variantes del mismo algoritmo, o hay que cambiarlas mientras el programa corre.
- [[solo-lectura-para-sql-de-un-agente]] (tecnica · bases-de-datos, seguridad, agentes, postgresql): Que una consulta escrita por el modelo no pueda borrar ni cambiar tus datos. · Cuándo usar: Cuando una herramienta de tu agente ejecuta SQL que ha escrito el modelo.

## video-e-imagen

- [[cambiar-un-video-en-flow]] (herramienta · google-flow, google, video): Cambiar el lugar, la ropa, la luz o el personaje de un video escribiendo solo el cambio. · Cuándo usar: Cuando ya tienes un video, grabado por ti o generado, y quieres cambiar su aspecto.
- [[crear-y-corregir-imagenes-en-flow]] (herramienta · google-flow, google, imagenes): Sacar una buena imagen, como una miniatura, y corregirla sin empezar de cero. · Cuándo usar: Cuando quieres comparar varias opciones y retocar la mejor, o preparar las imágenes de un video.
- [[ideas-variadas-con-el-agente-de-flow]] (tecnica · google-flow, google, imagenes): Conseguir propuestas distintas entre sí, y no cuatro copias de la misma idea. · Cuándo usar: Al empezar una portada o una pieza gráfica, cuando todavía no sabes qué enfoque quieres.
- [[misma-persona-y-voz-en-flow]] (herramienta · google-flow, google, video): Que la cara, los objetos y la voz sean los mismos en todas tus imágenes y videos. · Cuándo usar: Cuando haces varios clips con el mismo personaje, o quieres salir tú sin subir fotos cada vez.
- [[video-con-inicio-y-final-en-flow]] (herramienta · google-flow, google, video): Controlar el principio y el final de una escena, y encadenar clips para hacer un video más largo. · Cuándo usar: Cuando ya tienes la imagen de inicio, o la de inicio y la de cierre, y quieres que el video parta de ahí.
