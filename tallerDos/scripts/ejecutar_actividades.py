#!/usr/bin/env python3
"""Reproduce las actividades estáticas y las pruebas reales de 60 s. Solo biblioteca estándar.

Uso: python3 scripts/ejecutar_actividades.py [--solo-estaticas]
Se ejecuta desde cualquier directorio. Sobrescribe los resultados del taller.
"""
from pathlib import Path
import os
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
os.environ['TZ'] = 'America/Costa_Rica'
if hasattr(time, 'tzset'):
    time.tzset()


def evidencia(nombre, comandos):
    partes = []
    for comando in comandos:
        resultado = subprocess.run(['bash', '-c', comando], text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT)
        partes.append(f'$ {comando}\n{resultado.stdout}')
        if resultado.returncode:
            partes.append(f'[Código de salida: {resultado.returncode}]\n')
    texto = '\n'.join(partes)
    (ROOT / 'evidencias' / f'{nombre}.txt').write_text(texto, encoding='utf-8')
    print(f'Evidencia: {nombre}', flush=True)


def estaticas():
    for nombre in ('salidas', 'evidencias', 'reportes', 'capturas', 'vivo'):
        (ROOT / nombre).mkdir(exist_ok=True)
    evidencia('01_preparacion', [
        'python3 simulador_log.py --lineas 500 --semilla 42 --rafagas',
        'ls -l app.log', 'wc -l app.log', 'python3 simulador_log.py --help'])
    evidencia('02_lectura_demostracion', [
        'wc -l app.log', 'head -n 5 app.log', 'tail -n 5 app.log',
        'tail -n +495 app.log', "sed -n '100,110p' app.log",
        'head -n 110 app.log | tail -n 11',
        "LESS=FRX less app.log > salidas/lectura_less.txt; head -n 3 salidas/lectura_less.txt"])
    evidencia('03_lectura_ejercicios', [
        "sed -n '250,260p' app.log | tee salidas/lineas250_260_sed.txt",
        'head -n 260 app.log | tail -n 11 | tee salidas/lineas250_260_head_tail.txt',
        'cmp salidas/lineas250_260_sed.txt salidas/lineas250_260_head_tail.txt && echo "Ambas formas coinciden"',
        'tail -n 50 app.log > ultimas50.txt; wc -l ultimas50.txt',
        'split -l 100 app.log bloque_; wc -l bloque_*',
        'for b in bloque_*; do echo "== $b"; head -n 1 "$b"; done'])
    evidencia('04_grep_demostracion', [
        r"grep '\[ERROR\]' app.log > salidas/errores.txt",
        r"grep '\[CRITICAL\]' app.log >> salidas/errores.txt; wc -l salidas/errores.txt",
        r"grep 'Login fallido' app.log | tee salidas/logins.txt | wc -l",
        'grep ERROR archivo_que_no_existe.log 2> salidas/fallos.txt', 'cat salidas/fallos.txt',
        r"grep -im 2 error app.log", 'grep -nm 3 CRITICAL app.log',
        r"grep -Em 3 '\[(ERROR|CRITICAL)\]' app.log"])
    evidencia('05_grep_ejercicios', [
        r"grep -c ERROR app.log; grep -c '\[ERROR\]' app.log",
        r"grep -v '\[DEBUG\]' app.log > salidas/sin_debug.txt; wc -l salidas/sin_debug.txt",
        'for n in DEBUG INFO WARN ERROR CRITICAL; do echo "$n: $(grep -c "\\[$n\\]" app.log)"; done > salidas/conteo_niveles.txt; cat salidas/conteo_niveles.txt',
        r"grep 'Login fallido' app.log | grep -oE '[0-9]+(\.[0-9]+){3}' | sort | uniq -c | sort -rn > salidas/ips_sospechosas.txt; cat salidas/ips_sospechosas.txt",
        r"grep '\[ERROR\]' app.log | awk '{print $4}' | cut -d'[' -f1 | sort | uniq -c | sort -rn > salidas/errores_por_servicio.txt; cat salidas/errores_por_servicio.txt",
        r"grep -E '\[(ERROR|CRITICAL)\]' app.log | awk '{print $4}' | cut -d'[' -f1 | sort | uniq -c | sort -rn > salidas/alertas_por_servicio.txt; cat salidas/alertas_por_servicio.txt",
        r"grep -n -B 2 '\[CRITICAL\]' app.log > salidas/criticos_contexto.txt; head -n 28 salidas/criticos_contexto.txt",
        'ls salidas/'])
    # Ventana de diez minutos anclada al propio archivo; válida aunque cruce medianoche.
    import datetime
    lineas = (ROOT / 'app.log').read_text(encoding='utf-8').splitlines()
    inicio = datetime.datetime.strptime(lineas[0][:19], '%Y-%m-%d %H:%M:%S')
    fin = inicio + datetime.timedelta(minutes=10)
    d, h = str(inicio), str(fin)
    (ROOT / 'salidas/ventana_limites.txt').write_text(f'Desde (inclusive): {d}\nHasta (exclusivo): {h}\n', encoding='utf-8')
    evidencia('10_tiempo', [
        'head -n 1 app.log; tail -n 1 app.log',
        f'''awk -v d='{d}' -v h='{h}' '($1" "$2) >= d && ($1" "$2) < h' app.log > salidas/eventos_ventana.txt; wc -l salidas/eventos_ventana.txt''',
        '''desde=$(date -d '5 minutes ago' '+%Y-%m-%d %H:%M:%S' 2>/dev/null || date -v-5M '+%Y-%m-%d %H:%M:%S'); echo "Desde: $desde"; awk -v d="$desde" '($1" "$2) >= d' app.log > salidas/ultimos5min.txt; wc -l salidas/ultimos5min.txt''',
        f'''awk -v d='{d}' -v h='{h}' '$3 == "[ERROR]" && ($1" "$2) >= d && ($1" "$2) < h' app.log > salidas/ventana.txt; wc -l salidas/ventana.txt; head -n 4 salidas/ventana.txt''',
        '''awk '$3 == "[ERROR]" {print $1, substr($2,1,5)}' app.log | sort | uniq -c > salidas/errores_por_minuto.txt; sort -rn salidas/errores_por_minuto.txt | head -n 5'''])
    # Relaciona el pico con las ráfagas reales del simulador, según su índice i.
    from collections import Counter
    cuentas = Counter(l[:16] for l in lineas if '[ERROR]' in l)
    maximo = max(cuentas.values())
    picos = sorted(m for m, n in cuentas.items() if n == maximo)
    datos = ['Minuto,Errores,Errores_en_rafaga,Errores_fuera_de_rafaga']
    for minuto in picos:
        dentro = sum('[ERROR]' in l and l.startswith(minuto) and i % 125 >= 100 for i, l in enumerate(lineas))
        datos.append(f'{minuto},{maximo},{dentro},{maximo-dentro}')
    (ROOT / 'salidas/picos_rafagas.csv').write_text('\n'.join(datos) + '\n', encoding='utf-8')
    evidencia('11_scripts_reporte', [
        'bash -n scripts/reporte_log.sh scripts/vigilar_log.sh',
        'bash scripts/reporte_log.sh app.log 50; echo "Código de salida: $?"',
        'bash scripts/reporte_log.sh app.log 1000; echo "Código de salida: $?"',
        'bash scripts/reporte_log.sh no_existe.log; echo "Código de salida: $?"',
        'bash scripts/reporte_log.sh app.log abc; echo "Código de salida: $?"',
        'ls reportes/; cat "$(ls -t reportes/reporte_* | head -n 1)"'])


