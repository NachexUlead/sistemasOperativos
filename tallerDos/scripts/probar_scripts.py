#!/usr/bin/env python3
"""Pruebas de validación, códigos de salida y cierre de procesos propios."""
from pathlib import Path
import os
import subprocess
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parent


class PruebasScripts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='prueba_centinela_')
        self.addCleanup(self.temp.cleanup)
        self.raiz = Path(self.temp.name)
        self.log = self.raiz / 'archivo con espacios.log'
        self.log.write_text(
            '2026-11-02 08:00:00 [INFO] api[1]: OK\n'
            '2026-11-02 08:00:01 [ERROR] auth[2]: Login fallido para usuario ana desde 45.33.12.9\n'
            '2026-11-02 08:00:02 [CRITICAL] api[3]: Servicio no responde\n', encoding='utf-8')

    def ejecutar(self, script, *args):
        return subprocess.run(['bash', str(SCRIPTS / script), *map(str, args)],
                              cwd=self.raiz, text=True, capture_output=True, timeout=8)

    def test_umbral_igual_alerta_y_ruta_con_espacios(self):
        r = self.ejecutar('reporte_log.sh', self.log, 2)
        self.assertEqual(r.returncode, 2, r.stderr)
        informe = next((self.raiz / 'reportes').glob('*.txt')).read_text()
        self.assertIn('Eventos de alerta: 2', informe)
        self.assertIn('45.33.12.9', informe)

    def test_por_debajo_umbral(self):
        self.assertEqual(self.ejecutar('reporte_log.sh', self.log, 3).returncode, 0)

    def test_ausente(self):
        r = self.ejecutar('reporte_log.sh', 'ausente.log')
        self.assertEqual(r.returncode, 1)
        self.assertIn('Error:', r.stderr)
        self.assertFalse((self.raiz / 'reportes').exists())

    def test_umbral_invalido(self):
        for valor in ('-1', 'abc', '1.5'):
            with self.subTest(valor=valor):
                self.assertEqual(self.ejecutar('reporte_log.sh', self.log, valor).returncode, 64)

    def test_sin_coincidencias_y_umbral_cero(self):
        self.log.write_text('2026-11-02 08:00:00 [INFO] api[1]: OK\n')
        self.assertEqual(self.ejecutar('reporte_log.sh', self.log, 1).returncode, 0)
        self.assertEqual(self.ejecutar('reporte_log.sh', self.log, 0).returncode, 2)

    def test_archivo_vacio(self):
        self.log.write_text('')
        self.assertEqual(self.ejecutar('reporte_log.sh', self.log, 1).returncode, 0)

    def test_web_y_colisiones_de_nombre(self):
        self.log.write_text('45.33.12.9 - - [02/Nov/2026:08:00:00 -0600] "GET / HTTP/1.1" 503 0 "-" "curl"\n')
        for _ in range(2):
            self.assertEqual(self.ejecutar('reporte_log.sh', '--web', self.log, 1).returncode, 2)
        self.assertEqual(len(list((self.raiz / 'reportes').glob('*.txt'))), 2)

    def test_vigilar_parametros_invalidos(self):
        self.assertEqual(self.ejecutar('vigilar_log.sh', 'ausente.log', 1).returncode, 1)
        for segundos in ('0', '-1', 'abc'):
            self.assertEqual(self.ejecutar('vigilar_log.sh', self.log, segundos).returncode, 64)
        self.assertEqual(self.ejecutar('vigilar_log.sh', self.log, 1, '[').returncode, 64)

    def test_vigilar_solo_nuevas_y_filtro(self):
        p = subprocess.Popen(['bash', str(SCRIPTS / 'vigilar_log.sh'), str(self.log), '3', 'ERROR'],
                             cwd=self.raiz, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(0.7)
        with self.log.open('a') as f:
            f.write('2026-11-02 08:00:03 [INFO] api[1]: nuevo\n')
            f.write('2026-11-02 08:00:04 [ERROR] api[1]: nuevo error\n')
        out, err = p.communicate(timeout=6)
        self.assertEqual(p.returncode, 0, out + err)
        captura = next((self.raiz / 'capturas').glob('*.txt')).read_text()
        self.assertEqual(captura.count('\n'), 1)
        self.assertIn('nuevo error', captura)

    def test_vigilar_terminacion_no_deja_hijos(self):
        p = subprocess.Popen(['bash', str(SCRIPTS / 'vigilar_log.sh'), str(self.log), '30'],
                             cwd=self.raiz, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(0.7)
        # Linux/WSL expone los PID de los hijos; se comprueba que desaparecen.
        ruta = Path(f'/proc/{p.pid}/task/{p.pid}/children')
        hijos = ruta.read_text().split() if ruta.exists() else []
        p.terminate()
        p.communicate(timeout=5)
        self.assertEqual(p.returncode, 143)
        for pid in hijos:
            self.assertFalse(Path(f'/proc/{pid}').exists(), f'Proceso hijo pendiente: {pid}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
