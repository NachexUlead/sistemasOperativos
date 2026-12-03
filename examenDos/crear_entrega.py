"""Genera y verifica el ensayo PDF a partir de ensayo.json; guarda versión editable."""
import json
from pathlib import Path
import shutil
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph

ROOT = Path(__file__).resolve().parent


def build():
    content = json.loads((ROOT / 'ensayo.json').read_text(encoding='utf-8'))
    body = ParagraphStyle('Body', fontName='Times-Roman', fontSize=12, leading=24,
                          firstLineIndent=36, spaceAfter=0, allowWidows=0, allowOrphans=0)
    heading = ParagraphStyle('Heading', fontName='Times-Bold', fontSize=12, leading=24,
                             alignment=TA_CENTER, keepWithNext=True)
    title = ParagraphStyle('Title', parent=heading, spaceAfter=0)
    story = [Paragraph(escape(content['titulo']), title)]
    headings = ['Lo que comprendía antes del curso', 'Del arranque a la finalización de una aplicación']
    editable = [content['titulo'], '']
    heights = []
    word_counts = []
    for key, name in zip(['primera_parte', 'segunda_parte'], headings):
        story.append(Paragraph(escape(name), heading))
        editable.extend([name, ''])
        height = 24
        for text in content[key]:
            paragraph = Paragraph(escape(text), body)
            _, measured = paragraph.wrap(456, 100000)
            height += measured
            story.append(paragraph)
            editable.extend([text, ''])
        heights.append(height)
        word_counts.append(sum(len(p.split()) for p in content[key]))
    assert heights[0] <= 318, f'Primera parte supera media página útil: {heights[0]}'
    assert heights[1] >= 954, f'Segunda parte no alcanza página y media: {heights[1]}'

    def header(canvas, doc):
        canvas.setFont('Times-Roman', 12)
        canvas.drawRightString(540, 756, str(doc.page))

    destination = ROOT / 'ENSAYO.pdf'
    SimpleDocTemplate(str(destination), pagesize=letter, leftMargin=72, rightMargin=72,
                      topMargin=72, bottomMargin=72, title=content['titulo'], author='').build(
                          story, onFirstPage=header, onLaterPages=header)
    (ROOT / 'ENSAYO.txt').write_text('\n'.join(editable), encoding='utf-8')
    original = ROOT / 'material_original'
    original.mkdir(exist_ok=True)
    shutil.copy2(ROOT.parent / 'Examen 2 (1).pdf', original / 'Examen 2.pdf')
    return destination, dict(first_part_words=word_counts[0], technical_part_words=word_counts[1],
                             first_part_height_points=heights[0], technical_part_height_points=heights[1],
                             usable_page_height_points=636,
                             first_part_within_half_page=True, technical_part_at_least_one_and_half_pages=True)


def verify(pdf, measurements):
    import pymupdf
    from PIL import Image
    from pypdf import PdfReader

    reader = PdfReader(ROOT / 'material_original/Examen 2.pdf')
    (ROOT / 'material_original/enunciado.txt').write_text('\n'.join(page.extract_text() for page in reader.pages), encoding='utf-8')
    output = ROOT.parent / 'tmp/pdfs_examen_dos'
    output.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open(pdf)
    previews = []
    page_details = []
    section_position = None
    for index, page in enumerate(document, 1):
        text = page.get_text()
        assert text.strip()
        matches = page.search_for('Del arranque a la finalización de una aplicación')
        if matches:
            section_position = dict(page=index, y=matches[0].y0)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.35, 1.35))
        pixmap.save(output / f'pagina-{index:02d}.png')
        image = Image.frombytes('RGB', (pixmap.width, pixmap.height), pixmap.samples)
        image.thumbnail((459, 594))
        previews.append(image)
        for block in page.get_text('blocks'):
            if block[6] == 0:
                assert block[0] >= 65 and block[2] <= 547, f'Texto fuera de márgenes: página {index}'
                assert block[1] >= 20 and block[3] <= 730, f'Texto fuera de página: {index}'
        page_details.append(dict(page=index, characters=len(text), first=text[:140], last=text[-200:]))
    assert section_position is not None
    measurements.update(pdf_pages=len(document), technical_section_starts=section_position, pages=page_details)
    for start in range(0, len(previews), 4):
        image = Image.new('RGB', (918, 1188), 'white')
        for offset, page in enumerate(previews[start:start+4]):
            image.paste(page, ((offset%2)*459, (offset//2)*594))
        image.save(output / f'contacto-{start//4+1}.png')
    (ROOT / 'verificacion.json').write_text(json.dumps(measurements, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(measurements, indent=2, ensure_ascii=False))


def package():
    destination = ROOT / 'entrega_examen_dos.zip'
    with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            if path.is_file() and path.suffix not in ('.zip', '.pyc') and '__pycache__' not in path.parts:
                archive.write(path, str(Path('examenDos') / path.relative_to(ROOT)))
    with ZipFile(destination) as archive:
        assert archive.testzip() is None
        assert archive.read('examenDos/ENSAYO.pdf') == (ROOT / 'ENSAYO.pdf').read_bytes()
    print(f'Entrega creada y verificada: {destination.name}')


if __name__ == '__main__':
    pdf, measurements = build()
    verify(pdf, measurements)
    package()
