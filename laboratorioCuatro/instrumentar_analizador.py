"""Ejecuta el analizador ORIGINAL; registra PID, resultado completo y pico RSS en JSON."""
import argparse
import json
import os
from pathlib import Path
import resource
import runpy
import sys
import time

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid-file', type=Path, required=True)
    parser.add_argument('--output-json', type=Path, required=True)
    args, original_args = parser.parse_known_args()
    args.pid_file.write_text(str(os.getpid()))
    import pandas as pd
    captured = {}
    original_sort = pd.Series.sort_values

    def record(self, *positional, **keywords):
        result = original_sort(self, *positional, **keywords)
        if list(self.index.names) == ['region', 'categoria']:
            captured['groups'] = {f'{region}|{category}': float(amount)
                                  for (region, category), amount in result.items()}
        return result

    pd.Series.sort_values = record
    namespace = runpy.run_path(str(ROOT / 'analizar_datos.py'), run_name='analizador_docente')
    sys.argv = [str(ROOT / 'analizar_datos.py'), *original_args]
    started = time.monotonic()
    try:
        code = namespace['main']()
    except MemoryError:
        print('Memoria insuficiente: Python recibió MemoryError.', file=sys.stderr)
        return 2
    finally:
        pd.Series.sort_values = original_sort
    if code == 0:
        args.output_json.write_text(json.dumps(dict(pid=os.getpid(), elapsed_s=time.monotonic()-started,
            max_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, **captured), indent=2), encoding='utf-8')
    return code


if __name__ == '__main__':
    raise SystemExit(main())
