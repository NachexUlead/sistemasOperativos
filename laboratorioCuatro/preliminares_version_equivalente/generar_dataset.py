"""Genera ventas ficticias por bloques de ~4 MiB, sin sobrescribir archivos."""
import argparse
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import shutil
import time

HEADER = b'fecha,region,producto,cantidad,precio_centavos\n'
BLOCK_ROWS = 161319


def make_block():
    # Patrón reproducible con ventas variadas; se repite para evitar que el
    # costo de generar números aleatorios o identificadores domine el ensayo.
    rows = []
    for i in range(BLOCK_ROWS):
        rows.append(f'202611{1+i%28:02d},{i%8:02d},{i%1000:04d},{1+i%9:02d},{100+i%9900:05d}\n'.encode())
    return b''.join(rows)


def expected_totals(row_count):
    """Oráculo por patrón: comprueba los resultados sin releer decenas de GB."""
    repetitions, tail = divmod(row_count, BLOCK_ROWS)
    units = revenue = 0
    regions = {str(i): 0 for i in range(8)}
    for i in range(BLOCK_ROWS):
        count = repetitions + (i < tail)
        quantity = 1+i%9
        amount = quantity*(100+i%9900)
        units += count*quantity
        revenue += count*amount
        regions[str(i%8)] += count*amount
    return dict(rows=row_count, units=units, revenue_centavos=revenue, revenue_by_region=regions)


def generate(size_gb, output):
    try:
        decimal_size = Decimal(str(size_gb))
        if not decimal_size.is_finite() or decimal_size <= 0:
            raise ValueError('El tamaño debe ser un número positivo y finito.')
        target = int(decimal_size * 1_000_000_000)
    except (InvalidOperation, OverflowError):
        raise ValueError('Tamaño inválido.') from None
    if target <= len(HEADER):
        raise ValueError('Tamaño insuficiente para cabecera y registros.')
    output = Path(output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f'No se sobrescribe el archivo existente: {output}')
    free = shutil.disk_usage(output.parent).free
    reserve = max(256 * 1024**2, int(target * 0.03))
    if free < target + reserve:
        raise OSError(f'Espacio insuficiente: {free} bytes libres; se necesitan {target + reserve}.')
    block = make_block()
    line_size = len(block.splitlines(keepends=True)[0])
    rows_needed = max(1, (target-len(HEADER)+line_size-1)//line_size)
    block_rows = block.count(b'\n')
    remaining = rows_needed
    started = time.monotonic()
    last_print = started
    with output.open('xb', buffering=4*1024**2) as stream:
        stream.write(HEADER)
        while remaining:
            count = min(remaining, block_rows)
            stream.write(block if count == block_rows else block[:count*line_size])
            remaining -= count
            now = time.monotonic()
            if now-last_print > 5:
                print(f'{output.name}: {(rows_needed-remaining)*line_size/1e9:.2f} GB', flush=True)
                last_print = now
        stream.flush()
        os.fsync(stream.fileno())
    result = dict(path=str(output), requested_gb=float(decimal_size), bytes=output.stat().st_size,
                  rows=rows_needed, generation_s=round(time.monotonic()-started, 3),
                  expected_totals=expected_totals(rows_needed),
                  block_bytes=len(block), pattern='161319 registros variados repetidos',
                  generated_utc=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat())
    output.with_suffix('.manifest.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2), flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size-gb', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        generate(args.size_gb, args.output)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Error: {error}\n')
