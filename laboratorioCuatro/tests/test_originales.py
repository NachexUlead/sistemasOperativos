import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class OriginalScriptTests(unittest.TestCase):
    def test_originals_are_unchanged(self):
        for name in ['generar_dataset.py', 'analizar_datos.py']:
            self.assertEqual((ROOT / name).read_bytes(), (ROOT / 'material_original' / name).read_bytes())

    def test_control_full_and_chunks_equal_all_42_groups(self):
        manifest = json.loads((ROOT / 'evidencias/ventas_0p2gb.manifest.json').read_text())
        results = [json.loads((ROOT / f'evidencias/0p2gb_{mode}/resultado.json').read_text())['groups']
                   for mode in ['full', 'chunks']]
        self.assertEqual(len(results[0]), 42)
        for result in results:
            self.assertEqual(set(result), set(manifest['expected_groups']))
            for key, amount in manifest['expected_groups'].items():
                self.assertAlmostEqual(result[key], amount, delta=0.01)
        for key in results[0]:
            self.assertAlmostEqual(results[0][key], results[1][key], delta=0.01)

    def test_generator_rejects_invalid_size_and_existing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'conservar.csv'
            path.write_text('conservar')
            for options in [('--size-gb', '5'), ('--demo-mb', '0'), ('--demo-mb', '1')]:
                result = subprocess.run([sys.executable, str(ROOT / 'generar_dataset.py'),
                                         *options, '--output', str(path)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(path.read_text(), 'conservar')

    def test_analyzer_rejects_invalid_chunk_size(self):
        result = subprocess.run([sys.executable, str(ROOT / 'analizar_datos.py'), '--input', 'noexiste.csv',
                                 '--mode', 'chunks', '--chunk-size', '0'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--chunk-size >= 1', result.stderr)


if __name__ == '__main__':
    unittest.main()
