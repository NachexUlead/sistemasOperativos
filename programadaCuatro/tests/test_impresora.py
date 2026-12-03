from io import StringIO
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from impresora_3d import Mode, PrinterSimulator, State, format_state, main

ROOT = Path(__file__).resolve().parent.parent


def three_processes(mode):
    simulator = PrinterSimulator(mode)
    for _ in range(3):
        simulator.create_process()
    return simulator


class PrinterTests(unittest.TestCase):
    def test_creation_unique_ids_and_initial_state(self):
        simulator = three_processes(Mode.COLA)
        self.assertEqual(list(simulator.processes), ['P1', 'P2', 'P3'])
        self.assertTrue(all(p.state == State.LISTO for p in simulator.processes.values()))
        self.assertIsNone(simulator.owner)
        self.assertEqual(simulator.statistics(), dict(solicitudes=0, no_inmediatas=0, asignaciones=0))

    def test_blocking_example_manual_retry_and_counters(self):
        simulator = three_processes(Mode.BLOQUEO)
        self.assertEqual([simulator.request(pid) for pid in ['P1', 'P2', 'P3']],
                         ['ASIGNADA', 'BLOQUEADO', 'BLOQUEADO'])
        self.assertIsNone(simulator.release('P1'))
        self.assertIsNone(simulator.owner)
        self.assertEqual(simulator.processes['P1'].state, State.LISTO)
        self.assertEqual(simulator.processes['P2'].state, State.BLOQUEADO)
        self.assertEqual(simulator.processes['P3'].state, State.BLOQUEADO)
        self.assertEqual(list(simulator.waiting), [])
        self.assertEqual(simulator.request('P3'), 'ASIGNADA')
        simulator.release('P3')
        simulator.request('P2')
        simulator.release('P2')
        self.assertEqual(simulator.statistics(), dict(solicitudes=5, no_inmediatas=2, asignaciones=3))
        self.assertTrue(all(p.state == State.LISTO for p in simulator.processes.values()))

    def test_fifo_example_automatic_assignments_not_new_requests(self):
        simulator = three_processes(Mode.COLA)
        self.assertEqual([simulator.request(pid) for pid in ['P1', 'P2', 'P3']],
                         ['ASIGNADA', 'EN COLA', 'EN COLA'])
        self.assertEqual(list(simulator.waiting), ['P2', 'P3'])
        self.assertEqual(simulator.release('P1'), 'P2')
        self.assertEqual(simulator.owner, 'P2')
        self.assertEqual(list(simulator.waiting), ['P3'])
        self.assertEqual(simulator.processes['P1'].state, State.LISTO)
        self.assertEqual(simulator.release('P2'), 'P3')
        self.assertEqual(simulator.owner, 'P3')
        self.assertIsNone(simulator.release('P3'))
        self.assertEqual(simulator.statistics(), dict(solicitudes=3, no_inmediatas=2, asignaciones=3))

    def test_blocked_process_can_retry_while_still_busy(self):
        simulator = three_processes(Mode.BLOQUEO)
        simulator.request('P1')
        self.assertEqual(simulator.request('P2'), 'BLOQUEADO')
        self.assertEqual(simulator.request('P2'), 'BLOQUEADO')
        self.assertEqual(simulator.owner, 'P1')
        self.assertEqual(simulator.statistics(), dict(solicitudes=3, no_inmediatas=2, asignaciones=1))

    def test_no_manual_retry_means_no_later_assignment(self):
        simulator = three_processes(Mode.BLOQUEO)
        simulator.request('P1')
        simulator.request('P2')
        simulator.release('P1')
        self.assertIn('Impresora: LIBRE', format_state(simulator))
        self.assertIn('Procesos bloqueados: P2', format_state(simulator))
        self.assertEqual(simulator.processes['P2'].state, State.BLOQUEADO)
        self.assertEqual(simulator.assignments, 1)
        # Un nuevo solicitante puede obtenerla, sin despertar a P2.
        simulator.request('P3')
        self.assertEqual(simulator.owner, 'P3')
        self.assertEqual(simulator.processes['P2'].state, State.BLOQUEADO)

    def test_invalid_operations_do_not_change_system_or_counters(self):
        for mode in Mode:
            simulator = three_processes(mode)
            simulator.request('P1')
            simulator.request('P2')
            before = (format_state(simulator), simulator.statistics())
            actions = [lambda: simulator.request('P1'), lambda: simulator.request('P99'),
                       lambda: simulator.request(''), lambda: simulator.release('P2'),
                       lambda: simulator.release('P3'), lambda: simulator.release('P99')]
            if mode == Mode.COLA:
                actions.append(lambda: simulator.request('P2'))
            for action in actions:
                with self.assertRaises(ValueError):
                    action()
                self.assertEqual((format_state(simulator), simulator.statistics()), before)

    def test_reuse_after_release_and_case_normalization(self):
        for mode in Mode:
            simulator = three_processes(mode)
            self.assertEqual(simulator.request(' p1 '), 'ASIGNADA')
            simulator.release('p1')
            self.assertEqual(simulator.request('P1'), 'ASIGNADA')
            self.assertEqual(simulator.statistics(), dict(solicitudes=2, no_inmediatas=0, asignaciones=2))

    def test_mode_cannot_be_changed_through_public_property(self):
        simulator = PrinterSimulator(Mode.BLOQUEO)
        with self.assertRaises(AttributeError):
            simulator.mode = Mode.COLA
        with self.assertRaises(ValueError):
            PrinterSimulator('OTRO')

    def test_menu_both_modes_and_statistics_on_exit(self):
        for mode in ['1', '2']:
            sequence = '\n'.join([mode, '1', '1', '2', 'P1', '2', 'P2', '4', '3', 'P1', '4', '5'])+'\n'
            result = subprocess.run([sys.executable, str(ROOT / 'impresora_3d.py')],
                                    input=sequence, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Solicitudes totales: 2', result.stdout)
            self.assertIn('Solicitudes sin asignación inmediata: 1', result.stdout)
            self.assertIn(f'Asignaciones exitosas: {1 if mode == "1" else 2}', result.stdout)
            if mode == '1':
                self.assertIn('Procesos bloqueados: P2', result.stdout)
            else:
                self.assertIn('P2 recibe impresora automáticamente.', result.stdout)

    def test_invalid_menu_eof_and_interrupt_keep_statistics(self):
        responses = ['incorrecto', '1', '0', '1', '2', 'P99', '2', 'P1', EOFError()]
        with patch('builtins.input', side_effect=responses), patch('sys.stdout', new_callable=StringIO) as output:
            self.assertEqual(main(), 0)
        self.assertIn('Opción inválida', output.getvalue())
        self.assertIn('Solicitudes totales: 1', output.getvalue())
        with patch('builtins.input', side_effect=['2', KeyboardInterrupt()]), patch('sys.stdout', new_callable=StringIO) as output:
            self.assertEqual(main(), 0)
        self.assertIn('Solicitudes totales: 0', output.getvalue())

    def test_exclusive_resource_and_queue_invariants_over_event_sequences(self):
        rng = random.Random(2026)
        for mode in Mode:
            simulator = PrinterSimulator(mode)
            for _ in range(12):
                simulator.create_process()
            for _ in range(500):
                identifier = rng.choice(list(simulator.processes))
                before = (format_state(simulator), simulator.statistics())
                try:
                    if simulator.owner and rng.random() < .35:
                        simulator.release(simulator.owner)
                    else:
                        simulator.request(identifier)
                except ValueError:
                    self.assertEqual((format_state(simulator), simulator.statistics()), before)
                users = [p.identifier for p in simulator.processes.values() if p.state == State.USANDO]
                self.assertEqual(users, [simulator.owner] if simulator.owner else [])
                self.assertEqual(len(simulator.waiting), len(set(simulator.waiting)))
                waiting = {p.identifier for p in simulator.processes.values() if p.state == State.ESPERANDO}
                self.assertEqual(waiting, set(simulator.waiting))
                if mode == Mode.BLOQUEO:
                    self.assertEqual(list(simulator.waiting), [])
                else:
                    self.assertFalse(any(p.state == State.BLOQUEADO for p in simulator.processes.values()))
                    if simulator.waiting:
                        self.assertIsNotNone(simulator.owner)
                self.assertLessEqual(simulator.assignments, simulator.total_requests)
                self.assertLessEqual(simulator.not_immediate, simulator.total_requests)


if __name__ == '__main__':
    unittest.main()
