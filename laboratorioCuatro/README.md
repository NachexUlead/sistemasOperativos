# Laboratorio 4: uso de memoria y procesamiento

Experimento con los scripts **originales del docente, sin modificar**, un control
de 200 MB y archivos reales de 20 y 50 GB decimales. Se comparan `full` y `chunks`
con 100 000 filas por bloque. Las evidencias y el informe final se generan al
terminar todas las corridas; no se presentan intentos OOM como análisis completos.

## Entrega

- `INFORME.pdf`: método, comandos, tablas, gráficas, interpretación y alternativa Windows.
- `Analisis_Laboratorio_4.ipynb`: análisis reproducible con salidas de las mediciones.
- `evidencias/`: cuatro logs originales por corrida (`vmstat`, `free`, `top`,
  presión), métricas CSV, registro del analizador y estado final de systemd.
- `evidencias/ventas_*.manifest.json`: tamaño real, filas, ruta y sumas esperadas.
- `analisis/resumen.csv`, `serie_*.csv`: tablas y series derivadas de los logs.
- `material_original/`: enunciado y copias intactas de los scripts recibidos.
- `FUENTES.md`: documentación primaria usada para interpretar los comandos.
- `entrega_laboratorio_cuatro.zip`: código, notebook, informe y evidencias.

El informe conserva el estilo solicitado: márgenes de 2,54 cm, letra de 12 puntos,
interlineado doble, sin portada ni sección de referencias. Las fuentes de consulta
se incluyen por separado. `INFORME.md` conserva el texto editable del documento.

## Datos y almacenamiento

Los CSV gigantes no se incluyen en el ZIP ni se sincronizan con OneDrive. Los
archivos originales generados permanecen en la carpeta Linux de este equipo:

```text
/home/ignacio_marin/.local/share/laboratorio4/datos_originales/
```

Ocupan aproximadamente **70,2 GB** entre los tres. El generador no sobrescribe
archivos y exige espacio suficiente con al menos 1 GB o 5 % de reserva. El tamaño
real queda a menos de una fila del solicitado porque no corta registros CSV.
Los archivos se pueden regenerar con la misma semilla y tamaño de bloque.

La consigna sugiere comenzar con 5-10 GB, pero el generador recibido solo permite
`--size-gb` entre 20 y 50. Se utilizó `--demo-mb 200` para el tercer archivo/control,
sin modificar ese límite. Las versiones equivalentes y corridas anteriores se
conservan aparte en `preliminares_version_equivalente/`, excluidas de las tablas,
figuras y ZIP final. No son resultados del código del docente.

## Ejecución en Linux

Requiere Python 3.10 o posterior. El monitoreo aislado requiere Linux, cgroup v2,
systemd de usuario, `vmstat`, `free` y `top`. Instalar dependencias:

```bash
python3 -m pip install -r requirements.txt
```

Los comandos originales, desde esta carpeta, son:

```bash
python3 generar_dataset.py --demo-mb 200 --output ventas_demo.csv
python3 generar_dataset.py --size-gb 20 --output ventas_20gb.csv
python3 generar_dataset.py --size-gb 50 --output ventas_50gb.csv
python3 analizar_datos.py --input ventas_demo.csv --mode full
python3 analizar_datos.py --input ventas_demo.csv --mode chunks --chunk-size 100000
```

El PDF escribe una vez `--chuck-size`; el parámetro real del script original es
**`--chunk-size`** y el modo se llama **`chunks`**.

Para repetir todas las mediciones y construir la entrega:

```bash
python3 ejecutar_experimentos.py
python3 procesar_resultados.py
python3 crear_entrega.py
```

El ejecutor conserva corridas ya registradas. Para una repetición independiente,
use una copia nueva de la carpeta del laboratorio, conservando la ubicación de
datos y sus manifiestos. No se mezclan resultados anteriores con una nueva
corrida. Las fechas, PID y tiempos reales quedan en los logs.

En este equipo las dependencias están aisladas en la carpeta propia de Linux:

