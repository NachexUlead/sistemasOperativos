# Taller dos: análisis y vigilancia de logs

Sistemas Operativos · III cuatrimestre 2026

Firma del trabajo: CENTINELA DE LOGS | observar, contar, explicar.

Solución basada en Taller 2.pdf y el simulador_log.py original. Los comandos se ejecutaron en Bash sobre Linux/WSL. Las marcas de tiempo usan America/Costa_Rica (UTC-6).

## Preparación y criterio de reproducción

Se conservan los materiales entregados en material_original/. El simulador se extrajo sin cambios. Desde esta carpeta:

```bash
python3 simulador_log.py --lineas 500 --semilla 42 --rafagas
ls -l app.log
wc -l app.log
python3 simulador_log.py --help
```

Resultado: 500 líneas. Primera fecha: 2026-11-02 07:33:17; última: 2026-11-02 07:58:30. La semilla reproduce la secuencia de mensajes con la misma versión de Python; las fechas dependen del momento de ejecución. Por ello se conserva app.log, sin sobrescribirlo con el ejercicio en vivo.

Evidencia: evidencias/01_preparacion.txt y sus imágenes PNG.

## Actividad 1: lectura por bloques

Demostración ejecutada: wc -l, head -n 5, tail -n 5, tail -n +495, sed -n '100,110p' y head -n 110 | tail -n 11. tail -n +495 muestra 6 líneas, desde 495 hasta 500 inclusive. Los rangos de sed incluyen ambos extremos.

Ejercicio 1. Dos formas de mostrar las líneas 250 a 260:

```bash
sed -n '250,260p' app.log
head -n 260 app.log | tail -n 11
```

Ambas producen 11 líneas idénticas; se verificó con cmp. Se conservan en salidas/lineas250_260_sed.txt y salidas/lineas250_260_head_tail.txt.

Ejercicio 2. Últimas 50 líneas:

```bash
tail -n 50 app.log > ultimas50.txt
wc -l ultimas50.txt
```

Resultado: 50 líneas.

Ejercicios 3 y 4. División y primera línea de cada bloque:

```bash
split -l 100 app.log bloque_
wc -l bloque_*
for b in bloque_*; do echo "== $b"; head -n 1 "$b"; done
```

Se crearon 5 archivos: bloque_aa a bloque_ae. Cada uno tiene 100 líneas porque 500/100 = 5, sin resto. La concatenación de los bloques reproduce el original.

less app.log permite navegar: espacio avanza, /ERROR busca y q sale. En la ejecución automatizada su salida se redirigió a salidas/lectura_less.txt; la navegación interactiva se puede repetir en una terminal.

Evidencias: 02_lectura_demostracion y 03_lectura_ejercicios.

## Actividad 2: grep y redirecciones

La numeración de la guía repite el ejercicio 4 y empieza en 2; se resolvieron todos los puntos.

Demostración: se guardaron ERROR con > y se agregaron CRITICAL con >> en salidas/errores.txt: 97 líneas. tee guardó 22 logins fallidos. La consulta a un archivo inexistente devuelve 2 y su stderr se conserva en salidas/fallos.txt. La evidencia también prueba -i, -n, -m y -E.

Ejercicio 2. grep -c ERROR app.log y grep -c '\[ERROR\]' app.log dan ambos 78. Aquí ERROR solo aparece como nivel. El segundo patrón es más preciso porque exige los corchetes literales: evita contar la palabra ERROR dentro de un mensaje de otro nivel. Los corchetes se escapan una sola vez dentro de comillas simples.

Ejercicio 3. Excluir DEBUG:

```bash
grep -v '\[DEBUG\]' app.log > salidas/sin_debug.txt
```

Quedan 443 líneas: 500 - 57.

Ejercicio 4, conteo por nivel:

```bash
for n in DEBUG INFO WARN ERROR CRITICAL; do
  echo "$n: $(grep -c "\[$n\]" app.log)"
done > salidas/conteo_niveles.txt
```

```text
DEBUG: 57
INFO: 257
WARN: 89
ERROR: 78
CRITICAL: 19
```

La suma es 500; ERROR + CRITICAL = 97.

Investigación de seguridad. Ranking de IPs con login fallido:

