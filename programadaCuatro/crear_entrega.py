"""Ejecuta verificaciones y sesiones de ambos modos; crea un ZIP reproducible."""
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent

SCENARIOS = {
    'bloqueo': ['1', '1', '1', '1', '2', 'P1', '2', 'P2', '2', 'P3', '4',
                '3', 'P1', '4', '2', 'P3', '3', 'P3', '2', 'P2', '3', 'P2', '4', '5'],
    'cola': ['2', '1', '1', '1', '2', 'P1', '2', 'P2', '2', 'P3', '4',
             '3', 'P1', '4', '3', 'P2', '4', '3', 'P3', '4', '5'],
}


def create_delivery():
    evidence = ROOT / 'evidencias'
    evidence.mkdir(exist_ok=True)
    result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    (evidence / 'pruebas.txt').write_text(result.stdout+result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError('Fallaron las pruebas: consulte evidencias/pruebas.txt.')
    results = {}
    for name, inputs in SCENARIOS.items():
        sequence = '\n'.join(inputs)+'\n'
        (evidence / f'entrada_{name}.txt').write_text(sequence, encoding='utf-8')
        session = subprocess.run([sys.executable, str(ROOT / 'impresora_3d.py')], input=sequence,
                                 cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        (evidence / f'sesion_{name}.txt').write_text(session.stdout+session.stderr, encoding='utf-8')
        if session.returncode:
            raise RuntimeError(f'Falló la sesión {name}.')
        counts = {key: int(re.search(re.escape(label)+r': (\d+)', session.stdout).group(1))
                  for key, label in [('solicitudes', 'Solicitudes totales'),
                                     ('no_inmediatas', 'Solicitudes sin asignación inmediata'),
                                     ('asignaciones', 'Asignaciones exitosas')]}
        expected = dict(solicitudes=5 if name == 'bloqueo' else 3, no_inmediatas=2, asignaciones=3)
        if counts != expected:
            raise RuntimeError(f'Contadores inesperados en {name}: {counts}')
        results[name] = counts
    (evidence / 'comparacion_contadores.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    comparison = (ROOT / 'comparacion.txt').read_text(encoding='utf-8').splitlines()
    assert 5 <= len(comparison) <= 10
    destination = ROOT / 'entrega_ultima_programada.zip'
    with ZipFile(destination, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(ROOT.rglob('*')):
            if path.is_file() and path.suffix not in ('.zip', '.pyc') and '__pycache__' not in path.parts:
                archive.write(path, str(Path('programadaCuatro') / path.relative_to(ROOT)))
    print(json.dumps(results, indent=2))
    print(f'Entrega creada: {destination.name}')


if __name__ == '__main__':
    create_delivery()
