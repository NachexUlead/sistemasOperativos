Laboratorio 4: uso de memoria y procesamiento de datos

Este trabajo responde qué ocurre cuando se intenta analizar un archivo mayor que la RAM disponible y cómo resolverlo sin ampliar la memoria física. Se ejecutaron los scripts originales del docente en Linux sobre WSL2, comparando la carga completa del CSV con bloques de 100 000 registros. La consulta filtra unidades mayores o iguales a 10, calcula unidades por precio unitario y suma los importes por región y categoría.

Se utilizó Python 3.12.3 y pandas 3.1.1. Las versiones de las dependencias y los datos del entorno se incluyen con las evidencias.

Método y entorno

La máquina Linux expuso 23.33 GiB de RAM y 6.00 GiB de swap. Cada análisis se ejecutó en un servicio de usuario con un máximo de 6 GiB de memoria y 1 GiB de swap, usando cgroup v2. El límite se aplica al grupo del análisis: una terminación OOM no demuestra que Windows ni todo Linux hayan agotado la RAM. El monitor permaneció fuera de ese grupo.

Se generaron tres archivos reales: 200 MB de control, 20 GB y 50 GB, en unidades decimales. El generador original solo admite 20 a 50 GB en --size-gb; para el control se utilizó --demo-mb 200. Escribe bloques de aproximadamente 4 MiB y renueva las filas cada unos 128 MiB, por lo que su memoria no crece con el tamaño total. Los CSV se guardaron en Linux fuera de OneDrive; los manifiestos conservan sus tamaños, filas y ruta real.

Los originales se preservaron sin cambios, con hashes SHA-256. Dos envoltorios registran PID, los 42 importes agrupados y el patrón emitido por el generador, sin cambiar la consulta. El modo full empleó --force únicamente dentro del servicio limitado. No se cambió el swap del sistema ni se limpió la caché global. Se realizó una corrida por condición.

Herramientas y significado de las mediciones

Se comenzó a monitorear 10 segundos antes de cada análisis y se continuó 5 segundos después. La Tabla 1 resume los cuatro comandos solicitados. Además se guardaron métricas numéricas cada segundo desde /proc y desde el cgroup para evitar depender de unidades humanas redondeadas.

Tabla 1. Comandos de observación en Linux

Comando | Qué permite observar
vmstat 1 | r/b: procesos ejecutables/bloqueados; swpd: swap ocupado; si/so: tasas de entrada/salida de swap; bi/bo: E/S; us/sy/wa: CPU y espera.
free -h | RAM y swap total, utilizada y disponible. available estima lo aprovechable sin swapping; no equivale a la columna free.
top | PID, CPU, VIRT, RES y SHR; permite relacionar el analizador con su memoria residente. Se registró en modo batch.
cat /proc/pressure/memory | PSI some: al menos una tarea detenida por presión; full: todas las tareas no ociosas detenidas simultáneamente.
vmstat y presión: cada segundo; free y top: cada 10 segundos. La primera fila de vmstat resume desde el arranque y no se interpreta como tasa del intervalo.

VIRT representa direcciones virtuales, no RAM. RSS cuenta páginas residentes, incluidas las compartidas; MemoryPeak registra cargos del cgroup y puede incluir caché recuperable. Swap ocupado no prueba actividad actual. Las tasas se calcularon por diferencias de pswpin/pswpout con páginas de 4096 bytes. Los fallos mayores pueden exigir leer archivos y no prueban swapping.

Resultados experimentales

La Tabla 2 compara las seis ejecuciones. Los fallos conservan su estado real; no se presentan como análisis completados. La duración del servicio excluye los 10 segundos de línea base y los 5 segundos posteriores de monitoreo.

Tabla 2. Duración y picos de memoria de las ejecuciones originales

CSV (GB) | Modo | Estado | Tiempo (s) | RSS (MiB) | Swap grupo (MiB)
0.2 | chunks | Completó | 8.2 | 93.8 | 0.0
0.2 | full | Completó | 9.2 | 717.1 | 0.0
20 | chunks | Completó | 366.9 | 93.8 | 0.0
20 | full | oom-kill | 25.3 | 8346.0 | 1024.0
50 | chunks | Completó | 904.1 | 94.1 | 0.0
50 | full | oom-kill | 48.5 | 6157.5 | 1024.0
RSS de corridas completas: getrusage. RSS de procesos terminados por OOM: máximo muestreado cada segundo, cota inferior del pico real. Swap del grupo: máximo conservado por systemd. OOM significa terminación por falta de memoria dentro del límite asignado.

Figura 1. Comparación de memoria residente y duración. Las barras OOM corresponden a intentos fallidos; su menor duración no representa mayor rendimiento. El archivo completo de 50 GB supera también los aproximadamente 23 GiB de RAM visibles en WSL.

En el control, full alcanzó 717.1 MiB de RSS y chunks 93.8 MiB. Los 42 importes de ambas ejecuciones coincidieron con tolerancia de 0,01 unidades monetarias. Los resultados completos de los CSV grandes también se contrastaron con un oráculo de todos los bloques generados, sin inventar una salida full cuando falló.