```bash
grep 'Login fallido' app.log |
  grep -oE '[0-9]+(\.[0-9]+){3}' |
  sort | uniq -c | sort -rn > salidas/ips_sospechosas.txt
```

```text
7 45.33.12.9
      7 201.204.33.8
      4 186.15.70.120
      2 10.0.0.17
      1 192.168.1.10
      1 10.0.0.5
```

45.33.12.9 y 201.204.33.8 empatan con 7 fallos; son direcciones externas. 186.15.70.120 tiene 4. Las tres concentran 18 de 22 fallos. 10.x.x.x y 192.168.x.x son privadas. Este ranking describe datos simulados; por sí solo no demuestra un ataque real.

Ejercicio 5. Servicio con más ERROR, tomando el cuarto campo y quitando el PID:

```bash
grep '\[ERROR\]' app.log | awk '{print $4}' |
  cut -d'[' -f1 | sort | uniq -c | sort -rn
```

```text
17 reportes
     17 pagos
     12 auth
     12 api-gateway
     10 inventario
     10 correo
```

Hay empate: pagos y reportes, 17 ERROR cada uno. Si se incluyen CRITICAL, pagos encabeza con 21 eventos. salidas/alertas_por_servicio.txt conserva esa segunda interpretación; el script de reporte usa ERROR o CRITICAL como define su contador de alerta.

Ejercicio 6. Contexto previo a cada CRITICAL:

```bash
grep -n -B 2 '\[CRITICAL\]' app.log > salidas/criticos_contexto.txt
```

Sí se ven advertencias previas. La línea 106 muestra un WARN por reintento a la base de datos y la 107 un CRITICAL de base fuera de línea. Las líneas 368 y 369 repiten una secuencia de reintento y servicio sin respuesta. Otros CRITICAL están precedidos por INFO o DEBUG. La cercanía temporal no garantiza causalidad; el simulador elige los eventos aleatoriamente.

Evidencias: 04_grep_demostracion, 05_grep_ejercicios y todos los archivos en salidas/.

## Actividad 3: seguimiento en tiempo real

Se realizaron pruebas reales con procesos concurrentes. El historial de 500 líneas queda intacto: las nuevas escrituras están en vivo/. Para repetir manualmente, abrir dos terminales desde esta carpeta.

Terminal 1:

```bash
python3 simulador_log.py --archivo vivo/app_vivo.log --tasa 3 --rafagas
```

Terminal 2, opciones de la demostración (detener cada una con Ctrl+C):

```bash
tail -f vivo/app_vivo.log
tail -n 0 -f vivo/app_vivo.log
tail -f vivo/app_vivo.log | grep --line-buffered -E '\[(ERROR|CRITICAL)\]'
tail -f vivo/app_vivo.log | grep --line-buffered CRITICAL | tee salidas/criticos_vivo.txt
```

Ejercicio 1. Se vigiló durante 60 segundos con el script completado:

```bash
bash scripts/vigilar_log.sh vivo/app_vivo.log 60 'Login fallido'
wc -l salidas/logins_vivo.txt
```

Resultado: 11 logins fallidos. La captura original está en capturas/ y su copia identificada en salidas/logins_vivo.txt. Se capturaron además 12 CRITICAL. tail -n 0 evita incluir líneas históricas.

Ejercicio 2. Se mantuvieron simultáneamente dos filtros iguales, con y sin --line-buffered. Mientras seguían activos se midieron sus archivos:

```text
Comparación mientras los filtros siguen ejecutándose (bytes en disco):
t=12.0s: con buffering=0; --line-buffered=192
t=30.0s: con buffering=0; --line-buffered=751
t=55.0s: con buffering=0; --line-buffered=1036
```

Sin --line-buffered, grep acumula la salida cuando escribe hacia un archivo o tubería. Por eso el archivo permanece vacío aunque ya haya coincidencias. Con --line-buffered cada coincidencia se entrega inmediatamente. Terminar un proceso por señal puede perder lo que queda en su buffer; no significa que no ocurrieran eventos.

Rotación. Se ejecutó el simulador a 5 líneas/s, rotando cada 40 líneas durante 18 segundos; ambos tail se iniciaron sobre el mismo archivo vacío antes del generador. Los observadores se mantuvieron varios segundos después de terminar el generador para dar tiempo a reabrir el nombre.

