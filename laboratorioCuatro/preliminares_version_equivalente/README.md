# Laboratorio 4: memoria y procesamiento de datos

**EN PREPARACIÓN:** se esperan los scripts originales del docente. El contenido
actual es preliminar; no constituye una entrega final. Consulte `ESTADO.md`.
Las instrucciones siguientes describen la implementación equivalente y el
procedimiento preparado, no afirman que haya terminado el ensayo de 50 GB.

Experimento de Linux/WSL2 con archivos CSV reales de **5, 20 y 50 GB decimales**,
además de un control de 0,1 GB. Se comparan carga completa con pandas y lectura
por bloques de 100 000 filas. Se conservan las salidas de `vmstat`, `free`, `top`
y `/proc/pressure/memory`, así como métricas por segundo y resultados numéricos.

**Origen del código:** los scripts mencionados por la consigna no estaban en los
materiales disponibles. `generar_dataset.py` y `analizar_datos.py` son versiones
equivalentes propias, no copias ni ejecuciones de los originales del docente.

## Leer la entrega

- `INFORME.pdf`: método, comandos, resultados, gráficas e interpretación.
- `Analisis_Laboratorio_4.ipynb`: cuaderno reproducible con tablas y figura.
- `analisis/resumen.csv`: tabla de mediciones; `serie_*.csv`: series derivadas.
- `evidencias/<tamaño>_<modo>/`: logs originales, CSV de muestras, salida del
  analizador y estado final del servicio. Un fallo OOM no produce `resultado.json`.
- `evidencias/ventas_*.manifest.json`: bytes reales, filas y valores esperados.
- `FUENTES.md`: documentación primaria consultada.
- `entrega_laboratorio_cuatro.zip`: código, informe, notebook y evidencias.

## Entorno y aislamiento

Se asignan **6 GiB de RAM y 1 GiB de swap como máximos por servicio** con cgroup v2
y systemd de usuario. Esto no cambia la RAM de Windows, la configuración de WSL
ni el swap global. Un fallo `oom-kill` indica que se agotó el presupuesto del
grupo; no demuestra que toda la máquina agotara la memoria. Los CSV grandes se
guardan fuera de OneDrive y del ZIP para no sincronizar unos 75 GB de datos
regenerables. La ubicación exacta está en cada manifiesto.

En este equipo los datos quedan en Linux:

```text
/home/ignacio_marin/.local/share/laboratorio4/datos/
```

Los archivos quedan disponibles después de la práctica. No se eliminan datos
existentes ni se cambia el archivo de paginación del sistema. La generación
rechaza sobrescrituras y verifica espacio libre, con una reserva adicional.

## Ejecutar desde Linux

Requiere Python 3.10 o posterior, pandas y systemd de usuario para el ejecutor
aislado. Las gráficas y el informe requieren las otras dependencias indicadas.

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 generar_dataset.py --size-gb 5 --output ventas_5gb.csv
python3 analizar_datos.py --input ventas_5gb.csv --mode chunks --chunk-size 100000 --output resultado.json
```

El parámetro `--chuck-size` del PDF se acepta como alias, aunque el nombre
correcto de la opción implementada es `--chunk-size`. El modo es `chunks`.

Para reproducir **toda** la práctica con límites y monitoreo automático:

```bash
python3 ejecutar_experimentos.py
python3 procesar_resultados.py
python3 crear_entrega.py
```

El ejecutor espera 10 segundos de línea base antes de cada análisis y registra
5 segundos después. Si encuentra un resultado ya registrado, lo conserva. Para
repetir una corrida sin mezclarla con la anterior, utilice una copia nueva de la
carpeta del laboratorio; el generador reutiliza solo archivos con manifiesto
válido. La entrega se construye con las evidencias, no vuelve a crear 75 GB.

En el entorno preparado de este equipo las dependencias están aisladas en
`/home/ignacio_marin/.local/share/laboratorio4/herramientas`; puede usarse:

```bash
export PYTHONPATH=/home/ignacio_marin/.local/share/laboratorio4/herramientas
python3 procesar_resultados.py
```

## Dos terminales, de forma manual

La automatización captura los cuatro comandos en procesos separados del análisis.
También puede observarlos en otra terminal antes de iniciar el trabajo:

```bash
vmstat -w -t 1 > vmstat_manual.txt
```

En otra consola puede repetir `free -h`, `top -b -n 1` y
`cat /proc/pressure/memory`. El archivo `monitor_linux.py` los registra de forma
conjunta: vmstat cada segundo, presión cada segundo, free y top cada 10 segundos.
Los CSV usan contadores de `/proc` y del cgroup, evitando analizar unidades
humanas redondeadas de `free -h`.

## Alternativa en Windows tradicional

Los scripts de generación y análisis también pueden ejecutarse con Python de
64 bits en Windows. El límite por cgroup es específico de Linux; el ejecutor
aislado no se aplica a Windows. Use archivos pequeños para el primer control.

En una ventana PowerShell, comenzar al menos 10 segundos antes del análisis:

```powershell
.\monitor_windows.ps1 -Seconds 300 -Output .\windows_chunks.csv
```

En otra ventana:

```powershell
py analizar_datos.py --input ventas_5gb.csv --mode chunks --chunk-size 100000 --output resultado_windows.json
```

El monitor utiliza clases CIM de rendimiento, con nombres independientes del
idioma de los contadores, y exporta CSV: RAM disponible, memoria comprometida,
límite de compromiso, páginas leídas/escritas por segundo, uso del pagefile y
PID/Working Set/Private Bytes/Virtual Bytes de Python. Con `-TargetProcessId`
puede observarse un PID específico. No cambia la política de ejecución ni la
configuración de memoria de Windows.

El Administrador de tareas, Monitor de recursos y Performance Monitor permiten
observar estos indicadores. `typeperf` o `logman` también generan registros,
pero sus nombres de contadores pueden depender del idioma de Windows. No hay
un equivalente directo a los porcentajes PSI de Linux en esos contadores;
se evalúan conjuntamente memoria disponible, fallos duros, paginación y latencia.

## Interpretación y límites

Los importes se agregan en centavos enteros para evitar diferencias de redondeo.
La distribución de ventas es un patrón de 161 319 filas variadas que se repite;
sirve para un experimento de memoria, no para inferir tendencias comerciales.
Se comprueban todos los resultados completos con un oráculo del patrón.
Se compara directamente full y chunks en el control de 0,1 GB. No se inventan
totales de las ejecuciones interrumpidas.

Los picos RSS de procesos finalizados proceden de `getrusage`; para procesos
matados se usa el mayor RSS muestreado cada segundo, una cota inferior del pico
real. Se conserva por separado MemoryPeak del cgroup: mide memoria cargada al
grupo y puede diferir del RSS por memoria compartida, caché y contabilidad.
El pico de swap del grupo procede de systemd, que lo conserva después del fallo.
Las correlaciones son exploratorias, con una repetición por condición; señales
constantes o menos de tres muestras producen NaN, no una correlación de cero.

El informe conserva el estilo solicitado anteriormente: formato académico con
márgenes de 2,54 cm, letra de 12 puntos, interlineado doble, sin portada ni sección
de referencias. Las fuentes se entregan por separado en `FUENTES.md`.