Las Figuras 2 y 3 muestran las series temporales de 20 y 50 GB, respectivamente.

Figura 2. Series temporales del archivo de 20 GB. PSI de intervalo = incremento de microsegundos de espera / duración del intervalo. Las curvas se alinean al inicio de cada monitor, con 10 s de línea base. No se confunde con avg10, que es una media suavizada.

Chunks terminó en 366.9 segundos y tuvo un pico RSS de 93.8 MiB. Full terminó con estado oom-kill; el pico de memoria cargada al grupo fue 6144.2 MiB y el de swap 1024.0 MiB. Los máximos VIRT muestreados fueron 41232.7 MiB en full y 461.9 MiB en chunks; son direcciones virtuales, no RAM adicional disponible.

Figura 3. Series temporales del archivo de 50 GB. PSI de intervalo = incremento de microsegundos de espera / duración del intervalo. Las curvas se alinean al inicio de cada monitor, con 10 s de línea base. No se confunde con avg10, que es una media suavizada.

Chunks terminó en 904.1 segundos y tuvo un pico RSS de 94.1 MiB. Full terminó con estado oom-kill; el pico de memoria cargada al grupo fue 6144.2 MiB y el de swap 1024.0 MiB. Los máximos VIRT muestreados fueron 83230.8 MiB en full y 462.0 MiB en chunks; son direcciones virtuales, no RAM adicional disponible.

Correlación con procesos e interpretación

La Tabla 3 muestra correlaciones de Pearson entre RSS y memoria disponible, PSI del grupo y swap global, usando solo muestras del PID con RSS positivo. Son asociaciones exploratorias: una señal constante o menos de tres muestras no permite estimar el coeficiente.

Tabla 3. Correlaciones durante la actividad del proceso

CSV (GB) | Modo | RSS-disponible | RSS-PSI | RSS-swap
0.2 | chunks | -0.99 | No estimable | No estimable
0.2 | full | -0.91 | No estimable | No estimable
20 | chunks | -0.18 | No estimable | No estimable
20 | full | -0.98 | 0.71 | 0.54
50 | chunks | -0.20 | 0.01 | No estimable
50 | full | -0.93 | 0.29 | -0.03
Los coeficientes se calculan con métricas de un segundo. El swap global puede incluir otros procesos; la falta de variación no se informa como correlación cero.

Full materializa todas las filas; cadenas, índices y temporales pueden requerir más RAM que el CSV. El kernel recupera caché y utiliza swap; al alcanzar los límites puede intervenir OOM. Más direcciones virtuales no garantizan RAM ni respaldo. PSI mide esperas: puede haber presión sin actividad de swap, como ocurrió en tramos de chunks de 50 GB.

Se corrigió el uso de --chuck-size por --chunk-size. El estimador original puede omitir el cgroup actual al consultar su raíz; los límites se verificaron con systemd. Para Windows se entrega un adaptador de resource.

Chunks mantiene un bloque y 42 acumuladores: su RAM depende del fragmento y del estado de agregación. Guardar todos los bloques o agrupar por claves crecientes puede perder esa ventaja. Se reduce memoria, pero sigue siendo necesario leer todo el archivo.

Alternativa en Windows tradicional

Sí es posible realizar el ejercicio en Windows. El generador es portable, pero resource no está disponible allí. analizar_datos_windows.py conserva la consulta y usa GetProcessMemoryInfo para el pico de memoria y GlobalMemoryStatusEx para RAM disponible. Esta alternativa no se ensayó con los archivos grandes en Windows.

En una segunda consola PowerShell, monitor_windows.ps1 exporta CSV con memoria disponible, Committed Bytes, Commit Limit, Pages Input/sec, Pages Output/sec, uso del archivo de paginación y PID/Working Set/Private Bytes/Virtual Bytes de Python. Utiliza clases CIM para evitar nombres localizados de contadores. Puede iniciarse 10 segundos antes del análisis y filtrarse por PID. Los comandos de ejecución se incluyen en README.md.

Performance Monitor, Resource Monitor y el Administrador de tareas permiten observar los mismos recursos; typeperf y logman también guardan registros. Committed Bytes refleja memoria comprometida que necesita respaldo; el límite de compromiso depende de RAM y archivo de paginación. Los fallos de página no implican todos lecturas del pagefile. Esos contadores no proporcionan un equivalente directo a some/full de PSI; se debe interpretar conjuntamente disponibilidad, paginación, actividad del proceso y latencia.

Conclusiones y límites del experimento

Analizar datos mayores que la RAM es viable sin agregar memoria física cuando la operación puede expresarse como lectura secuencial y agregación parcial. Los bloques permiten terminar el cálculo conservando resultados equivalentes, mientras la carga completa puede agotar su presupuesto de memoria. Aumentar swap puede posponer un fallo, pero no sustituye un algoritmo de memoria acotada y puede introducir esperas de E/S.

El experimento usa WSL2, límites por servicio, caché sin limpiar y una repetición por condición. No demuestra agotamiento de toda la RAM física ni significación estadística. Las pruebas preliminares quedaron separadas y fuera del análisis y del ZIP final.