```bash
python3 simulador_log.py --archivo vivo/rotacion.log --tasa 5 --rotar 40 --duracion 18 --semilla 42
tail -n 0 -f vivo/rotacion.log
tail -n 0 -F vivo/rotacion.log
```

En la prueba incluida, salidas/rotacion_descriptor.txt conserva 40 eventos y salidas/rotacion_nombre.txt conserva 82 eventos más 4 avisos de reapertura de tail (86 líneas totales). Los avisos son diagnósticos de la herramienta, no eventos del simulador. tail -f conserva el descriptor del archivo original y deja de recibir líneas cuando se renombra. tail -F sigue el nombre y vuelve a abrir el nuevo archivo. La reapertura puede tardar algunos segundos; no garantiza conservar cada línea si las rotaciones son demasiado rápidas.

En producción se prefiere tail -F porque vuelve a abrir el log por su nombre tras la rotación y continúa el seguimiento.

Ejercicio 3. Formato web, 4 líneas/s durante 10 segundos:

```bash
python3 simulador_log.py --formato web --archivo vivo/web.log --tasa 4
tail -f vivo/web.log | grep --line-buffered -E '" 5[0-9]{2} '
```

Resultado: 39 solicitudes y 4 respuestas 5xx capturadas en salidas/web_5xx_vivo.txt. El patrón exige un código de tres cifras que empieza en 5 después del cierre de comillas de la solicitud.

Ejercicio 4. Se ejecutó watch con intervalo de 2 s durante 8 s en una pseudoterminal. El registro original con secuencias de control está en evidencias/watch_terminal.raw. Código 124 corresponde al límite de tiempo del ensayo.

```bash
watch -n 2 "grep -c ERROR vivo/app_vivo.log"
```

Evidencias: 06_vivo_logins_criticos, 07_buffering, 08_rotacion, 09_web y 12_vigilancia_60s.

## Actividad 4: rango de tiempo

La comparación lexicográfica funciona para AAAA-MM-DD HH:MM:SS con campos de ancho fijo y la misma zona horaria. Se compara fecha y hora completas para admitir cruces de medianoche.

Ejercicio 1. Ventana elegida, inicio incluido y final excluido: 2026-11-02 07:33:17 a 2026-11-02 07:43:17.

```bash
awk -v d='2026-11-02 07:33:17' -v h='2026-11-02 07:43:17' \
  '$3 == "[ERROR]" && ($1" "$2) >= d && ($1" "$2) < h' \
  app.log > salidas/ventana.txt
```

Resultado: 24 ERROR; la ventana completa contiene 201 eventos de todos los niveles. Para responder qué pasó entre esas horas con un solo comando, quitar la condición del nivel:

```bash
awk -v d='2026-11-02 07:33:17' -v h='2026-11-02 07:43:17' \
  '($1" "$2) >= d && ($1" "$2) < h' app.log
```

La demostración de últimos cinco minutos usó date -d (con alternativa date -v para macOS) y guardó 96 líneas en salidas/ultimos5min.txt al momento de su ejecución. Ese resultado cambia al ejecutar el comando a otra hora. El generador en lote suma intervalos aleatorios: su última marca puede quedar ligeramente por delante del reloj; se conservó el filtro literal de la guía, que solo establece un límite inferior.

Ejercicio 2. Errores por minuto:

```bash
awk '$3 == "[ERROR]" {print $1, substr($2,1,5)}' app.log |
  sort | uniq -c | sort -rn
```

El minuto con más ERROR fue 2026-11-02 07:57: 13 eventos. De ellos, 13 corresponden a posiciones de ráfaga y 0 a posiciones normales. Sí coincide con una ráfaga. Se comprobó contra la regla del simulador en modo lote: i % 125 >= 100, con i comenzando en cero. Los datos están en salidas/picos_rafagas.csv.

Se incluye la fecha en el agrupamiento para no mezclar el mismo minuto de días diferentes. sort antes de uniq reúne las claves aunque el archivo no esté ordenado.

