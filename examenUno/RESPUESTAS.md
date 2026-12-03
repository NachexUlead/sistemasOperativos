# Examen 1 — Sistemas Operativos

Resolución basada en las tareas `programadaUno` y `programadaDos` del repositorio.

## 1. Agregar páginas o segmentos a las simulaciones de procesos

### a. Punto de partida y relación con las tareas

A partir de la revisión del código, se puede identificar qué habría que cambiar.

En la primera tarea, `programadaUno/services/scheduler.py` aplica FIFO sin expropiación. Un proceso pasa de nuevo a listo, ejecuta hasta terminar y libera el CPU. En la segunda, `programadaDos/services/scheduler.py` conserva FIFO y agrega Round Robin: al agotar el quantum, el proceso vuelve al final de la cola si hay otros esperando.

Ambas versiones representan tiempo de CPU, pero no la memoria que necesita cada proceso. `programadaDos/models/process.py` guarda llegada, duración, restante y métricas; no contiene direcciones, páginas ni segmentos. Además, el planificador admite directamente en la cola de listos cada proceso que llega. Su supuesto implícito es que la memoria no limita esa admisión.

Agregar memoria obligaría a responder dos preguntas distintas: ¿qué proceso puede ejecutar ahora? y ¿dónde están sus instrucciones y datos? La política FIFO o RR seguiría eligiendo entre los procesos listos; un administrador de memoria decidiría asignaciones y traducciones.

Como referencia, se ejecutó el caso real del repositorio: P1=(0,5), P2=(2,3), P3=(3,8), P4=(6,2). Los pares son llegada y duración de CPU, no tamaños de memoria.

| Política | Tiempo total | Espera media | Retorno medio | Respuesta media | Cambios de contexto |
| --- | --- | --- | --- | --- | --- |
| FIFO | 18 | 4,50 | 9,00 | 4,50 | 3 |
| RR, quantum 3 | 18 | 4,75 | 9,25 | 2,25 | 5 |

En ambos casos el CPU está ocupado el 100% del intervalo simulado. Las ejecuciones y sus CSV están en `evidencias/`. Esto verifica el comportamiento actual; no constituye una simulación de memoria.

### b. Explicación para un estudiante de Ciencia de Datos

**Paginación.** El espacio virtual se divide en páginas de tamaño fijo y la RAM en marcos del mismo tamaño. Una tabla por proceso traduce página a marco. Las páginas de un proceso pueden ocupar marcos separados. Para páginas del tamaño básico, no se necesita encontrar un hueco contiguo para todo el proceso; sí puede desperdiciarse espacio dentro de la última página.

**Segmentación.** Se divide el espacio lógico en regiones de tamaño variable, por ejemplo código, datos y pila. Cada segmento tiene base, límite y permisos; en segmentación pura requiere una región física contigua propia. El proceso completo puede tener segmentos separados entre sí.

Para conectar estas ideas con Ciencia de Datos, puede pensarse en un proceso que analiza una tabla grande: además de cuántas operaciones ejecuta, importa qué porción de los datos toca y en qué orden. Dos procesos con la misma duración de CPU pueden tener patrones de acceso a memoria muy distintos. Esa información no se puede deducir del CSV actual.

### Cambios concretos que haría en el repositorio

