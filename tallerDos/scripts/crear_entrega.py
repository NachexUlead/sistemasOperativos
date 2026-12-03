#!/usr/bin/env python3
"""Crea solución, PDF, índice HTML y ZIP desde las evidencias existentes.

Python estándar basta para documentos y ZIP. Pillow es opcional para las
imágenes de los registros: python3 -m pip install Pillow
No ejecuta otra vez los experimentos ni modifica el historial.
"""
from collections import Counter
from html import escape
from pathlib import Path
import csv
import re
import textwrap
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent


def leer(nombre):
    return (ROOT / nombre).read_text(encoding='utf-8')


def contar(nombre):
    return len(leer(nombre).splitlines())


def informe():
    lineas = leer('app.log').splitlines()
    niveles = Counter(l.split()[2].strip('[]') for l in lineas)
    limites = leer('salidas/ventana_limites.txt').splitlines()
    desde, hasta = [l.split(': ', 1)[1] for l in limites]
    with (ROOT / 'salidas/picos_rafagas.csv').open() as f:
        pico = next(csv.DictReader(f))
    descriptor = sum(bool(re.match(r'^\d{4}-', l)) for l in leer('salidas/rotacion_descriptor.txt').splitlines())
    nombre = sum(bool(re.match(r'^\d{4}-', l)) for l in leer('salidas/rotacion_nombre.txt').splitlines())
    avisos = contar('salidas/rotacion_nombre.txt') - nombre
    texto = f'''# Taller dos: análisis y vigilancia de logs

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

Resultado: {len(lineas)} líneas. Primera fecha: {lineas[0][:19]}; última: {lineas[-1][:19]}. La semilla reproduce la secuencia de mensajes con la misma versión de Python; las fechas dependen del momento de ejecución. Por ello se conserva app.log, sin sobrescribirlo con el ejercicio en vivo.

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

Resultado: {contar('ultimas50.txt')} líneas.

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

Demostración: se guardaron ERROR con > y se agregaron CRITICAL con >> en salidas/errores.txt: {contar('salidas/errores.txt')} líneas. tee guardó {contar('salidas/logins.txt')} logins fallidos. La consulta a un archivo inexistente devuelve 2 y su stderr se conserva en salidas/fallos.txt. La evidencia también prueba -i, -n, -m y -E.

Ejercicio 2. grep -c ERROR app.log y grep -c '\\[ERROR\\]' app.log dan ambos {niveles['ERROR']}. Aquí ERROR solo aparece como nivel. El segundo patrón es más preciso porque exige los corchetes literales: evita contar la palabra ERROR dentro de un mensaje de otro nivel. Los corchetes se escapan una sola vez dentro de comillas simples.

Ejercicio 3. Excluir DEBUG:

```bash
grep -v '\\[DEBUG\\]' app.log > salidas/sin_debug.txt
```

Quedan {contar('salidas/sin_debug.txt')} líneas: 500 - {niveles['DEBUG']}.

Ejercicio 4, conteo por nivel:

```bash
for n in DEBUG INFO WARN ERROR CRITICAL; do
  echo "$n: $(grep -c "\\[$n\\]" app.log)"
done > salidas/conteo_niveles.txt
```

```text
{leer('salidas/conteo_niveles.txt').strip()}
```

La suma es 500; ERROR + CRITICAL = 97.

Investigación de seguridad. Ranking de IPs con login fallido:

```bash
grep 'Login fallido' app.log |
  grep -oE '[0-9]+(\\.[0-9]+){{3}}' |
  sort | uniq -c | sort -rn > salidas/ips_sospechosas.txt
```

```text
{leer('salidas/ips_sospechosas.txt').strip()}
```

45.33.12.9 y 201.204.33.8 empatan con 7 fallos; son direcciones externas. 186.15.70.120 tiene 4. Las tres concentran 18 de 22 fallos. 10.x.x.x y 192.168.x.x son privadas. Este ranking describe datos simulados; por sí solo no demuestra un ataque real.

Ejercicio 5. Servicio con más ERROR, tomando el cuarto campo y quitando el PID:

```bash
grep '\\[ERROR\\]' app.log | awk '{{print $4}}' |
  cut -d'[' -f1 | sort | uniq -c | sort -rn
```

```text
{leer('salidas/errores_por_servicio.txt').strip()}
```

Hay empate: pagos y reportes, 17 ERROR cada uno. Si se incluyen CRITICAL, pagos encabeza con 21 eventos. salidas/alertas_por_servicio.txt conserva esa segunda interpretación; el script de reporte usa ERROR o CRITICAL como define su contador de alerta.

Ejercicio 6. Contexto previo a cada CRITICAL:

```bash
grep -n -B 2 '\\[CRITICAL\\]' app.log > salidas/criticos_contexto.txt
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
tail -f vivo/app_vivo.log | grep --line-buffered -E '\\[(ERROR|CRITICAL)\\]'
tail -f vivo/app_vivo.log | grep --line-buffered CRITICAL | tee salidas/criticos_vivo.txt
```

Ejercicio 1. Se vigiló durante 60 segundos con el script completado:

```bash
bash scripts/vigilar_log.sh vivo/app_vivo.log 60 'Login fallido'
wc -l salidas/logins_vivo.txt
```

Resultado: {contar('salidas/logins_vivo.txt')} logins fallidos. La captura original está en capturas/ y su copia identificada en salidas/logins_vivo.txt. Se capturaron además {contar('salidas/criticos_vivo.txt')} CRITICAL. tail -n 0 evita incluir líneas históricas.

Ejercicio 2. Se mantuvieron simultáneamente dos filtros iguales, con y sin --line-buffered. Mientras seguían activos se midieron sus archivos:

```text
{leer('evidencias/07_buffering.txt').strip()}
```

Sin --line-buffered, grep acumula la salida cuando escribe hacia un archivo o tubería. Por eso el archivo permanece vacío aunque ya haya coincidencias. Con --line-buffered cada coincidencia se entrega inmediatamente. Terminar un proceso por señal puede perder lo que queda en su buffer; no significa que no ocurrieran eventos.

Rotación. Se ejecutó el simulador a 5 líneas/s, rotando cada 40 líneas durante 18 segundos; ambos tail se iniciaron sobre el mismo archivo vacío antes del generador. Los observadores se mantuvieron varios segundos después de terminar el generador para dar tiempo a reabrir el nombre.

```bash
python3 simulador_log.py --archivo vivo/rotacion.log --tasa 5 --rotar 40 --duracion 18 --semilla 42
tail -n 0 -f vivo/rotacion.log
tail -n 0 -F vivo/rotacion.log
```

En la prueba incluida, salidas/rotacion_descriptor.txt conserva {descriptor} eventos y salidas/rotacion_nombre.txt conserva {nombre} eventos más {avisos} avisos de reapertura de tail ({nombre+avisos} líneas totales). Los avisos son diagnósticos de la herramienta, no eventos del simulador. tail -f conserva el descriptor del archivo original y deja de recibir líneas cuando se renombra. tail -F sigue el nombre y vuelve a abrir el nuevo archivo. La reapertura puede tardar algunos segundos; no garantiza conservar cada línea si las rotaciones son demasiado rápidas.

En producción se prefiere tail -F porque vuelve a abrir el log por su nombre tras la rotación y continúa el seguimiento.

Ejercicio 3. Formato web, 4 líneas/s durante 10 segundos:

```bash
python3 simulador_log.py --formato web --archivo vivo/web.log --tasa 4
tail -f vivo/web.log | grep --line-buffered -E '" 5[0-9]{{2}} '
```

Resultado: {contar('vivo/web.log')} solicitudes y {contar('salidas/web_5xx_vivo.txt')} respuestas 5xx capturadas en salidas/web_5xx_vivo.txt. El patrón exige un código de tres cifras que empieza en 5 después del cierre de comillas de la solicitud.

Ejercicio 4. Se ejecutó watch con intervalo de 2 s durante 8 s en una pseudoterminal. El registro original con secuencias de control está en evidencias/watch_terminal.raw. Código 124 corresponde al límite de tiempo del ensayo.

```bash
watch -n 2 "grep -c ERROR vivo/app_vivo.log"
```

Evidencias: 06_vivo_logins_criticos, 07_buffering, 08_rotacion, 09_web y 12_vigilancia_60s.

## Actividad 4: rango de tiempo

La comparación lexicográfica funciona para AAAA-MM-DD HH:MM:SS con campos de ancho fijo y la misma zona horaria. Se compara fecha y hora completas para admitir cruces de medianoche.

Ejercicio 1. Ventana elegida, inicio incluido y final excluido: {desde} a {hasta}.

```bash
awk -v d='{desde}' -v h='{hasta}' \\
  '$3 == "[ERROR]" && ($1" "$2) >= d && ($1" "$2) < h' \\
  app.log > salidas/ventana.txt
```

Resultado: {contar('salidas/ventana.txt')} ERROR; la ventana completa contiene {contar('salidas/eventos_ventana.txt')} eventos de todos los niveles. Para responder qué pasó entre esas horas con un solo comando, quitar la condición del nivel:

```bash
awk -v d='{desde}' -v h='{hasta}' \\
  '($1" "$2) >= d && ($1" "$2) < h' app.log
```

La demostración de últimos cinco minutos usó date -d (con alternativa date -v para macOS) y guardó {contar('salidas/ultimos5min.txt')} líneas en salidas/ultimos5min.txt al momento de su ejecución. Ese resultado cambia al ejecutar el comando a otra hora. El generador en lote suma intervalos aleatorios: su última marca puede quedar ligeramente por delante del reloj; se conservó el filtro literal de la guía, que solo establece un límite inferior.

Ejercicio 2. Errores por minuto:

```bash
awk '$3 == "[ERROR]" {{print $1, substr($2,1,5)}}' app.log |
  sort | uniq -c | sort -rn
```

El minuto con más ERROR fue {pico['Minuto']}: {pico['Errores']} eventos. De ellos, {pico['Errores_en_rafaga']} corresponden a posiciones de ráfaga y {pico['Errores_fuera_de_rafaga']} a posiciones normales. Sí coincide con una ráfaga. Se comprobó contra la regla del simulador en modo lote: i % 125 >= 100, con i comenzando en cero. Los datos están en salidas/picos_rafagas.csv.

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
'''
    (ROOT / 'SOLUCION.md').write_text(texto, encoding='utf-8')
    return texto


