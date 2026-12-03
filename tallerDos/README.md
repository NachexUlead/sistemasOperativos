# Taller dos — Centinela de logs

Abre **SOLUCION.pdf** para leer las respuestas de las cinco actividades y **evidencias/indice.html** para revisar las pruebas. SOLUCION.md conserva el texto editable.

## Contenido

| Ruta | Contenido |
| --- | --- |
| material_original/ | Guía PDF y ZIP complementario originales |
| simulador_log.py | Simulador extraído sin modificar |
| app.log | Historial de 500 líneas, semilla 42, con ráfagas |
| bloque_aa ... bloque_ae | Cinco bloques de 100 líneas |
| ultimas50.txt | Últimas 50 líneas del historial |
| salidas/ | Filtros, conteos, rankings, ventana de tiempo y monitoreo |
| scripts/ | Dos scripts Bash completos, reproducción y validación |
| reportes/ | Reportes de aplicación y formato web |
| capturas/ | Captura de 60 segundos del script de vigilancia |
| vivo/ | Logs y mensajes del simulador de las pruebas en vivo |
| evidencias/ | Registros reales .txt, imágenes renderizadas PNG e índice |
| entrega_taller_dos.zip | Paquete completo de la entrega |

## Usar los scripts

Desde esta carpeta, en Bash de Linux/WSL, macOS o Git Bash con Python 3.8 o superior:

```bash
bash scripts/reporte_log.sh app.log 50
echo "Código de salida: $?"
bash scripts/reporte_log.sh --web vivo/web.log 2
```

El reporte devuelve 0 si queda debajo del umbral, 2 si lo alcanza o supera, 1 si el archivo no se puede leer, 64 si los argumentos son inválidos y 3 si falla la preparación o escritura de salida. ERROR y CRITICAL cuentan juntos; en modo web cuentan los 5xx. No es un fallo que la prueba con umbral 50 devuelva 2.

Para vigilancia, abrir dos terminales. Primera:

```bash
python3 simulador_log.py --archivo vivo/app_vivo.log --tasa 5 --rafagas
```

Segunda:

```bash
bash scripts/vigilar_log.sh vivo/app_vivo.log 30 'Login fallido'
```

El script guarda coincidencias nuevas en capturas/, sigue la rotación y termina solo. No usa timeout ni pkill. Usa FIFO temporales en `${TMPDIR:-/tmp}`; en WSL se requiere un temporal en el filesystem Linux, pues /mnt/c puede no admitir FIFO. Un Ctrl+C devuelve 130; una señal TERM, 143.

## Reproducir y verificar

Las siguientes órdenes sobrescriben los resultados de los ejercicios. El recorrido completo dura aproximadamente 65 segundos; cada reporte y captura conserva un nombre único. Para mantener una entrega histórica coherente, ejecutar primero los experimentos y después reconstruir documentos e imágenes.

```bash
python3 scripts/ejecutar_actividades.py
python3 scripts/probar_scripts.py
python3 scripts/crear_entrega.py
```

También se puede usar `--solo-estaticas` o `--solo-vivo` en ejecutar_actividades.py. Python estándar basta para simulador, ejercicios, pruebas, PDF y ZIP. Las imágenes PNG requieren Pillow y una fuente DejaVu instalada en Linux; si falta Pillow se conservan las imágenes entregadas. La prueba de watch usa herramientas Linux/WSL (`script`, `watch`, `timeout`); el script de vigilancia no depende de ellas. La validación de hijos mediante /proc es específica de Linux/WSL. Los Bash usan grep con --line-buffered, disponible en el entorno probado. No se verificó ejecución en macOS ni Git Bash.

La semilla fija los mensajes, pero no las fechas: el simulador toma la hora actual. Los filtros temporales se ajustan automáticamente al historial nuevo. El archivo app.log permanece separado del monitoreo en vivo.

## Requisitos de entrega pendientes de acción manual

La guía exige screenshots. Se incluyen PNG renderizados fielmente desde las salidas reales y sus registros originales, identificados como tales; no son capturas directas de una ventana gráfica. Para cumplir literalmente, ejecutar los comandos de cada checkpoint y tomar screenshots de la terminal. Los registros 01 a 13 y SOLUCION.md indican qué mostrar.

La guía también pide enlaces compartidos de OneDrive de **salidas/** y **scripts/**. Ambas carpetas están preparadas bajo la ruta local de OneDrive. Crear los dos enlaces con **Compartir → Copiar vínculo** y pegarlos en la entrega. No se publicaron archivos ni se comprobó su sincronización desde esta sesión.

La firma solicitada es **CENTINELA DE LOGS | observar, contar, explicar**, presente en los scripts, reportes y evidencias. No se instaló ninguna tarea cron ni se cambió configuración del sistema.