def vivos():
    """Experimentos simultáneos sobre archivos separados; no modifica app.log."""
    trabajos = []
    def iniciar(comando, salida):
        f = (ROOT / salida).open('w', encoding='utf-8')
        p = subprocess.Popen(['bash', '-c', comando], stdout=f, stderr=subprocess.STDOUT,
                             start_new_session=True)
        trabajos.append((p, f, comando))
        return p

    def detener(p):
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()

    for log in ('app_vivo.log', 'web.log', 'rotacion.log'):
        (ROOT / 'vivo' / log).write_text('')
    for nombre in ('logins_vivo.txt', 'criticos_vivo.txt', 'con_buffer.txt', 'sin_buffer.txt', 'web_5xx_vivo.txt'):
        (ROOT / 'salidas' / nombre).write_text('')
    inicio = time.monotonic()
    try:
        monitor = iniciar('bash scripts/vigilar_log.sh vivo/app_vivo.log 60 "Login fallido"', 'evidencias/12_vigilancia_60s.txt')
        criticos = iniciar("tail -n 0 -f vivo/app_vivo.log | grep --line-buffered CRITICAL | tee salidas/criticos_vivo.txt", 'vivo/monitor_criticos.txt')
        filtro = iniciar("tail -n 0 -f vivo/app_vivo.log | grep --line-buffered 'Login fallido' > salidas/sin_buffer.txt", 'vivo/monitor_sin_buffer.txt')
        buffer = iniciar("tail -n 0 -f vivo/app_vivo.log | grep 'Login fallido' > salidas/con_buffer.txt", 'vivo/monitor_con_buffer.txt')
        web = iniciar('tail -n 0 -f vivo/web.log | grep --line-buffered -E \'" 5[0-9]{2} \' > salidas/web_5xx_vivo.txt', 'vivo/monitor_web.txt')
        f = iniciar('tail -n 0 -f vivo/rotacion.log', 'salidas/rotacion_descriptor.txt')
        F = iniciar('tail -n 0 -F vivo/rotacion.log', 'salidas/rotacion_nombre.txt')
        time.sleep(1)  # Permite que tail abra los archivos antes de la primera escritura.
        generador = iniciar('python3 simulador_log.py --archivo vivo/app_vivo.log --tasa 3 --rafagas --duracion 61 --semilla 42', 'vivo/generador_app.txt')
        iniciar('python3 simulador_log.py --archivo vivo/web.log --formato web --tasa 4 --duracion 10 --semilla 42', 'vivo/generador_web.txt')
        iniciar('python3 simulador_log.py --archivo vivo/rotacion.log --tasa 5 --rotar 40 --duracion 18 --semilla 42', 'vivo/generador_rotacion.txt')
        iniciar('TERM=xterm script -q -c "timeout 8s watch -n 2 \'grep -c ERROR vivo/app_vivo.log\'" evidencias/watch_terminal.raw', 'vivo/watch_stdout.raw')
        muestras = ['Comparación mientras los filtros siguen ejecutándose (bytes en disco):']
        for objetivo in (12, 30, 55):
            time.sleep(max(0, inicio + objetivo - time.monotonic()))
            muestras.append(f't={time.monotonic()-inicio:.1f}s: con buffering={Path("salidas/con_buffer.txt").stat().st_size}; --line-buffered={Path("salidas/sin_buffer.txt").stat().st_size}')
            if objetivo == 12:
                detener(web)
            if objetivo == 30:
                detener(f)
                detener(F)
            print(muestras[-1], flush=True)
        monitor.wait(timeout=10)
        generador.wait(timeout=10)
        time.sleep(1)
        (ROOT / 'evidencias/07_buffering.txt').write_text('\n'.join(muestras) + '\n', encoding='utf-8')
    finally:
        for p, archivo, _ in trabajos:
            detener(p)
            archivo.close()
    # El archivo capturado por el script dura exactamente 60 s, como pide la guía.
    import re
    texto = (ROOT / 'evidencias/12_vigilancia_60s.txt').read_text(encoding='utf-8')
    captura = re.search(r'Captura guardada en: (.+)', texto)
    if not captura:
        raise RuntimeError('La vigilancia no terminó correctamente; revisar su evidencia.')
    (ROOT / 'salidas/logins_vivo.txt').write_bytes((ROOT / captura[1]).read_bytes())
    evidencia('06_vivo_logins_criticos', [
        'cat vivo/generador_app.txt',
        'wc -l salidas/logins_vivo.txt salidas/criticos_vivo.txt; head -n 5 salidas/logins_vivo.txt; head -n 3 salidas/criticos_vivo.txt'])
    evidencia('08_rotacion', [
        'cat vivo/generador_rotacion.txt',
        'wc -l salidas/rotacion_descriptor.txt salidas/rotacion_nombre.txt',
        'tail -n 2 salidas/rotacion_descriptor.txt; tail -n 3 salidas/rotacion_nombre.txt',
        'ls -l vivo/rotacion.log*'])
    evidencia('09_web', [
        'cat vivo/generador_web.txt', 'wc -l vivo/web.log salidas/web_5xx_vivo.txt',
        'cat salidas/web_5xx_vivo.txt',
        'bash scripts/reporte_log.sh --web vivo/web.log 2; echo "Código de salida: $?"'])
    print(f'Pruebas en vivo finalizadas en {time.monotonic()-inicio:.1f}s', flush=True)


if __name__ == '__main__':
    if '--solo-vivo' not in sys.argv:
        estaticas()
    if '--solo-estaticas' not in sys.argv:
        vivos()
