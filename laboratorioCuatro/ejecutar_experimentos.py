"""Genera archivos reales y mide ejecuciones aisladas con cgroup v2/systemd de usuario."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def command(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, **kwargs)


def run_case(dataset, mode, label, limit='6G', swap='1G', chunk_size=100000, timeout_s=2400):
    folder = ROOT / 'evidencias' / f'{label}_{mode}'
    folder.mkdir(parents=True, exist_ok=True)
    result_path = folder / 'resultado.json'
    record_path = folder / 'ejecucion.json'
    if record_path.exists():
        print(f'Conservando corrida existente: {folder.name}', flush=True)
        return json.loads(record_path.read_text())
    pid_file = folder / 'pid.txt'
    stop_file = folder / 'monitor.detener'
    stop_file.unlink(missing_ok=True)
    monitor = subprocess.Popen([sys.executable, str(ROOT / 'monitor_linux.py'), '--output', str(folder),
                                '--pid-file', str(pid_file), '--stop-file', str(stop_file)])
    print(f'Preparando línea base de 10 segundos: {folder.name}', flush=True)
    time.sleep(10)
    name = f'lab4-{label}-{mode}-{int(time.time())}'
    args = ['systemd-run', '--user', f'--unit={name}', '-p', f'MemoryMax={limit}',
            '-p', f'MemorySwapMax={swap}', '-p', 'RemainAfterExit=yes',
            '-p', f'StandardOutput=append:{folder / "analizador.log"}',
            '-p', f'StandardError=append:{folder / "analizador.log"}']
    if os.environ.get('PYTHONPATH'):
        args += [f'--setenv=PYTHONPATH={os.environ["PYTHONPATH"]}']
    args += [sys.executable, '-u', str(ROOT / 'instrumentar_analizador.py'),
             '--output-json', str(result_path), '--pid-file', str(pid_file),
             '--input', str(dataset), '--mode', mode, '--chunk-size', str(chunk_size)]
    if mode == 'full':
        args.append('--force')  # Solo dentro de este servicio con límites cgroup.
    launched_at = time.monotonic()
    launch = command(args)
    (folder / 'lanzamiento.txt').write_text(launch.stdout + launch.stderr)
    timed_out = False
    metadata = {}
    try:
        if launch.returncode:
            raise RuntimeError(launch.stderr)
        while True:
            status = command(['systemctl', '--user', 'show', name, '--property=ActiveState,SubState,Result,ExecMainStatus,ExecMainCode,MemoryPeak,MemorySwapPeak,ControlGroup,MainPID'])
            metadata = dict(line.split('=', 1) for line in status.stdout.splitlines() if '=' in line)
            if metadata.get('SubState') in ('exited', 'failed', 'dead'):
                break
            if time.monotonic()-launched_at > timeout_s:
                timed_out = True
                command(['systemctl', '--user', 'stop', name])
                break
            time.sleep(1)
        elapsed = time.monotonic()-launched_at
        cg = Path('/sys/fs/cgroup') / metadata['ControlGroup'].lstrip('/') if metadata.get('ControlGroup') else None
        group_state = {}
        for field in ['memory.events', 'memory.peak', 'memory.swap.peak', 'memory.pressure', 'memory.max', 'memory.swap.max']:
            path = cg / field if cg else None
            if path and path.exists():
                group_state[field] = path.read_text()
        record = dict(dataset=str(dataset), bytes=dataset.stat().st_size, mode=mode, chunk_size=chunk_size,
                      ram_limit=limit, swap_limit=swap, elapsed_wall_s=elapsed, timed_out=timed_out,
                      success=result_path.exists() and not timed_out, systemd=metadata, cgroup=group_state,
                      command=args, utc=datetime.now(timezone.utc).isoformat())
        record_path.write_text(json.dumps(record, indent=2), encoding='utf-8')
        print(f"Terminó {folder.name}: éxito={record['success']}, {elapsed:.1f} s, {metadata}", flush=True)
        time.sleep(5)
        return record
    finally:
        stop_file.touch()
        monitor.wait(timeout=15)
        command(['systemctl', '--user', 'stop', name])
        command(['systemctl', '--user', 'reset-failed', name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=Path.home() / '.local/share/laboratorio4/datos_originales')
    parser.add_argument('--sizes', nargs='+', default=['0.2', '20', '50'])
    parser.add_argument('--modes', nargs='+', choices=['full', 'chunks'], default=['full', 'chunks'])
    args = parser.parse_args()
    args.data_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / 'evidencias').mkdir(exist_ok=True)
    environment = dict(platform=platform.platform(), python=sys.version, cpu_count=os.cpu_count(),
                       meminfo=Path('/proc/meminfo').read_text(), swaps=Path('/proc/swaps').read_text(),
                       df=command(['df', '-B1', str(args.data_dir), str(ROOT)]).stdout,
                       utc=datetime.now(timezone.utc).isoformat(),
                       page_size=os.sysconf('SC_PAGE_SIZE'),
                       note='Scripts originales del docente, sin modificar; wrappers registran manifiestos y resultados completos.')
    (ROOT / 'evidencias/entorno.json').write_text(json.dumps(environment, indent=2), encoding='utf-8')
    # Se conserva el manifiesto de cada archivo en la entrega; los CSV grandes
    # quedan fuera de OneDrive y del ZIP, en almacenamiento temporal de Linux.
    for size in args.sizes:
        label = size.replace('.', 'p') + 'gb'
        dataset = args.data_dir / f'ventas_{label}.csv'
        manifest = dataset.with_suffix('.manifest.json')
        if not dataset.exists():
            print(f'Generando {size} GB reales en {dataset}', flush=True)
            generator_args = ['--demo-mb', str(round(float(size)*1000))] if float(size) < 1.025 else ['--size-gb', size]
            subprocess.run([sys.executable, '-u', str(ROOT / 'instrumentar_generador.py'), *generator_args,
                            '--output', str(dataset)], check=True)
        if not manifest.exists():
            raise RuntimeError(f'Archivo sin manifiesto; no se reutiliza: {dataset}')
        stored = json.loads(manifest.read_text())
        if stored['bytes'] != dataset.stat().st_size:
            raise RuntimeError(f'Tamaño distinto del manifiesto: {dataset}')
        shutil.copy2(manifest, ROOT / 'evidencias' / manifest.name)
        for mode in args.modes:
            run_case(dataset, mode, label)
    print('EXPERIMENTOS TERMINADOS', flush=True)


if __name__ == '__main__':
    main()
