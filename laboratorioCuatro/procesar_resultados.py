"""Procesa trazas reales, valida totales y produce tablas y gráficas reproducibles."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import base64

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import nbformat
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT / 'analisis'


def integer(value, default=0):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def prepare():
    ANALYSIS.mkdir(exist_ok=True)
    records, validation, time_series = [], [], {}
    for path in sorted((ROOT / 'evidencias').glob('*/ejecucion.json')):
        case = json.loads(path.read_text())
        metrics = pd.read_csv(path.parent / 'metricas.csv')
        active = metrics[metrics.rss_kib > 0].copy()
        if len(active) > 1:
            dt = active.elapsed_s.diff()
            active['swap_in_kib_s'] = active.pswpin_pages.diff().clip(lower=0)*4/dt
            active['swap_out_kib_s'] = active.pswpout_pages.diff().clip(lower=0)*4/dt
            active['psi_cgroup_some_pct'] = active.cgroup_psi_some_total_us.diff().clip(lower=0)/dt/10000
            active['psi_cgroup_full_pct'] = active.cgroup_psi_full_total_us.diff().clip(lower=0)/dt/10000
        else:
            for column in ['swap_in_kib_s', 'swap_out_kib_s', 'psi_cgroup_some_pct', 'psi_cgroup_full_pct']:
                active[column] = np.nan
        for column in ['psi_cgroup_some_pct', 'psi_cgroup_full_pct']:
            active[column] = active[column].clip(0, 100)
        def correlation(a, b):
            pair = active[[a, b]].dropna()
            if len(pair) < 3 or pair[a].nunique() < 2 or pair[b].nunique() < 2:
                return np.nan
            return pair[a].corr(pair[b])
        result_path = path.parent / 'resultado.json'
        result = json.loads(result_path.read_text()) if case['success'] else None
        label = path.parent.name
        manifest = json.loads((ROOT / 'evidencias' / Path(case['dataset']).with_suffix('.manifest.json').name).read_text())
        if result:
            assert set(result['groups']) == set(manifest['expected_groups']), f'Grupos distintos: {label}'
            error = max(abs(result['groups'][key]-value) for key, value in manifest['expected_groups'].items())
            assert error <= 0.01, f'Totales incorrectos: {label}: error {error}'
            validation.append(dict(case=label, all_groups_match=True, max_absolute_error=error,
                                   groups=len(result['groups']), expected_rows=manifest['rows']))
        row = dict(case=label, size_gb=manifest['requested_gb'], mode=case['mode'], bytes=case['bytes'],
                   success=case['success'], termination=case['systemd'].get('Result', 'desconocida'),
                   wall_s=case['elapsed_wall_s'], analysis_s=result['elapsed_s'] if result else np.nan,
                   process_rss_peak_mib=result['max_rss_mib'] if result else metrics.rss_kib.max()/1024,
                   rss_peak_method='getrusage' if result else 'muestreo 1 s; cota inferior',
                   virtual_peak_mib=metrics.virtual_kib.max()/1024,
                   cgroup_peak_mib=integer(case['systemd'].get('MemoryPeak'))/1024**2,
                   cgroup_swap_peak_mib=integer(case['systemd'].get('MemorySwapPeak'))/1024**2,
                   process_swap_peak_mib=metrics.process_swap_kib.max()/1024,
                   global_swap_peak_mib=metrics.swap_used_kib.max()/1024,
                   global_psi_some_peak=metrics.psi_some_avg10.max(), global_psi_full_peak=metrics.psi_full_avg10.max(),
                   cgroup_psi_some_peak=active.psi_cgroup_some_pct.max(),
                   cgroup_psi_full_peak=active.psi_cgroup_full_pct.max(),
                   swap_in_kib_s_peak=active.swap_in_kib_s.max(), swap_out_kib_s_peak=active.swap_out_kib_s.max(),
                   rss_available_r=correlation('rss_kib', 'mem_available_kib'),
                   rss_psi_r=correlation('rss_kib', 'psi_cgroup_some_pct'),
                   rss_swap_r=correlation('rss_kib', 'swap_used_kib'),
                   active_samples=len(active), rows=manifest['rows'] if result else np.nan,
                   revenue_total=sum(result['groups'].values()) if result else np.nan)
        records.append(row)
        active.to_csv(ANALYSIS / f'serie_{label}.csv', index=False)
        time_series[label] = (metrics, active)
    summary = pd.DataFrame(records).sort_values(['size_gb', 'mode'])
    summary.to_csv(ANALYSIS / 'resumen.csv', index=False)
    (ANALYSIS / 'validacion_totales.json').write_text(json.dumps(validation, indent=2), encoding='utf-8')
    # Igualdad directa en todo archivo que haya terminado en ambos modos.
    matched = []
    for size, group in summary.groupby('size_gb'):
        if group.success.all() and set(group['mode']) == {'full', 'chunks'}:
            originals = [json.loads((ROOT / 'evidencias' / case / 'resultado.json').read_text()) for case in group['case']]
            assert set(originals[0]['groups']) == set(originals[1]['groups'])
            error = max(abs(originals[0]['groups'][key]-value) for key, value in originals[1]['groups'].items())
            assert error <= 0.01
            matched.append(float(size))
    (ANALYSIS / 'igualdad_modos.json').write_text(json.dumps(dict(equal_sizes_gb=matched, all_successful_runs_match_oracle=True), indent=2))
    return summary, time_series


def plots(summary, series):
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8), layout='constrained')
    labels = [f"{size:g} GB\n{mode}" for size, mode in zip(summary.size_gb, summary['mode'])]
    palette = ['#246782' if mode == 'chunks' else '#b15a3a' for mode in summary['mode']]
    axes[0].bar(labels, summary.process_rss_peak_mib, color=palette)
    axes[0].set(ylabel='Pico RSS del proceso (MiB)', title='La carga completa crece hasta fallar')
    axes[1].bar(labels, summary.wall_s, color=palette)
    for i, row in enumerate(summary.itertuples()):
        if not row.success:
            axes[1].text(i, row.wall_s+2, 'OOM', ha='center', fontsize=8)
    axes[1].set(ylabel='Duración del servicio (s)', title='Una ejecución fallida no completó el análisis')
    for ax in axes:
        ax.tick_params(axis='x', labelsize=8)
        ax.grid(axis='y', alpha=.2)
    fig.savefig(ANALYSIS / 'comparacion.png', dpi=170)
    plt.close(fig)
    for size in summary.size_gb.unique():
        fig, axes = plt.subplots(3, 1, figsize=(9, 6.7), sharex=True, layout='constrained')
        for row in summary[summary.size_gb == size].itertuples():
            metrics, active = series[row.case]
            color = '#246782' if row.mode == 'chunks' else '#b15a3a'
            axes[0].plot(metrics.elapsed_s, metrics.rss_kib/1024, label=row.mode, color=color)
            axes[1].plot(metrics.elapsed_s, metrics.process_swap_kib/1024, label=row.mode, color=color)
            axes[2].plot(active.elapsed_s, active.psi_cgroup_some_pct, label=row.mode, color=color)
        axes[0].set(ylabel='RSS (MiB)', title=f'{size:g} GB: memoria del proceso, swap y presión del grupo')
        axes[1].set(ylabel='Swap proceso (MiB)')
        axes[2].set(ylabel='PSI some\nintervalo (%)', xlabel='Segundos desde inicio del monitor (10 s de línea base)')
        for ax in axes:
            ax.grid(alpha=.2)
            ax.legend(loc='upper right')
        fig.savefig(ANALYSIS / f'serie_{str(size).replace(".", "p")}gb.png', dpi=160)
        plt.close(fig)


def notebook():
    nb = nbformat.v4.new_notebook()
    cells = [nbformat.v4.new_markdown_cell('# Laboratorio 4: memoria virtual y procesamiento\n\n'
             'Análisis de mediciones reales de WSL2. Límite por servicio: 6 GiB de RAM y 1 GiB de swap. '
             'Las trazas originales están en `evidencias/`. GB es decimal; GiB y MiB son binarios. '
             'No se atribuye a Windows ni a todo Linux el límite aplicado al proceso.'),
             nbformat.v4.new_code_cell("from pathlib import Path\nimport pandas as pd\n"
             "ROOT = Path.cwd()\nif ROOT.name == 'analisis': ROOT = ROOT.parent\n"
             "if ROOT.name != 'laboratorioCuatro': ROOT = ROOT / 'laboratorioCuatro'\n"
             "summary = pd.read_csv(ROOT / 'analisis/resumen.csv')\n"
             "print(summary[['size_gb','mode','success','termination','wall_s','virtual_peak_mib','process_rss_peak_mib',"
             "'cgroup_swap_peak_mib']].to_string(index=False))"),
             nbformat.v4.new_markdown_cell('## Swapping, presión de memoria y correlación con el proceso\n\n'
             'Las tasas de swap derivan de diferencias de contadores acumulativos de `/proc/vmstat`. '
             'El PSI del grupo se deriva del incremento de microsegundos de espera dividido entre la duración '
             'del intervalo. Se excluye la línea base de las correlaciones. Una correlación indefinida '
             '(NaN) significa señal constante, datos insuficientes o ausencia de variación; no significa cero.'),
             nbformat.v4.new_code_cell("print(summary[['size_gb','mode','active_samples','swap_in_kib_s_peak',"
             "'swap_out_kib_s_peak','cgroup_psi_some_peak','rss_available_r','rss_psi_r','rss_swap_r']].to_string(index=False))"),
             nbformat.v4.new_markdown_cell('## Comprobación de cálculos\n\n'
             'Los 42 totales de región y categoría se comparan con un oráculo calculado observando '
             'los bloques emitidos por el generador original. '
             'Además, se compara directamente full con chunks cuando ambos finalizan. '
             'En las ejecuciones OOM no se inventan totales ni se afirma que el análisis terminó.'),
             nbformat.v4.new_code_cell("import json\nprint((ROOT / 'analisis/igualdad_modos.json').read_text())\n"
             "checks = json.loads((ROOT / 'analisis/validacion_totales.json').read_text())\n"
             "assert all(check['all_groups_match'] and check['max_absolute_error'] <= 0.01 for check in checks)\n"
             "print('Ejecuciones completas comprobadas:', len(checks))"),
             nbformat.v4.new_code_cell("from IPython.display import Image, display\ndisplay(Image(filename=str(ROOT / 'analisis/comparacion.png')))"),
             nbformat.v4.new_markdown_cell('## Reproducir\n\n'
             'Ejecutar `python procesar_resultados.py` desde la carpeta del laboratorio. '
             'El script procesa los CSV, valida los totales y genera las figuras. '
             'Las salidas de las primeras tres celdas de código se obtienen ejecutando sus instrucciones '
             'durante la generación de este cuaderno; la figura incrustada es la producida con las mismas mediciones.')]
    namespace = {'__name__': '__notebook__'}
    counter = 0
    import os
    previous = Path.cwd()
    os.chdir(ROOT)
    try:
        for cell in cells:
            if cell.cell_type != 'code':
                continue
            counter += 1
            cell.execution_count = counter
            if 'IPython.display' in cell.source:
                cell.outputs = [nbformat.v4.new_output('display_data', data={
                    'image/png': base64.b64encode((ANALYSIS / 'comparacion.png').read_bytes()).decode(),
                    'text/plain': '<Figura de resultados reales>'})]
            else:
                stream = StringIO()
                with redirect_stdout(stream):
                    exec(compile(cell.source, '<notebook>', 'exec'), namespace)
                cell.outputs = [nbformat.v4.new_output('stream', name='stdout', text=stream.getvalue())]
    finally:
        os.chdir(previous)
    nb.cells = cells
    nb.metadata = dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'), language_info=dict(name='python', version='3.12'))
    nbformat.validate(nb)
    nbformat.write(nb, ROOT / 'Analisis_Laboratorio_4.ipynb')


if __name__ == '__main__':
    summary, series = prepare()
    plots(summary, series)
    notebook()
    print(summary.to_string(index=False))
