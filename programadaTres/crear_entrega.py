"""Reproduce pruebas, evidencias, informe y ZIP. Dependencia de autoría: reportlab."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape

from console import memory_table, statistics_table, waiting_table
from simulator import Simulator

ROOT = Path(__file__).resolve().parent


def experiment(sizes, operations, strategy):
    sim = Simulator()
    sim.configure(list(enumerate(sizes, 1)))
    sim.select_strategy(strategy)
    trace = [f'Estrategia: {strategy}; tamaños KB: {sizes}']
    for operation in operations:
        try:
            if operation[0] == 'crear':
                process = sim.create(operation[1], operation[2])
                trace.append(f'{operation}: {process.state}; partición {process.partition_id}')
            else:
                admitted = sim.finish(operation[1])
                trace.append(f'{operation}: admitidos {[p.id for p in admitted]}')
        except ValueError as error:
            trace.append(f'{operation}: {error}')
        trace.extend([memory_table(sim), waiting_table(sim), statistics_table(sim), ''])
    return sim, '\n'.join(trace)


def evidence():
    destination = ROOT / 'evidencias'
    destination.mkdir(exist_ok=True)
    result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                            cwd=ROOT, capture_output=True, text=True)
    (destination / 'pruebas.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError('Fallaron las pruebas; revise evidencias/pruebas.txt')
    scenarios = [
        ('01_ajuste_exacto', [120, 300, 200, 500], [('crear', 'P', 120)]),
        ('02_varias_particiones', [120, 300, 200, 500], [('crear', 'P', 180)]),
        ('03_sin_particion_adecuada', [100, 200], [('crear', 'A', 180), ('crear', 'B', 150)]),
        ('04_rechazado', [120, 300, 200, 500], [('crear', 'X', 501)]),
        ('05_todas_ocupadas', [100, 200], [('crear', 'A', 100), ('crear', 'B', 200), ('crear', 'C', 50)]),
        ('06_liberacion', [100], [('crear', 'A', 80), ('crear', 'B', 70), ('finalizar', 'A')]),
        ('07_libre_total_suficiente', [100, 100, 300], [('crear', 'A', 300), ('crear', 'B', 150)]),
        ('08_comparacion', [120, 300, 200, 500], [('crear', 'P1', 180), ('crear', 'P2', 110), ('crear', 'P3', 250)]),
        ('09_contraejemplo', [300, 200], [('crear', 'A', 100), ('crear', 'B', 180), ('finalizar', 'A')]),
        ('10_salto_cola', [100, 300], [('crear', 'A', 100), ('crear', 'B', 300),
                                     ('crear', 'C', 250), ('crear', 'D', 80), ('crear', 'E', 90), ('finalizar', 'A')]),
    ]
    measurements = []
    for name, sizes, operations in scenarios:
        for strategy in ('first', 'best'):
            sim, trace = experiment(sizes, operations, strategy)
            (destination / f'{name}_{strategy}.txt').write_text(trace, encoding='utf-8')
            measurements.append(dict(scenario=name, strategy=strategy, **sim.statistics()))
    (destination / 'resultados.json').write_text(json.dumps(measurements, indent=2), encoding='utf-8')
    with (destination / 'comparacion.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(measurements[0]))
        writer.writeheader()
        writer.writerows(measurements)
    return measurements


def report():
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

    folder = ROOT / 'analisis'
    folder.mkdir(exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyReport', fontName='Times-Roman', fontSize=12, leading=24,
                             firstLineIndent=36, spaceAfter=0, allowWidows=0, allowOrphans=0))
    styles.add(ParagraphStyle(name='TitleReport', fontName='Times-Bold', fontSize=12, leading=24,
                             alignment=TA_CENTER, spaceAfter=0, keepWithNext=True))
    styles.byName['Heading2'] = ParagraphStyle(name='Heading2', fontName='Times-Bold', fontSize=12,
                                      leading=24, spaceAfter=0, spaceBefore=0, keepWithNext=True)
    styles.add(ParagraphStyle(name='Cover', fontName='Times-Roman', fontSize=12, leading=24,
                             alignment=TA_CENTER))
    styles.add(ParagraphStyle(name='TableText', fontName='Times-Roman', fontSize=12, leading=15))
    styles.add(ParagraphStyle(name='TableHeader', parent=styles['TableText'], alignment=TA_CENTER))
    styles.add(ParagraphStyle(name='TableNumber', fontName='Times-Bold', fontSize=12, leading=24, keepWithNext=True))
    styles.add(ParagraphStyle(name='TableTitle', fontName='Times-Italic', fontSize=12, leading=24, keepWithNext=True))
    styles.add(ParagraphStyle(name='TableNote', fontName='Times-Roman', fontSize=12, leading=24))
    story = []
    markdown = []
    title = 'Administración de memoria mediante particiones fijas: comparación de First Fit y Best Fit'
    table_count = 0

    def paragraph(text, style='BodyReport'):
        if style == 'Heading2':
            text = text.split('. ', 1)[-1]
        story.append(Paragraph(escape(text), styles[style]))
        markdown.append(text + '\n')

    def table(rows, widths):
        nonlocal table_count
        table_count += 1
        titles = ['Comparación de las estrategias en el ejemplo del enunciado',
                  'Resultados de los ocho escenarios obligatorios',
                  'Contraejemplo de mayor fragmentación interna con Best Fit']
        story.append(Paragraph(f'Tabla {table_count}', styles['TableNumber']))
        story.append(Paragraph(titles[table_count - 1], styles['TableTitle']))
        widths = [width * 468 / sum(widths) for width in widths]
        cells = [[Paragraph(escape(str(cell)), styles['TableHeader' if i == 0 else 'TableText'])
                  for cell in row] for i, row in enumerate(rows)]
        item = Table(cells, colWidths=widths, repeatRows=1, hAlign='LEFT')
        item.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LINEABOVE', (0, 0), (-1, 0), 0.75, colors.black),
            ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.black),
            ('LINEBELOW', (0, -1), (-1, -1), 0.75, colors.black),
        ]))
        notes = ['Resultados de la simulación propia; configuración y secuencia tomadas del enunciado. '
                 'La utilización efectiva es memoria de procesos residentes dividida entre memoria total.',
                 'FF = First Fit; BF = Best Fit. Los tamaños se expresan en KB. '
                 'Cada escenario se ejecutó con ambas estrategias; las trazas se conservan en evidencias/.',
                 'Resultados propios. Se aplica la misma secuencia de operaciones a ambas estrategias, sin mover procesos residentes.']
        story.extend([item, Paragraph('<i>Nota.</i> ' + escape(notes[table_count - 1]), styles['TableNote']), Spacer(1, 24)])
        markdown.extend([f'Tabla {table_count}', titles[table_count - 1]])
        markdown.extend([' | '.join(map(str, row)) for row in rows])
        markdown.append('\n')

    paragraph(title, 'TitleReport')
    story.append(Paragraph('Este informe describe el diseño y la verificación de un simulador de memoria mediante '
                           'particiones fijas. Se comparan First Fit y Best Fit y se analizan la fragmentación interna, '
                           'la espera y la liberación de memoria. Los requisitos y el caso base proceden de '
                           'la consigna de la tarea; los resultados presentados se obtuvieron '
                           'al ejecutar el programa desarrollado.', styles['BodyReport']))
    markdown.append('Requisitos y caso base: consigna de la tarea. Resultados: simulación propia.\n')
    paragraph('1. Estructuras y reglas', 'Heading2')
    paragraph('Cada partición es una dataclass inmutable con identificador numérico y tamaño en KB. '
              'Una tupla conserva el orden de definición. Los procesos guardan identificador, tamaño, estado y partición asignada. '
              'Un diccionario relaciona cada partición ocupada con su único proceso; otro permite buscar procesos por identificador. '
              'La lista de espera conserva el orden de llegada.')
    paragraph('Al finalizar un proceso se libera su partición y se recorre toda la cola: quien no cabe permanece esperando, '
              'pero no bloquea a los siguientes. No se mueven procesos residentes. Un proceso mayor que cualquier partición '
              'se rechaza sin agregarlo a la cola. La configuración y estrategia quedan bloqueadas desde la primera creación válida hasta reiniciar.')
    paragraph('2. Algoritmos separados', 'Heading2')
    paragraph('First Fit recorre las particiones en su orden de definición y retorna la primera libre con capacidad suficiente. '
              'Best Fit examina todas las libres suficientes y minimiza el par (tamaño, identificador), resolviendo empates por el menor identificador. '
              'Ambos requieren O(n) tiempo por intento; revisar m procesos pendientes cuesta O(mn).')
    paragraph('3. Comparación del ejemplo del enunciado', 'Heading2')
    paragraph('Particiones en orden: 1=120, 2=300, 3=200 y 4=500 KB. Llegadas: P1=180, P2=110 y P3=250 KB. '
              'La Tabla 1 presenta los resultados de ambas estrategias.')
    table([['Resultado', 'First Fit', 'Best Fit'], ['Particiones de P1 / P2 / P3', '2 / 1 / 4', '3 / 1 / 2'],
           ['Memoria utilizada', '540 KB', '540 KB'], ['Fragmentación interna', '380 KB', '80 KB'],
           ['Memoria libre', '200 KB', '500 KB'], ['Utilización efectiva', '48.21%', '48.21%']], [213, 141, 141])
    paragraph('Best Fit reduce 300 KB de fragmentación en este ejemplo. La utilización efectiva es igual porque ambos alojan '
              'los mismos 540 KB sobre un total de 1120 KB. Se verifica 1120=540+380+200 y 1120=540+80+500.')
    paragraph('Pruebas y evidencias', 'TitleReport')
    paragraph('4. Escenarios obligatorios', 'Heading2')
    paragraph('Se ejecutaron los ocho escenarios con ambos algoritmos. Las trazas incluyen cada operación, tabla de memoria, '
              'cola y estadísticas. La Tabla 2 resume los resultados. Los archivos 01 a 08 de evidencias/ '
              'permiten reproducir y revisar cada resultado.')
    table([
        ['Caso', 'Configuración y operaciones (KB)', 'Resultado observado'],
        ['1. Ajuste exacto', '[120,300,200,500]; crear P=120.', 'Partición 1; fragmentación 0 KB.'],
        ['2. Varias opciones', '[120,300,200,500]; crear P=180.', 'FF: partición 2, 120 KB internos. BF: partición 3, 20 KB internos.'],
        ['3. No cabe en libres', '[100,200]; crear A=180, B=150.', 'B espera; quedan 100 KB libres.'],
        ['4. Demasiado grande', '[120,300,200,500]; crear X=501.', 'X rechazado; no ocupa memoria ni entra en cola.'],
        ['5. Todas ocupadas', '[100,200]; crear A=100, B=200, C=50.', 'C espera; memoria libre 0 KB.'],
        ['6. Liberar y admitir', '[100]; crear A=80, B=70; finalizar A.', 'B pasa de espera a partición 1; fragmentación 30 KB.'],
        ['7. Libre total suficiente', '[100,100,300]; crear A=300, B=150.', 'B espera aunque hay 200 KB libres en dos particiones.'],
        ['8. Comparar algoritmos', '[120,300,200,500]; crear 180,110,250.', 'FF: 380 KB internos. BF: 80 KB internos.'],
    ], [96, 200, 199])
    paragraph('5. Verificación adicional', 'Heading2')
    paragraph('La suite contiene 16 pruebas automatizadas: las ocho obligatorias y ocho adicionales. Incluye desempate numérico '
              'con identificadores 10 y 2; rechazo de duplicados, tamaños y operaciones inválidos; reinicio; bloqueo de configuración; '
              'salto de un proceso que no cabe sin alterar el orden restante; menú completo y 600 operaciones aleatorias reproducibles '
              'para comprobar conservación de memoria y consistencia entre procesos, cola y particiones.')
    paragraph('El escenario 10 libera una partición de 100 KB: C=250 sigue esperando, D=80 ingresa y E=90 conserva su lugar '
              'detrás de C. El registro de unittest está en evidencias/pruebas.txt. La tabla comparativa completa se guarda '
              'en evidencias/comparacion.csv y resultados.json.')
    paragraph('Preguntas de análisis', 'TitleReport')
    paragraph('6. ¿Por qué aplicar estos algoritmos a particiones fijas?', 'Heading2')
    paragraph('Son reglas para elegir entre espacios libres capaces de contener un proceso. Pueden seleccionar particiones '
              'fijas completas aunque no haya división ni fusión de huecos. La adaptación cambia la unidad de asignación: '
              'se reserva toda la partición y el sobrante permanece dentro de ella.')
    paragraph('7. ¿Por qué no compartir el sobrante?', 'Heading2')
    paragraph('El modelo permite exactamente un proceso por partición. Su espacio sobrante es fragmentación interna, '
              'no una partición libre independiente. Compartirlo exigiría subdividir la partición o administrar varios '
              'procesos y límites internos, cambiando las reglas solicitadas.')
    paragraph('8. ¿Cuándo puede Best Fit producir más fragmentación total?', 'Heading2')
    paragraph('Best Fit minimiza el desperdicio de la asignación actual, pero no garantiza el menor total futuro. '
              'Las decisiones previas y el orden de finalización pueden dejar procesos residentes en particiones diferentes. '
              'Contraejemplo ejecutado: particiones 1=300 y 2=200 KB; crear A=100, crear B=180 y finalizar A. '
              'La Tabla 3 muestra la secuencia y sus asignaciones.')
    table([['Momento', 'First Fit', 'Best Fit'],
           ['Crear A=100', 'A en 1 (300 KB)', 'A en 2 (200 KB)'],
           ['Crear B=180', 'B en 2 (200 KB)', 'B en 1 (300 KB)'],
           ['Finalizar A', 'B queda con 20 KB internos', 'B queda con 120 KB internos']], [145, 175, 175])
    paragraph('Ambos mantienen únicamente B y utilizan 180 KB. First Fit tiene 300 KB libres y Best Fit 200 KB libres: '
              '500=180+20+300 frente a 500=180+120+200. No hay migración para corregir la decisión previa. '
              'Las trazas del escenario 09 confirman el caso.')
    paragraph('9. ¿Puede haber memoria libre suficiente y fallar la asignación?', 'Heading2')
    paragraph('Sí. Con particiones de 100, 100 y 300 KB, si la de 300 está ocupada, un proceso de 150 KB espera. '
              'Hay 200 KB libres en total, pero ninguna partición libre individual alcanza 150 KB. No se suman particiones '
              'para alojar un proceso ni se cuenta fragmentación interna como memoria disponible.')
    paragraph('10. ¿Qué cambiaría al distribuir un proceso entre particiones?', 'Heading2')
    paragraph('Se reducirían algunas esperas causadas por insuficiencia de una sola partición, pero cada proceso necesitaría '
              'una lista de asignaciones, traducción de direcciones y liberación coordinada de todas sus partes. '
              'Se abandonaría la correspondencia de un proceso por partición. Según el diseño, se avanzaría hacia un '
              'modelo de bloques, segmentación o paginación; esto no elimina automáticamente el desperdicio ni equivale '
              'por sí solo a implementar paginación.')

    def footer(canvas, doc):
        canvas.setFont('Times-Roman', 12)
        canvas.setFillColor(colors.black)
        canvas.drawRightString(540, 756, str(doc.page))

    SimpleDocTemplate(str(folder / 'informe.pdf'), pagesize=letter, rightMargin=72, leftMargin=72,
                      topMargin=72, bottomMargin=72, title=title,
                      author='').build(story, onFirstPage=footer, onLaterPages=footer)
    (folder / 'informe.md').write_text('\n'.join(markdown), encoding='utf-8')


def package():
    destination = ROOT / 'entrega_programada_tres.zip'
    with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            if path.is_file() and path.suffix != '.zip' and '__pycache__' not in path.parts:
                archive.write(path, str(Path('programadaTres') / path.relative_to(ROOT)))
    print(f'Entrega creada: {destination.name}')


if __name__ == '__main__':
    evidence()
    report()
    package()
