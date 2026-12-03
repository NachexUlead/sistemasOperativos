"""Compara pandas.read_csv completo con lectura por chunks; importes exactos en centavos."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import os
try:
    import resource
except ImportError:  # Windows: el monitor PowerShell proporciona los contadores.
    resource = None
import time


def analyze(input_path, mode, chunk_size, output, pid_file=None):
    if chunk_size <= 0:
        raise ValueError('El tamaño de bloque debe ser mayor que cero.')
    if pid_file:
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        pid_file.write_text(str(os.getpid()))
    import pandas as pd
    started = time.monotonic()
    totals = dict(rows=0, units=0, revenue_centavos=0, revenue_by_region={})
    # Los dos modos usan el mismo esquema numérico, sin precisión flotante.
    options = dict(dtype={column: 'int64' for column in
                          ['fecha', 'region', 'producto', 'cantidad', 'precio_centavos']})
    print(f'PID={os.getpid()} modo={mode} archivo={input_path}', flush=True)
    data = pd.read_csv(input_path, **options,
                       **({'chunksize': chunk_size} if mode == 'chunks' else {}))
    frames = data if mode == 'chunks' else [data]
    last = started
    for frame in frames:
        amount = frame['cantidad'] * frame['precio_centavos']
        totals['rows'] += len(frame)
        totals['units'] += int(frame['cantidad'].sum())
        totals['revenue_centavos'] += int(amount.sum())
        for region, value in amount.groupby(frame['region']).sum().items():
            key = str(int(region))
            totals['revenue_by_region'][key] = totals['revenue_by_region'].get(key, 0) + int(value)
        if time.monotonic()-last > 10:
            print(f"Filas procesadas: {totals['rows']}", flush=True)
            last = time.monotonic()
    elapsed = time.monotonic()-started
    result = dict(mode=mode, input=str(input_path.resolve()), bytes=input_path.stat().st_size,
                  chunk_size=chunk_size if mode == 'chunks' else None, pid=os.getpid(),
                  elapsed_s=elapsed, max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None,
                  utc=datetime.now(timezone.utc).isoformat(), **totals)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True), encoding='utf-8')
    print(json.dumps(result, indent=2), flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--mode', choices=['full', 'chunks'], required=True)
    parser.add_argument('--chunk-size', '--chuck-size', type=int, default=100000,
                        help='filas por bloque; se acepta también el parámetro mal escrito del PDF')
    parser.add_argument('--output', type=Path, default=Path('resultado.json'))
    parser.add_argument('--pid-file', type=Path)
    args = parser.parse_args()
    try:
        analyze(args.input, args.mode, args.chunk_size, args.output, args.pid_file)
    except (OSError, ValueError, MemoryError) as error:
        parser.exit(1, f'Error: {type(error).__name__}: {error}\n')