```bash
export PYTHONPATH=/home/ignacio_marin/.local/share/laboratorio4/herramientas
python3 crear_entrega.py
```

## Aislamiento y medición

Cada servicio recibe como máximo **6 GiB de RAM y 1 GiB de swap** mediante
cgroup v2. El monitor y Windows quedan fuera del grupo. No se modifica la RAM
de WSL, el archivo de paginación, el swap global ni la configuración del sistema.
`--force` se utiliza en `full` solo dentro de ese servicio limitado. Un resultado
`oom-kill` es falta de memoria dentro de ese presupuesto y no demuestra que toda
la máquina agotara la RAM.

El estimador del original intenta leer `memory.max` en la raíz del montaje de
cgroup, que puede no contener el límite del servicio actual. Por eso el aislamiento
se establece y verifica desde systemd, y no se confía en ese estimador para
proteger las pruebas. No se altera el código original ni se desactiva el límite.

El monitor comienza 10 segundos antes del análisis y termina 5 segundos después.
Registra vmstat y presión cada segundo; free y top cada 10 segundos. El CSV añade
memoria residente/virtual/swap del PID, memoria disponible, contadores de swap,
presión global y del cgroup. Las tasas se obtienen por diferencias temporales.
La primera fila de vmstat contiene promedios desde el arranque y no se interpreta
como la primera tasa del experimento.

`instrumentar_generador.py` llama al generador original y observa sus bloques
para construir un oráculo de las 42 sumas de región/categoría. No necesita volver
a recorrer 70 GB para calcular ese oráculo. `instrumentar_analizador.py` ejecuta
el original y captura su resultado agrupado al ordenarlo, sin alterar su consulta
ni sus tipos de datos. También registra PID y pico RSS. Las copias originales se
comparan byte por byte y por SHA-256.

Los resultados completos se verifican en los 42 grupos, con tolerancia absoluta
de 0,01 unidades monetarias. En el control se comparan además directamente full
y chunks. Los intentos fallidos no tienen un `resultado.json` de éxito. La
instrumentación y el monitor introducen un pequeño costo; hay una sola repetición
por condición y no se limpia la caché del sistema.

RSS incluye páginas compartidas y no coincide necesariamente con la memoria
cargada al cgroup. Esta última también puede incluir caché de archivos recuperable.
En corridas completas, el pico RSS procede de `getrusage`; en las terminadas por
OOM, del muestreo de un segundo y es una cota inferior del pico real. El máximo
de swap del grupo se toma de systemd. Las correlaciones con señales constantes
o pocas muestras se informan como NaN, no como cero.

## Alternativa Windows

El original importa `resource`, que no existe en Windows. Se entrega un adaptador
que mantiene la consulta y sustituye esa medición por APIs nativas. Primero
instalar Python de 64 bits y pandas. En una ventana PowerShell, al menos 10
segundos antes:

```powershell
.\monitor_windows.ps1 -Seconds 300 -Output .\windows_chunks.csv
```

En otra ventana, comenzar con el control pequeño:

```powershell
py generar_dataset.py --demo-mb 200 --output ventas_windows_demo.csv
py analizar_datos_windows.py --input ventas_windows_demo.csv --mode chunks --chunk-size 100000
```

El monitor exporta memoria disponible/comprometida, límite de compromiso,
páginas leídas/escritas por segundo, uso del pagefile y PID/Working Set/Private
Bytes/Virtual Bytes. Puede filtrarse por PID con `-TargetProcessId`. No modifica
la política de ejecución de PowerShell ni configura el sistema. Performance
Monitor, Resource Monitor, `typeperf` y `logman` son otras opciones de captura;
los nombres de contadores de estas últimas pueden depender del idioma.

Windows no entrega un equivalente directo de PSI some/full mediante esos
contadores. Se interpretan conjuntamente disponibilidad, paginación y latencia.
Los fallos duros pueden leer archivos mapeados, no exclusivamente el pagefile.
La alternativa Windows se entrega como solución propuesta; los ensayos grandes
documentados se ejecutaron en Linux/WSL2.