1. **Ampliar la entrada y el modelo.** Agregaría el tamaño de memoria y, si se simula paginación por demanda, una secuencia de referencias o eventos de acceso. `process_input.py` exige exactamente tres columnas, por lo que también habría que modificar su validación. Para segmentos, ingresaría tamaños por región; duración y memoria serían variables independientes.
2. **Agregar un servicio de memoria.** Crearía `services/memory_manager.py`, con operaciones para reservar, traducir y liberar memoria. Para páginas usaría una lista de marcos libres y tablas por proceso; para segmentos, una lista de huecos con base y tamaño. Así se aprovecha la organización actual en modelos, servicios, controladores y vistas.
3. **Controlar la admisión.** Antes de llamar a `admit()` en el planificador comprobaría la memoria necesaria. En un modelo de carga completa, un proceso sin espacio quedaría esperando memoria, no listo. Al terminar otro proceso se liberaría memoria y se reintentaría la admisión. Una solicitud imposible de satisfacer debe rechazarse explícitamente para evitar una espera infinita.
4. **Representar bloqueo y reanudación.** Para paginación por demanda, agregaría estados y eventos de fallo de página. Si resolverlo requiere E/S, el proceso se bloquea y otro listo puede ejecutar. Cuando termina la carga, el primero vuelve a listo. También debe definirse si reinicia su quantum al reanudar; propondría que sí y lo documentaría como regla del simulador.
5. **Actualizar métricas y registros.** Guardaría ocupación, fragmentación, fallos de página, reemplazos y tiempos de admisión y bloqueo. `result_output.py`, `metrics.py` y la vista tendrían que mostrar estos nuevos resultados.

No todo fallo de página exige leer del disco: puede resolverse creando una página inicializada a cero, por ejemplo. Si hay carga desde almacenamiento, el retraso debe modelarse como tal y no como trabajo útil de CPU del proceso.

### Algoritmos y ejemplo de funcionamiento

Empezaría con paginación de carga completa y una lista de marcos libres. Después agregaría demanda y compararía reemplazo FIFO con Clock. El FIFO de reemplazo elige una página residente que sale de memoria; el FIFO de planificación elige un proceso que recibe CPU. Son decisiones diferentes aunque compartan nombre. Clock utiliza información de referencia para aproximar recencia.

Como ejemplo propuesto, tomando únicamente P1 y P2 del CSV: supónganse 16 KiB disponibles, páginas de 4 KiB, P1 con 6 KiB y P2 con 10 KiB. Se requieren 2 y 3 marcos, respectivamente. En carga completa no caben simultáneamente: se necesitan 5 marcos y solo hay 4. En t=2, P2 no se admitiría mientras P1 conserve sus 2 marcos; se admitiría al liberarlos P1. Cada proceso desperdiciaría 2 KiB en su última página mientras esté cargado. Estos tamaños son supuestos didácticos añadidos, no datos del repositorio.

Para segmentación empezaría con first fit, dividiría el hueco utilizado y uniría huecos adyacentes al liberar memoria. Luego compararía best fit. Reservaría todos los segmentos de una admisión de manera atómica, o revertiría la reserva si alguno no cabe, para que una carga parcial no retenga recursos indefinidamente.

El cambio también afecta la interpretación de las fórmulas. En la segunda tarea, `espera = fin - llegada - duración` funciona como espera en la cola porque no hay bloqueos. Si se añade memoria, esa resta incluye también admisión y bloqueos. Mantendría contadores separados: tiempo listo, tiempo bloqueado y tiempo esperando admisión. El retorno seguiría siendo fin menos llegada y la respuesta, primer inicio menos llegada. En la primera tarea también habría que reemplazar `espera = inicio - llegada`, que solo representa la espera previa a su única ejecución continua.

### Desarrollo y aprendizajes a partir de la explicación

La extensión más útil sería comparar el mismo planificador con distintos patrones de acceso: recorrido secuencial de una matriz frente a accesos dispersos. Mantendría iguales llegadas, trabajo útil y memoria disponible para atribuir las diferencias al patrón o a la política, en lugar de mezclar variables. Mediría fallos y tiempo total además de espera de CPU.

La localidad también influye en la TLB, una caché de traducciones. Fallar en la TLB no equivale a que la página falte en RAM: puede bastar consultar la tabla de páginas.

El aprendizaje central es que mejorar la respuesta de CPU con RR no garantiza mejorar el tiempo total si los procesos pasan mucho tiempo esperando datos. Como ampliación futura se podría modelar costo de cambio de contexto y traducción, porque la tarea actual los supone gratuitos; sería una hipótesis adicional que habría que medir.

## 2. ¿La segmentación hace irrelevantes best fit y first fit?