def pdf_markdown(texto):
    """PDF A4 paginado con fuentes integradas; no requiere conversores."""
    objetos = [b'<< /Type /Catalog /Pages 2 0 R >>', b'',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>']
    paginas, ordenes, y = [], [], 785
    codigo = False

    def literal(s):
        return s.encode('cp1252', 'replace').replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')

    def cerrar():
        nonlocal ordenes, y
        ordenes.append(b'BT /F1 9 Tf 48 30 Td (Centinela de logs | Taller dos | ' + str(len(paginas)+1).encode() + b') Tj ET')
        contenido = b'\n'.join(ordenes)
        pid = len(objetos) + 1
        paginas.append(pid)
        objetos.extend([
            f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> /Contents {pid+1} 0 R >>'.encode(),
            f'<< /Length {len(contenido)} >>\nstream\n'.encode() + contenido + b'\nendstream'])
        ordenes, y = [], 785

    for linea in texto.splitlines():
        if linea.startswith('```'):
            codigo = not codigo
            y -= 5
            continue
        titulo = linea.startswith('#') and not codigo
        fuente = 'F3' if codigo else 'F2' if titulo else 'F1'
        tamano = 15 if linea.startswith('# ') and titulo else 12 if titulo else 8 if codigo else 10
        ancho = 98 if codigo else 75 if titulo else 92
        contenido = re.sub(r'^#+ ', '', linea) if titulo else linea
        if not contenido:
            y -= 7
            continue
        partes = textwrap.wrap(contenido, width=ancho, replace_whitespace=not codigo,
                              drop_whitespace=not codigo, break_long_words=True) or ['']
        espacio = tamano + 4
        if titulo and y - espacio * (len(partes)+2) < 56:
            cerrar()
        for parte in partes:
            if y - espacio < 52:
                cerrar()
            color = '0.08 0.28 0.36' if titulo else '0.1 0.12 0.15'
            ordenes.append(f'{color} rg BT /{fuente} {tamano} Tf 48 {y} Td '.encode() + b'(' + literal(parte) + b') Tj ET')
            y -= espacio
    if ordenes:
        cerrar()
    objetos[1] = f'<< /Type /Pages /Count {len(paginas)} /Kids [{" ".join(f"{p} 0 R" for p in paginas)}] >>'.encode()
    salida, offsets = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), [0]
    for i, obj in enumerate(objetos, 1):
        offsets.append(len(salida))
        salida.extend(f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n')
    inicio = len(salida)
    salida.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]:
        salida.extend(f'{offset:010d} 00000 n \n'.encode())
    salida.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{inicio}\n%%EOF\n'.encode())
    (ROOT / 'SOLUCION.pdf').write_bytes(salida)
    print(f'SOLUCION.pdf: {len(paginas)} páginas')


