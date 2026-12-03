import json
from pathlib import Path
import tempfile
import unittest

from analizar_datos import analyze
from generar_dataset import generate


class LaboratoryTests(unittest.TestCase):
    def test_complete_and_chunks_match_pattern_oracle(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata = generate('0.0002', root / 'ventas.csv')
            results = [analyze(root / 'ventas.csv', mode, 173, root / f'{mode}.json')
                       for mode in ('full', 'chunks')]
            for result in results:
                self.assertEqual({key: result[key] for key in metadata['expected_totals']}, metadata['expected_totals'])
            self.assertGreaterEqual(metadata['bytes'], 200000)
            self.assertLess(metadata['bytes'], 200026)

    def test_invalid_sizes_and_existing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'ventas.csv'
            for size in ('-1', '0', 'NaN', 'Infinity', 'abc'):
                with self.assertRaises(ValueError):
                    generate(size, path)
            path.write_text('conservar')
            with self.assertRaises(FileExistsError):
                generate('0.001', path)
            self.assertEqual(path.read_text(), 'conservar')

    def test_invalid_chunk_and_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'noexiste.csv'
            with self.assertRaises(ValueError):
                analyze(path, 'chunks', 0, path.with_suffix('.json'))
            with self.assertRaises(FileNotFoundError):
                analyze(path, 'full', 100, path.with_suffix('.json'))


if __name__ == '__main__':
    unittest.main()