**No en la segmentación pura. La premisa de la pregunta necesita corregirse.** Al asignar segmentos contiguos de tamaño variable quedan huecos de distintos tamaños. Por eso continúa siendo relevante elegir dónde ubicar cada segmento. First fit y best fit son alternativas para administrar ese espacio.

First fit elige el primer hueco suficiente según el orden de búsqueda. Best fit elige el menor hueco suficiente. Ninguno elimina por sí solo la fragmentación externa y best fit no garantiza el mejor resultado para todas las solicitudes futuras.

Ejemplo propio: hay huecos de 100, 40 y 80 KiB, separados por regiones ocupadas, y el recorrido de first fit sigue ese orden. Llega un segmento de 35 KiB:

| Política | Hueco elegido | Resto del hueco | Situación ante una solicitud posterior de 90 KiB |
| --- | --- | --- | --- |
| First fit | 100 KiB | 65 KiB | No cabe en los huecos de 65, 40 y 80 KiB |
| Best fit | 40 KiB | 5 KiB | Cabe en el hueco de 100 KiB conservado |

En este ejemplo best fit permite atender la segunda solicitud; con otra secuencia podría resultar menos conveniente. El ejemplo basta para mostrar que la elección sí importa.

La distinción pierde utilidad para asignar una sola página entre marcos libres de tamaño uniforme: cualquiera de ellos puede alojarla. Esto corresponde a **paginación**, o a la asignación física por páginas dentro de segmentos paginados, y no a segmentación pura. No implica que desaparezcan todas las decisiones de asignación en un SO real, que también puede necesitar regiones contiguas o páginas grandes.

## 3. Universalización de las interfaces mediante USB

La universalización es conveniente porque reduce la variedad de conectores y facilita reutilizar accesorios y aprender una interfaz común. También permite concentrar funciones en un puerto. Mi valoración es favorable si la compatibilidad se comunica de forma clara; no basta con que el enchufe tenga la misma forma.

El problema principal es confundir conector, transferencia de datos y alimentación. USB-C describe el conector; USB 3.2 o USB4 describen capacidades de datos, y USB Power Delivery es una tecnología distinta de alimentación. Un cable USB-C puede limitarse a USB 2.0 y no ofrecer salida de video. USB-IF advierte que estas denominaciones no son intercambiables.

De esa diferencia se derivan problemas prácticos: un cable puede cargar un equipo y no servir para el monitor que se intenta conectar; un adaptador puede limitar una conexión; y el usuario puede comprar dos accesorios físicamente iguales con capacidades distintas. Conviene indicar explícitamente datos, potencia y video compatibles. Estas son consecuencias de diseño e interpretación de la documentación, no pruebas realizadas con dispositivos del repositorio.

También hay un aspecto de seguridad: conectar un periférico implica permitir que determinadas interfaces interactúen con el sistema. Linux ofrece autorización por dispositivo e interfaz y advierte que sus descriptores pueden falsificarse; identificar una clase no equivale a autenticar su legitimidad.

Por ello, una política de autorización puede ser tan importante como la estandarización física. Como consecuencias adicionales del diseño, si varias funciones dependen de un solo puerto, su fallo afecta varios usos; y si comparten recursos de un concentrador, hay que comprobar su capacidad agregada. La mejora propuesta sería combinar conectores comunes con etiquetado claro, accesorios adecuados y controles del SO.

## 4. Memoria y ejecución de procesos en sistemas operativos móviles

### Factores particulares y su impacto

| Factor del entorno | Impacto que debe considerar el sistema |
| --- | --- |
| Batería y temperatura | Evitar trabajo innecesario y poder aplazar tareas |
| Respuesta táctil y audiovisual | Favorecer el trabajo visible y reducir pausas |
| RAM compartida y limitada | Recuperar cachés, comprimir o liberar memoria |
| Aplicaciones en segundo plano | Poder conservarlas sin concederles CPU continuamente |
| Conectividad y posible terminación | Guardar progreso y poder reanudar operaciones |

Son criterios de análisis y consecuencias de diseño, no mediciones de un teléfono específico. La implementación varía con la versión del SO y el dispositivo.

### Android