def imagenes_e_indice():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        Image = None
        print('Pillow no disponible: se conservan los PNG existentes.')
    if Image:
        fuente = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 18)
        titulo = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 20)
        for archivo in sorted((ROOT / 'evidencias').glob('[0-9][0-9]_*.txt')):
            filas = []
            for linea in archivo.read_text(encoding='utf-8').splitlines():
                filas.extend(textwrap.wrap(linea.expandtabs(4), width=112, replace_whitespace=False,
                                           drop_whitespace=False) or [''])
            for i in range(0, len(filas), 40):
                pagina = filas[i:i+40]
                img = Image.new('RGB', (1280, 155 + 25*len(pagina)), '#101c28')
                d = ImageDraw.Draw(img)
                d.rectangle((0, 0, 1280, 105), fill='#193748')
                d.text((24, 16), 'CENTINELA DE LOGS | EVIDENCIA DE EJECUCIÓN', font=titulo, fill='#e6f5ff')
                d.text((24, 49), 'Registro real renderizado; no screenshot de una terminal gráfica.', font=fuente, fill='#b7d8e5')
                d.text((24, 78), f'{archivo.name} | parte {i//40+1}', font=fuente, fill='#b7d8e5')
                for j, fila in enumerate(pagina):
                    d.text((24, 124+j*25), fila, font=fuente,
                           fill='#78d8ad' if fila.startswith('$ ') else '#e4e9ee')
                img.save(archivo.with_name(f'{archivo.stem}_{i//40+1:02d}.png'))
    contenido = ['<!doctype html><html lang="es"><meta charset="utf-8"><title>Evidencias — Taller dos</title>',
                 '<style>body{font:17px system-ui;background:#edf3f6;color:#173447;max-width:1100px;margin:40px auto;padding:20px}img{max-width:100%;margin:10px 0}section{background:white;padding:25px;margin:25px 0;border-radius:12px}a{color:#06707c}</style>',
                 '<h1>Centinela de logs · Evidencias</h1><p>Comandos y salidas reales de los cinco checkpoints. Los PNG son renderizaciones de los registros .txt; no son screenshots de una ventana gráfica. Para la entrega literal, añadir capturas directas al repetir los comandos.</p>',
                 '<p><a href="../SOLUCION.pdf">Abrir solución PDF</a> · <a href="../SOLUCION.md">Solución editable</a> · <a href="watch_terminal.raw">Registro de watch</a></p>']
    for archivo in sorted((ROOT / 'evidencias').glob('[0-9][0-9]_*.txt')):
        contenido.append(f'<section><h2>{escape(archivo.stem)}</h2><p><a href="{escape(archivo.name)}">Registro completo .txt</a></p>')
        for img in sorted(archivo.parent.glob(archivo.stem + '_*.png')):
            contenido.append(f'<a href="{escape(img.name)}"><img loading="lazy" alt="Registro {escape(archivo.stem)}" src="{escape(img.name)}"></a>')
        contenido.append('</section>')
    contenido.append('</html>')
    (ROOT / 'evidencias/indice.html').write_text('\n'.join(contenido), encoding='utf-8')


def zip_entrega():
    destino = ROOT / 'entrega_taller_dos.zip'
    with ZipFile(destino, 'w', ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob('*')):
            if p.is_file() and p != destino and '__pycache__' not in p.parts and not p.name.startswith('.'):
                z.write(p, Path('tallerDos') / p.relative_to(ROOT))
    print(f'Entrega: {destino.name}')


if __name__ == '__main__':
    pdf_markdown(informe())
    imagenes_e_indice()
    zip_entrega()
