"""Ejecuta el generador ORIGINAL y calcula un oráculo del patrón sin releer el CSV gigante."""
from contextlib import redirect_stdout
import hashlib
from io import BytesIO
import json
from pathlib import Path
import random
import runpy
import sys
import time

import pandas as pd

ROOT = Path(__file__).resolve().parent


def block_totals(block):
    frame = pd.read_csv(BytesIO(b'fecha,region,categoria,cliente_id,unidades,precio_unitario\n' + block))
    selected = frame.loc[frame.unidades >= 10]
    amounts = selected.unidades * selected.precio_unitario
    groups = amounts.groupby([selected.region, selected.categoria]).sum()
    return len(frame), {f'{region}|{category}': float(amount) for (region, category), amount in groups.items()}


def main():
    source = ROOT / 'generar_dataset.py'
    namespace = runpy.run_path(str(source), run_name='generador_docente')
    globals_ = namespace['main'].__globals__
    original = globals_['crear_bloque']
    state = dict(previous_bytes=0, rows=0, groups={}, current=b'', rows_per_block=0, groups_per_block={})

    def accumulate(groups, times):
        for key, value in groups.items():
            state['groups'][key] = state['groups'].get(key, 0.0) + value*times

    def observed(rng, size):
        if state['current']:
            repetitions = max(1, (128*1024**2)//size)
            state['previous_bytes'] += len(state['current'])*repetitions
            state['rows'] += state['rows_per_block']*repetitions
            accumulate(state['groups_per_block'], repetitions)
        block = original(rng, size)
        state['current'] = block
        state['rows_per_block'], state['groups_per_block'] = block_totals(block)
        return block

    globals_['crear_bloque'] = observed
    args = sys.argv[1:]
    output = Path(args[args.index('--output')+1]).resolve()
    started = time.monotonic()
    code = namespace['main']()
    if code:
        return code
    remainder = output.stat().st_size-len(globals_['HEADER'])-state['previous_bytes']
    repetitions, tail = divmod(remainder, len(state['current']))
    state['rows'] += state['rows_per_block']*repetitions
    accumulate(state['groups_per_block'], repetitions)
    if tail:
        tail_rows, tail_groups = block_totals(state['current'][:tail])
        state['rows'] += tail_rows
        accumulate(tail_groups, 1)
    with output.open('rb') as file:
        first = file.read(1024**2)
        file.seek(max(0, output.stat().st_size-1024**2))
        last = file.read()
    requested = int(args[args.index('--size-gb')+1])*1e9 if '--size-gb' in args else int(args[args.index('--demo-mb')+1])*1e6
    manifest = dict(path=str(output), bytes=output.stat().st_size, requested_gb=requested/1e9,
                    rows=state['rows'], expected_groups=state['groups'], generation_wall_s=time.monotonic()-started,
                    source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    first_last_mib_sha256=hashlib.sha256(first+last).hexdigest(),
                    command=[sys.executable, str(source), *args],
                    note='Generador del docente sin modificar; wrapper observa los bloques y calcula un oráculo de sumas.')
    output.with_suffix('.manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('Manifiesto y oráculo guardados.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
