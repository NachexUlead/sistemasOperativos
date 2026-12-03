"""Verifica el PDF, notebook y ZIP sin volver a generar los archivos de ventas."""
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import nbformat
import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent


def verify(render_dir):
    render_dir.mkdir(parents=True, exist_ok=True)
    pdf = ROOT / 'INFORME.pdf'
    document = pymupdf.open(pdf)
    previews = []
    page_notes = []
    for index, page in enumerate(document, 1):
        text = page.get_text()
        assert text.strip(), f'Página vacía: {index}'
        assert 'Referencias' not in text
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.35, 1.35))
        pix.save(render_dir / f'informe-{index:02d}.png')
        image = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        image.thumbnail((459, 594))
        previews.append(image)
        page_notes.append(dict(page=index, characters=len(text), first=text[:130], last=text[-160:]))
        for block in page.get_text('blocks'):
            if block[6] == 0:
                assert block[0] >= 60 and block[2] <= 552, f'Texto fuera del ancho útil: {index}: {block[:4]}'
                assert block[1] >= 20 and block[3] <= 730, f'Texto fuera de página: {index}: {block[:4]}'
    for start in range(0, len(previews), 4):
        sheet = Image.new('RGB', (918, 1188), 'white')
        for offset, preview in enumerate(previews[start:start+4]):
            sheet.paste(preview, ((offset%2)*459, (offset//2)*594))
        sheet.save(render_dir / f'contacto-{start//4+1}.png')
    nbformat.validate(nbformat.read(ROOT / 'Analisis_Laboratorio_4.ipynb', as_version=4))
    with ZipFile(ROOT / 'entrega_laboratorio_cuatro.zip') as archive:
        assert archive.testzip() is None
        assert archive.read('laboratorioCuatro/INFORME.pdf') == pdf.read_bytes()
        assert not any('preliminares_version_equivalente' in name for name in archive.namelist())
        assert not any(name.endswith('.csv') and 'ventas_' in name for name in archive.namelist())
        for name in ['analizar_datos.py', 'generar_dataset.py']:
            assert archive.read('laboratorioCuatro/'+name) == (ROOT / 'material_original' / name).read_bytes()
    result = dict(pdf_pages=len(document), notebook_valid=True, zip_valid=True, pages=page_notes)
    (render_dir / 'verificacion.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    verify(ROOT.parent / 'tmp/pdfs_laboratorio4')