En Android intervienen varias capas. El kernel administra memoria y ejecución de hilos; ART aporta administración del heap de objetos, incluida recolección de basura. Recoger objetos dentro de una aplicación es una función distinta de elegir qué proceso conservar cuando falta memoria.

La plataforma utiliza páginas y puede descartar páginas limpias respaldadas por archivos para recuperarlas después. También usa zRAM: parte de la RAM almacena páginas comprimidas. Esto ahorra espacio físico a cambio de procesamiento; no crea RAM ilimitada ni debe confundirse con ampliar la RAM mediante almacenamiento flash.

Si la presión persiste, `lmkd`, un servicio en espacio de usuario, puede terminar procesos menos esenciales. Puede apoyarse en PSI, que informa de demoras asociadas a presión de recursos. No se debe describir el antiguo controlador LMK del kernel como la única implementación actual.

La importancia depende de los componentes activos y su relación con el usuario: primer plano, visibles, servicios y procesos en caché. Una aplicación no controla por completo cuánto vivirá su proceso. Los procesos en caché son candidatos a terminación y el estado debe poder restaurarse; no se garantiza ejecutar `onDestroy()` al morir. Esta importancia de ciclo de vida orienta decisiones del sistema y no equivale a una única prioridad numérica del planificador de CPU.

El congelamiento de aplicaciones en caché permite conservarlas en RAM sin que sus hilos ejecuten trabajo de CPU hasta descongelarse. Así, estar residente no equivale a estar ejecutándose.

Para aplicar controles, Android utiliza perfiles de tareas y cgroups que agrupan procesos e hilos y regulan recursos como CPU y memoria. Su comportamiento no se reduce a repartir un quantum idéntico entre todas las aplicaciones como en el MiniOS del repositorio.

### iOS

iOS administra memoria virtual mediante páginas. Ante presión de memoria, puede solicitar liberación y terminar aplicaciones para recuperar recursos; esta terminación se registra como un evento jetsam. No es lo mismo que recolectar objetos de un heap. Los límites y condiciones deben interpretarse en el contexto del dispositivo.

Tampoco es correcto asegurar de forma absoluta que iOS nunca traslada memoria al almacenamiento: la documentación actual contempla esa posibilidad para aplicaciones intensivas en memoria que están en segundo plano y advierte del retraso al volver a usarlas. La estrategia concreta no se deduce de la frase general «es un teléfono».

Al pasar al segundo plano, una aplicación normalmente dispone de una transición limitada y luego se suspende. Para completar trabajo debe usar los mecanismos permitidos de ejecución en segundo plano; no puede suponer que ejecutará indefinidamente.

Apple también permite clasificar trabajo mediante QoS: interactivo, iniciado por el usuario, utilidad y segundo plano. El sistema utiliza esa importancia para orientar la planificación y equilibrar respuesta y energía. QoS es una señal de importancia, no la garantía de un quantum fijo ni permiso para ejecutar sin límites.

### Aprendizajes y conclusiones de la investigación

La distinción más relevante es entre **residencia**, **ejecución** y **conservación del estado**. Una aplicación puede seguir en memoria sin consumir turnos de CPU, o desaparecer como proceso y recuperar después su estado guardado. Por eso una interfaz que vuelve a abrirse no demuestra que el proceso permaneció ejecutándose.

Otra conclusión es que poca RAM libre no prueba por sí sola un mal funcionamiento: conservar cachés puede evitar recargas. Lo relevante es observar presión, pausas y recuperación de recursos. Android documenta precisamente el uso de memoria para conservar aplicaciones reutilizables.

En relación con las tareas, ampliaría el modelo con eventos de primer y segundo plano, suspensión, presión de memoria y restauración de estado. Mediría latencia de respuesta y tiempo de reanudación junto con memoria y trabajo de CPU. Maximizar utilización de CPU, que en las simulaciones fue 100%, no sería por sí solo el objetivo de un móvil: también importa evitar gasto innecesario y mantener una interacción fluida. Esta ampliación es una propuesta derivada del análisis, no una función ya implementada en el repositorio.