Ejercicio 3. En web.log, DD/Mes/AAAA no coloca primero el año y los meses son abreviaturas. Por ejemplo, 31/Oct/2026 se ordena después de 01/Nov/2026 como texto, aunque ocurrió antes. La solución es interpretar el mes y la zona horaria, convertir cada fecha a un timestamp numérico o a AAAA-MM-DD HH:MM:SS normalizado a una zona común y comparar entonces. En Python se puede usar datetime.strptime(fecha, '%d/%b/%Y:%H:%M:%S %z') con locale de meses en inglés. La zona -0600 del generador web es fija; el análisis debe respetarla.

Evidencia: 10_tiempo y salidas/ventana_limites.txt.

## Actividad 5: scripts completados

scripts/reporte_log.sh resuelve los seis TODO: valida existencia y lectura, cuenta niveles, clasifica los cinco servicios con más ERROR o CRITICAL, clasifica IPs con login fallido, muestra los cinco CRITICAL más recientes en orden de archivo y aplica el umbral. Los reportes incluyen la firma Centinela de logs y nombres únicos para no sobrescribir ejecuciones en el mismo segundo.

```bash
bash scripts/reporte_log.sh app.log 50
echo $?
bash scripts/reporte_log.sh app.log 1000
echo $?
bash scripts/reporte_log.sh no_existe.log
echo $?
```

Resultados comprobados: 97 >= 50 devuelve ALERTA y código 2; 97 < 1000 devuelve OK y código 0; archivo inexistente devuelve código 1 por stderr. Umbral inválido devuelve 64. El umbral igual al número de errores también devuelve 2. Se incluyen reportes en reportes/.

scripts/vigilar_log.sh valida archivo, segundos enteros positivos y expresión regular. Conserva tail -n 0 -F, grep --line-buffered y tee, y termina sus procesos propios al finalizar o recibir una señal. No depende de timeout. Emplea FIFO en el temporal Linux porque el filesystem de Windows de esta carpeta no permite crearlos; las capturas finales quedan en capturas/. Evita pkill, que podría afectar otras vigilancias de la misma sesión.

```bash
bash scripts/vigilar_log.sh vivo/app_vivo.log 30 'Login fallido'
```

La prueba de 60 s dejó una captura con líneas. Las 10 pruebas de scripts pasaron: límites de umbral, datos vacíos, ausencia de coincidencias, rutas con espacios, parámetros inválidos, formato web, nombres únicos, filtro de líneas nuevas y limpieza de hijos al terminar. Registro: evidencias/13_pruebas_scripts.txt.

Reto opcional implementado: reporte web por código HTTP y alerta por 5xx:

```bash
bash scripts/reporte_log.sh --web vivo/web.log 2
```

No se modifica cron. Para programarlo manualmente, se propone la siguiente entrada, adaptando la ruta absoluta y escapando los espacios dentro del comando:

```text
*/5 * * * * cd '/ruta/absoluta/tallerDos' && bash scripts/reporte_log.sh app.log 50
```

## Evidencias y entrega

evidencias/ contiene registros .txt de comandos y salidas reales, y versiones PNG renderizadas de esos registros. Las imágenes están identificadas como renderizaciones: no son screenshots de una ventana gráfica de terminal. El registro .raw conserva la sesión de watch. Para cumplir literalmente el requisito de screenshots, tomar capturas directas de la terminal al repetir los checkpoints indicados; los comandos y resultados ya están preparados.

El índice evidencias/indice.html permite revisar los registros y sus imágenes. Cada imagen indica su fuente .txt y se divide en páginas cuando es larga. La solución explica todos los checkpoints; los scripts Bash originales escritos para la actividad se encuentran juntos en scripts/.

La guía solicita dos enlaces de OneDrive: uno para salidas/ y otro para scripts/. Ambas carpetas están dentro de la ruta local de OneDrive del proyecto. Falta crear sus enlaces con Compartir > Copiar vínculo en OneDrive y pegarlos en la entrega; una ruta local no es un enlace compartido y desde esta sesión no se verificó sincronización ni se publicaron archivos.

Material consultado: material_original/Taller 2.pdf, páginas 1 a 9; simulador_log.py entregado en el ZIP complementario. Los resultados numéricos provienen de los archivos incluidos.
