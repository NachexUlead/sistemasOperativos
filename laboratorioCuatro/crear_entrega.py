"""Valida resultados originales, genera informe académico y empaqueta sin los CSV gigantes."""
from datetime import datetime
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether

import procesar_resultados

ROOT = Path(__file__).resolve().parent


def validate():
    versions = {name: version(name) for name in ['pandas', 'numpy', 'matplotlib', 'reportlab', 'PyMuPDF', 'nbformat']}
    (ROOT / 'evidencias/versiones.json').write_text(json.dumps(versions, indent=2), encoding='utf-8')
    expected = {f'{label}_{mode}' for label in ['0p2gb', '20gb', '50gb'] for mode in ['full', 'chunks']}
    found = {p.parent.name for p in (ROOT / 'evidencias').glob('*/ejecucion.json')}
    if found != expected:
        raise RuntimeError(f'Faltan corridas originales: {expected-found}; inesperadas: {found-expected}')
    # El registro de salida precede a los cinco segundos finales del monitor.
    # Esperar su cierre evita empaquetar un CSV mientras sigue escribiéndose.
    for label in expected:
        marker = ROOT / 'evidencias' / label / 'monitor.detener'
        deadline = time.monotonic()+30
        while not marker.exists():
            if time.monotonic() > deadline:
                raise RuntimeError(f'El monitor no terminó: {label}')
            time.sleep(.25)
    time.sleep(2)
    for label in ['0p2gb_chunks', '0p2gb_full', '20gb_chunks', '50gb_chunks']:
        case = json.loads((ROOT / 'evidencias' / label / 'ejecucion.json').read_text())
        if not case['success']:
            raise RuntimeError(f'El análisis no terminó: {label}')
    for label in ['20gb_full', '50gb_full']:
        case = json.loads((ROOT / 'evidencias' / label / 'ejecucion.json').read_text())
        if not case['success'] and case['systemd'].get('Result') != 'oom-kill':
            raise RuntimeError(f'Fallo ajeno a memoria que requiere revisión: {label}')
    integrity = {}
    for name in ['generar_dataset.py', 'analizar_datos.py']:
        source = (ROOT / name).read_bytes()
        assert source == (ROOT / 'material_original' / name).read_bytes()
        integrity[name] = hashlib.sha256(source).hexdigest()
    (ROOT / 'evidencias/integridad_originales.json').write_text(json.dumps(integrity, indent=2))
    tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                           cwd=ROOT, capture_output=True, text=True)
    (ROOT / 'evidencias/pruebas.txt').write_text(tests.stdout + tests.stderr, encoding='utf-8')
    if tests.returncode:
        raise RuntimeError('Fallaron las verificaciones; consulte evidencias/pruebas.txt.')
    summary, series = procesar_resultados.prepare()
    procesar_resultados.plots(summary, series)
    procesar_resultados.notebook()
    return summary


