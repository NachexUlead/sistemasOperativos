"""Registra comandos del laboratorio y métricas por segundo desde /proc y cgroup v2."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time


def key_values(path):
    values = {}
    try:
        for line in Path(path).read_text().splitlines():
            fields = line.replace(':', '').split()
            if len(fields) >= 2:
                try:
                    values[fields[0]] = int(fields[1])
                except ValueError:
                    pass
    except (FileNotFoundError, ProcessLookupError):
        pass
    return values


def psi(path):
    values = {}
    try:
        for line in Path(path).read_text().splitlines():
            kind, *fields = line.split()
            for item in fields:
                key, value = item.split('=')
                values[f'{kind}_{key}'] = float(value)
    except FileNotFoundError:
        pass
    return values


def run(output, pid_file, stop_file, interval=1):
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LC_ALL='C', COLUMNS='200', LINES='40')
    raw_files = {name: (output / f'{name}.txt').open('w') for name in ('vmstat', 'free', 'top', 'pressure')}
    vmstat = subprocess.Popen(['vmstat', '-w', '-t', '1'], stdout=raw_files['vmstat'], stderr=subprocess.STDOUT, env=env)
    start = time.monotonic()
    last_raw = -10
    with (output / 'metricas.csv').open('w', newline='') as stream:
        writer = None
        while not stop_file.exists():
            now = time.monotonic()
            mem = key_values('/proc/meminfo')
            vm = key_values('/proc/vmstat')
            pid = 0
            try:
                pid = int(pid_file.read_text().strip())
            except (FileNotFoundError, ValueError):
                pass
            status = key_values(f'/proc/{pid}/status') if pid else {}
            cg = None
            if pid:
                try:
                    for line in Path(f'/proc/{pid}/cgroup').read_text().splitlines():
                        if line.startswith('0::'):
                            cg = Path('/sys/fs/cgroup') / line[3:].lstrip('/')
                except FileNotFoundError:
                    pass
            def cg_value(name):
                try:
                    return int((cg / name).read_text()) if cg else 0
                except (FileNotFoundError, ValueError):
                    return 0
            global_psi = psi('/proc/pressure/memory')
            group_psi = psi(cg / 'memory.pressure') if cg else {}
            events = key_values(cg / 'memory.events') if cg else {}
            row = dict(utc=datetime.now(timezone.utc).isoformat(), elapsed_s=round(now-start, 3), pid=pid,
                       mem_total_kib=mem.get('MemTotal', 0), mem_available_kib=mem.get('MemAvailable', 0),
                       swap_used_kib=mem.get('SwapTotal', 0)-mem.get('SwapFree', 0),
                       pswpin_pages=vm.get('pswpin', 0), pswpout_pages=vm.get('pswpout', 0),
                       pgmajfault=vm.get('pgmajfault', 0), rss_kib=status.get('VmRSS', 0),
                       virtual_kib=status.get('VmSize', 0), process_swap_kib=status.get('VmSwap', 0),
                       cgroup_memory_bytes=cg_value('memory.current'), cgroup_swap_bytes=cg_value('memory.swap.current'),
                       cgroup_oom=events.get('oom', 0), cgroup_oom_kill=events.get('oom_kill', 0),
                       psi_some_avg10=global_psi.get('some_avg10', 0), psi_full_avg10=global_psi.get('full_avg10', 0),
                       psi_some_total_us=global_psi.get('some_total', 0), psi_full_total_us=global_psi.get('full_total', 0),
                       cgroup_psi_some_total_us=group_psi.get('some_total', 0),
                       cgroup_psi_full_total_us=group_psi.get('full_total', 0))
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            stream.flush()
            timestamp = row['utc']
            raw_files['pressure'].write(f'\n{timestamp}\n' + Path('/proc/pressure/memory').read_text())
            raw_files['pressure'].flush()
            if now-last_raw >= 10:
                for name, command in [('free', ['free', '-h']), ('top', ['top', '-b', '-n', '1', '-w', '200'])]:
                    raw_files[name].write(f'\n{timestamp}\n')
                    raw_files[name].flush()
                    subprocess.run(command, stdout=raw_files[name], stderr=subprocess.STDOUT, env=env, timeout=8)
                    raw_files[name].flush()
                last_raw = now
            time.sleep(max(0.05, interval-(time.monotonic()-now)))
    vmstat.terminate()
    vmstat.wait(timeout=5)
    for file in raw_files.values():
        file.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pid-file', type=Path, required=True)
    parser.add_argument('--stop-file', type=Path, required=True)
    args = parser.parse_args()
    run(args.output, args.pid_file, args.stop_file)