def create_report(summary):
    environment = json.loads((ROOT / 'evidencias/entorno.json').read_text())
    mem = {line.split(':')[0]: int(line.split()[1]) for line in environment['meminfo'].splitlines()}
    styles = {
        'body': ParagraphStyle('body', fontName='Times-Roman', fontSize=12, leading=24,
                              firstLineIndent=36, allowWidows=0, allowOrphans=0),
        'h1': ParagraphStyle('h1', fontName='Times-Bold', fontSize=12, leading=24,
                            alignment=TA_CENTER, keepWithNext=True),
        'h2': ParagraphStyle('h2', fontName='Times-Bold', fontSize=12, leading=24, keepWithNext=True),
        'number': ParagraphStyle('number', fontName='Times-Bold', fontSize=12, leading=24, keepWithNext=True),
        'caption': ParagraphStyle('caption', fontName='Times-Italic', fontSize=12, leading=24, keepWithNext=True),
        'cell': ParagraphStyle('cell', fontName='Times-Roman', fontSize=12, leading=15),
        'note': ParagraphStyle('note', fontName='Times-Roman', fontSize=12, leading=24),
    }
    story, text_copy = [], []

    def p(text, style='body'):
        story.append(Paragraph(escape(text), styles[style]))
        text_copy.append(text + '\n')

    def table(number, title, rows, widths, note):
        story.append(Paragraph(f'Tabla {number}', styles['number']))
        story.append(Paragraph(escape(title), styles['caption']))
        data = [[Paragraph(escape(str(value)), styles['cell']) for value in row] for row in rows]
        item = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
        item.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                 ('LINEABOVE', (0, 0), (-1, 0), .75, colors.black),
                                 ('LINEBELOW', (0, 0), (-1, 0), .5, colors.black),
                                 ('LINEBELOW', (0, -1), (-1, -1), .75, colors.black),
                                 ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                                 ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5)]))
        story.extend([item, Paragraph('<i>Nota.</i> ' + escape(note), styles['note']), Spacer(1, 24)])
        text_copy.extend([f'Tabla {number}. {title}\n'] + [' | '.join(map(str, row)) for row in rows] + [note+'\n'])

    def figure(number, title, filename, height, note):
        story.append(Paragraph(f'Figura {number}', styles['number']))
        story.append(Paragraph(escape(title), styles['caption']))
        story.append(Image(str(ROOT / 'analisis' / filename), width=468, height=height))
        story.extend([Paragraph('<i>Nota.</i> ' + escape(note), styles['note']), Spacer(1, 24)])
        text_copy.append(f'Figura {number}. {title}. {note}\n')

    def row(size, mode):
        return summary[(summary.size_gb == size) & (summary['mode'] == mode)].iloc[0]

    def number(value, decimals=2):
        return f'{value:.{decimals}f}' if pd.notna(value) else 'No estimable'

    p('Laboratorio 4: uso de memoria y procesamiento de datos', 'h1')
    p('Este trabajo responde qué ocurre cuando se intenta analizar un archivo mayor que la RAM disponible '
      'y cómo resolverlo sin ampliar la memoria física. Se ejecutaron los scripts originales del docente '
      'en Linux sobre WSL2, comparando la carga completa del CSV con bloques de 100 000 registros. '
      'La consulta filtra unidades mayores o iguales a 10, calcula unidades por precio unitario y suma '
      'los importes por región y categoría.')
    p(f'Se utilizó Python {environment["python"].split()[0]} y pandas {version("pandas")}. '
      'Las versiones de las dependencias y los datos del entorno se incluyen con las evidencias.')
    p('Método y entorno', 'h1')
    p(f'La máquina Linux expuso {mem["MemTotal"]/1024**2:.2f} GiB de RAM y '
      f'{mem["SwapTotal"]/1024**2:.2f} GiB de swap. Cada análisis se ejecutó en un servicio '
      'de usuario con un máximo de 6 GiB de memoria y 1 GiB de swap, usando cgroup v2. '
      'El límite se aplica al grupo del análisis: una terminación OOM no demuestra que Windows ni '
      'todo Linux hayan agotado la RAM. El monitor permaneció fuera de ese grupo.')
    p('Se generaron tres archivos reales: 200 MB de control, 20 GB y 50 GB, en unidades decimales. '
      'El generador original solo admite 20 a 50 GB en --size-gb; para el control se utilizó --demo-mb 200. '
      'Escribe bloques de aproximadamente 4 MiB y renueva las filas cada unos 128 MiB, por lo que su '
      'memoria no crece con el tamaño total. Los CSV se guardaron en Linux fuera de OneDrive; '
      'los manifiestos conservan sus tamaños, filas y ruta real.')
    p('Los originales se preservaron sin cambios, con hashes SHA-256. Dos envoltorios registran PID, '
      'los 42 importes agrupados y el patrón emitido por el generador, sin cambiar la consulta. '
      'El modo full empleó --force únicamente dentro del servicio limitado. No se cambió el swap del sistema '
      'ni se limpió la caché global. Se realizó una corrida por condición.')
    story.append(PageBreak())
    p('Herramientas y significado de las mediciones', 'h1')
    p('Se comenzó a monitorear 10 segundos antes de cada análisis y se continuó 5 segundos después. '
      'La Tabla 1 resume los cuatro comandos solicitados. Además se guardaron métricas numéricas '
      'cada segundo desde /proc y desde el cgroup para evitar depender de unidades humanas redondeadas.')
    table(1, 'Comandos de observación en Linux', [
        ['Comando', 'Qué permite observar'],
        ['vmstat 1', 'r/b: procesos ejecutables/bloqueados; swpd: swap ocupado; si/so: tasas de entrada/salida de swap; bi/bo: E/S; us/sy/wa: CPU y espera.'],
        ['free -h', 'RAM y swap total, utilizada y disponible. available estima lo aprovechable sin swapping; no equivale a la columna free.'],
        ['top', 'PID, CPU, VIRT, RES y SHR; permite relacionar el analizador con su memoria residente. Se registró en modo batch.'],
        ['cat /proc/pressure/memory', 'PSI some: al menos una tarea detenida por presión; full: todas las tareas no ociosas detenidas simultáneamente.']], [132, 336],
        'vmstat y presión: cada segundo; free y top: cada 10 segundos. La primera fila de vmstat resume desde el arranque y no se interpreta como tasa del intervalo.')
    p('VIRT representa direcciones virtuales, no RAM. RSS cuenta páginas residentes, incluidas las '
      'compartidas; MemoryPeak registra cargos del cgroup y puede incluir caché recuperable. '
      'Swap ocupado no prueba actividad actual. Las tasas se calcularon por diferencias de pswpin/pswpout '
      'con páginas de 4096 bytes. Los fallos mayores pueden exigir leer archivos y no prueban swapping.')
    story.append(PageBreak())
    p('Resultados experimentales', 'h1')
    p('La Tabla 2 compara las seis ejecuciones. Los fallos conservan su estado real; no se presentan '
      'como análisis completados. La duración del servicio excluye los 10 segundos de línea base '
      'y los 5 segundos posteriores de monitoreo.')
    result_rows = [['CSV (GB)', 'Modo', 'Estado', 'Tiempo (s)', 'RSS (MiB)', 'Swap grupo (MiB)']]
    for item in summary.itertuples():
        result_rows.append([f'{item.size_gb:g}', item.mode, 'Completó' if item.success else item.termination,
                            f'{item.wall_s:.1f}', f'{item.process_rss_peak_mib:.1f}', f'{item.cgroup_swap_peak_mib:.1f}'])
    table(2, 'Duración y picos de memoria de las ejecuciones originales', result_rows,
          [62, 58, 77, 72, 91, 108],
          'RSS de corridas completas: getrusage. RSS de procesos terminados por OOM: máximo muestreado cada segundo, cota inferior del pico real. '
          'Swap del grupo: máximo conservado por systemd. OOM significa terminación por falta de memoria dentro del límite asignado.')
    figure(1, 'Comparación de memoria residente y duración', 'comparacion.png', 174,
           'Las barras OOM corresponden a intentos fallidos; su menor duración no representa mayor rendimiento. '
           'El archivo completo de 50 GB supera también los aproximadamente 23 GiB de RAM visibles en WSL.')
    full_control, chunks_control = row(.2, 'full'), row(.2, 'chunks')
    p(f'En el control, full alcanzó {full_control.process_rss_peak_mib:.1f} MiB de RSS y chunks '
      f'{chunks_control.process_rss_peak_mib:.1f} MiB. Los 42 importes de ambas ejecuciones coincidieron '
      'con tolerancia de 0,01 unidades monetarias. Los resultados completos de los CSV grandes también '
      'se contrastaron con un oráculo de todos los bloques generados, sin inventar una salida full cuando falló.')
    p('Las Figuras 2 y 3 muestran las series temporales de 20 y 50 GB, respectivamente.')
    story.append(PageBreak())
    for fig_number, size in [(2, 20), (3, 50)]:
        figure(fig_number, f'Series temporales del archivo de {size} GB', f'serie_{size}p0gb.png', 348,
               'PSI de intervalo = incremento de microsegundos de espera / duración del intervalo. '
               'Las curvas se alinean al inicio de cada monitor, con 10 s de línea base. '
               'No se confunde con avg10, que es una media suavizada.')
        complete, failed = row(size, 'chunks'), row(size, 'full')
        p(f'Chunks terminó en {complete.wall_s:.1f} segundos y tuvo un pico RSS de '
          f'{complete.process_rss_peak_mib:.1f} MiB. Full terminó con estado {failed.termination}; '
          f'el pico de memoria cargada al grupo fue {failed.cgroup_peak_mib:.1f} MiB y '
          f'el de swap {failed.cgroup_swap_peak_mib:.1f} MiB. Los máximos VIRT muestreados fueron '
          f'{failed.virtual_peak_mib:.1f} MiB en full y {complete.virtual_peak_mib:.1f} MiB en chunks; '
          'son direcciones virtuales, no RAM adicional disponible.')
        story.append(PageBreak())
    p('Correlación con procesos e interpretación', 'h1')
    p('La Tabla 3 muestra correlaciones de Pearson entre RSS y memoria disponible, PSI del grupo '
      'y swap global, usando solo muestras del PID con RSS positivo. Son asociaciones exploratorias: '
      'una señal constante o menos de tres muestras no permite estimar el coeficiente.')
    correlations = [['CSV (GB)', 'Modo', 'RSS-disponible', 'RSS-PSI', 'RSS-swap']]
    for item in summary.itertuples():
        correlations.append([f'{item.size_gb:g}', item.mode, number(item.rss_available_r),
                             number(item.rss_psi_r), number(item.rss_swap_r)])
    table(3, 'Correlaciones durante la actividad del proceso', correlations, [65, 60, 124, 109, 110],
          'Los coeficientes se calculan con métricas de un segundo. El swap global puede incluir otros procesos; '
          'la falta de variación no se informa como correlación cero.')
    p('Full materializa todas las filas; cadenas, índices y temporales pueden requerir más RAM '
      'que el CSV. El kernel recupera caché y utiliza swap; al alcanzar los límites puede intervenir '
      'OOM. Más direcciones virtuales no garantizan RAM ni respaldo. PSI mide esperas: puede '
      'haber presión sin actividad de swap, como ocurrió en tramos de chunks de 50 GB.')
    p('Se corrigió el uso de --chuck-size por --chunk-size. El estimador original puede omitir el '
      'cgroup actual al consultar su raíz; los límites se verificaron con systemd. Para Windows '
      'se entrega un adaptador de resource.')
    p('Chunks mantiene un bloque y 42 acumuladores: su RAM depende del fragmento y del estado '
      'de agregación. Guardar todos los bloques o agrupar por claves crecientes puede perder '
      'esa ventaja. Se reduce memoria, pero sigue siendo necesario leer todo el archivo.')
    story.append(PageBreak())
    p('Alternativa en Windows tradicional', 'h1')
    p('Sí es posible realizar el ejercicio en Windows. El generador es portable, pero resource '
      'no está disponible allí. analizar_datos_windows.py conserva la consulta y usa '
      'GetProcessMemoryInfo para el pico de memoria y GlobalMemoryStatusEx para RAM disponible. '
      'Esta alternativa no se ensayó con los archivos grandes en Windows.')
    p('En una segunda consola PowerShell, monitor_windows.ps1 exporta CSV con memoria disponible, '
      'Committed Bytes, Commit Limit, Pages Input/sec, Pages Output/sec, uso del archivo de paginación '
      'y PID/Working Set/Private Bytes/Virtual Bytes de Python. Utiliza clases CIM para evitar '
      'nombres localizados de contadores. Puede iniciarse 10 segundos antes del análisis y '
      'filtrarse por PID. Los comandos de ejecución se incluyen en README.md.')
    p('Performance Monitor, Resource Monitor y el Administrador de tareas permiten observar los '
      'mismos recursos; typeperf y logman también guardan registros. Committed Bytes refleja '
      'memoria comprometida que necesita respaldo; el límite de compromiso depende de RAM y '
      'archivo de paginación. Los fallos de página no implican todos lecturas del pagefile. '
      'Esos contadores no proporcionan un equivalente directo a some/full de PSI; se debe '
      'interpretar conjuntamente disponibilidad, paginación, actividad del proceso y latencia.')
    p('Conclusiones y límites del experimento', 'h1')
    p('Analizar datos mayores que la RAM es viable sin agregar memoria física cuando la operación '
      'puede expresarse como lectura secuencial y agregación parcial. Los bloques permiten '
      'terminar el cálculo conservando resultados equivalentes, mientras la carga completa '
      'puede agotar su presupuesto de memoria. Aumentar swap puede posponer un fallo, pero '
      'no sustituye un algoritmo de memoria acotada y puede introducir esperas de E/S.')
    p('El experimento usa WSL2, límites por servicio, caché sin limpiar y una repetición por '
      'condición. No demuestra agotamiento de toda la RAM física ni significación estadística. '
      'Las pruebas preliminares quedaron separadas y fuera del análisis y del ZIP final.')

    def header(canvas, doc):
        canvas.setFont('Times-Roman', 12)
        canvas.drawRightString(540, 756, str(doc.page))

    SimpleDocTemplate(str(ROOT / 'INFORME.pdf'), pagesize=letter, leftMargin=72, rightMargin=72,
                      topMargin=72, bottomMargin=72, title='Laboratorio 4: memoria y procesamiento', author='').build(
                          story, onFirstPage=header, onLaterPages=header)
    (ROOT / 'INFORME.md').write_text('\n'.join(text_copy), encoding='utf-8')


def package():
    destination = ROOT / 'entrega_laboratorio_cuatro.zip'
    with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            if not path.is_file() or path.suffix in ('.zip', '.pyc'):
                continue
            if any(part in ('preliminares_version_equivalente', '__pycache__') for part in path.parts):
                continue
            if path.name == 'monitor.detener':
                continue
            archive.write(path, str(Path('laboratorioCuatro') / path.relative_to(ROOT)))
    print(f'Informe y entrega creados: {destination.name}')


if __name__ == '__main__':
    create_report(validate())
    package()
