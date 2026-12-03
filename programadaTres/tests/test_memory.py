"""Casos del enunciado, invariantes y validación de interfaz."""
import random
import unittest
from unittest.mock import patch
from io import StringIO

from console import run_menu
from simulator import Simulator


def configured(sizes=(120, 300, 200, 500), strategy='first'):
    sim = Simulator()
    sim.configure(list(enumerate(sizes, 1)))
    sim.select_strategy(strategy)
    return sim


class RequiredScenarios(unittest.TestCase):
    def test_01_exact_fit(self):
        for strategy in ('first', 'best'):
            sim = configured(strategy=strategy)
            self.assertEqual(sim.create('P', 120).partition_id, 1)
            self.assertEqual(sim.statistics()['fragmentation'], 0)

    def test_02_multiple_candidates(self):
        for strategy, expected in [('first', 2), ('best', 3)]:
            self.assertEqual(configured(strategy=strategy).create('P', 180).partition_id, expected)

    def test_03_no_suitable_free_partition(self):
        for strategy in ('first', 'best'):
            sim = configured((100, 200), strategy)
            sim.create('A', 180)
            self.assertEqual(sim.create('B', 150).state, 'esperando')
            self.assertEqual(sim.statistics()['free'], 100)

    def test_04_oversized_rejected(self):
        for strategy in ('first', 'best'):
            sim = configured(strategy=strategy)
            with self.assertRaises(ValueError):
                sim.create('X', 501)
            self.assertNotIn('X', sim.processes)
            self.assertEqual(sim.waiting, [])

    def test_05_all_occupied(self):
        for strategy in ('first', 'best'):
            sim = configured((100, 200), strategy)
            sim.create('A', 100)
            sim.create('B', 200)
            self.assertEqual(sim.create('C', 50).state, 'esperando')
            self.assertEqual(sim.statistics()['free'], 0)

    def test_06_release_admits_waiter(self):
        for strategy in ('first', 'best'):
            sim = configured((100,), strategy)
            a = sim.create('A', 80)
            b = sim.create('B', 70)
            self.assertEqual(sim.finish('A'), [b])
            self.assertEqual((a.state, a.partition_id), ('finalizado', None))
            self.assertEqual((b.state, b.partition_id), ('en memoria', 1))

    def test_07_sufficient_total_not_individual(self):
        for strategy in ('first', 'best'):
            sim = configured((100, 100, 300), strategy)
            sim.create('A', 300)
            self.assertEqual(sim.create('B', 150).state, 'esperando')
            self.assertEqual(sim.statistics()['free'], 200)

    def test_08_pdf_comparison(self):
        for strategy, assignments, fragmentation, free in [
                ('first', [2, 1, 4], 380, 200), ('best', [3, 1, 2], 80, 500)]:
            sim = configured(strategy=strategy)
            actual = [sim.create(pid, size).partition_id
                      for pid, size in [('P1', 180), ('P2', 110), ('P3', 250)]]
            self.assertEqual(actual, assignments)
            self.assertEqual(sim.statistics()['fragmentation'], fragmentation)
            self.assertEqual(sim.statistics()['used'], 540)
            self.assertEqual(sim.statistics()['free'], free)


class AdditionalChecks(unittest.TestCase):
    def test_best_tie_by_numeric_id_first_by_definition(self):
        sim = Simulator()
        sim.configure([(10, 100), (2, 100)])
        sim.select_strategy('best')
        self.assertEqual(sim.create('A', 50).partition_id, 2)
        sim = Simulator()
        sim.configure([(10, 100), (2, 100)])
        sim.select_strategy('first')
        self.assertEqual(sim.create('A', 50).partition_id, 10)

    def test_skip_blocked_waiter_preserves_order(self):
        for strategy in ('first', 'best'):
            sim = configured((100, 300), strategy)
            sim.create('A', 100)
            sim.create('B', 300)
            sim.create('C', 250)
            d = sim.create('D', 80)
            sim.create('E', 90)
            self.assertEqual(sim.finish('A'), [d])
            self.assertEqual([p.id for p in sim.waiting], ['C', 'E'])
            self.assertEqual([p.id for p in sim.finish('B')], ['C'])

    def test_invalid_configuration_is_atomic(self):
        sim = configured()
        original = sim.partitions
        for specs in ([], [(1, 0)], [(1, -2)], [(1, 1.5)], [(1, 5), (1, 6)], [(0, 2)]):
            with self.assertRaises(ValueError):
                sim.configure(specs)
            self.assertEqual(sim.partitions, original)

    def test_preconditions_identifiers_sizes_and_finish(self):
        sim = Simulator()
        with self.assertRaises(ValueError):
            sim.create('A', 1)
        sim.configure([(1, 100)])
        with self.assertRaises(ValueError):
            sim.create('A', 1)
        sim.select_strategy('first')
        for size in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                sim.create('A', size)
        with self.assertRaises(ValueError):
            sim.create(' ', 1)
        sim.create('A', 90)
        sim.create('B', 20)
        for identifier in ('A', 'B'):
            with self.assertRaises(ValueError):
                sim.create(identifier, 10)
        for identifier in ('B', 'inexistente'):
            with self.assertRaises(ValueError):
                sim.finish(identifier)
        sim.finish('A')
        with self.assertRaises(ValueError):
            sim.finish('A')
        self.assertEqual(sim.create('A', 10).state, 'esperando')

    def test_locked_configuration_and_reset(self):
        sim = configured()
        sim.create('A', 20)
        with self.assertRaises(ValueError):
            sim.configure([(1, 500)])
        with self.assertRaises(ValueError):
            sim.select_strategy('best')
        sim.finish('A')
        with self.assertRaises(ValueError):
            sim.select_strategy('best')
        sim.reset()
        self.assertEqual(sim.partitions, ())
        self.assertIsNone(sim.strategy)
        self.assertEqual(sim.processes, {})
        self.assertEqual(sim.statistics()['total'], 0)

    def test_best_can_have_higher_total_fragmentation(self):
        for strategy, expected in [('first', 20), ('best', 120)]:
            sim = configured((300, 200), strategy)
            sim.create('A', 100)
            sim.create('B', 180)
            sim.finish('A')
            self.assertEqual(sim.statistics()['fragmentation'], expected)

    def test_randomized_conservation_and_residency(self):
        rng = random.Random(3)
        for strategy in ('first', 'best'):
            sim = configured(strategy=strategy)
            for i in range(300):
                if sim.occupied and rng.random() < 0.4:
                    sim.finish(rng.choice(list(sim.occupied.values())).id)
                else:
                    sim.create(f'P{i}', rng.randint(1, 500))
                stats = sim.statistics()
                self.assertEqual(stats['total'], stats['used'] + stats['free'] + stats['fragmentation'])
                self.assertEqual(stats['waiting'], len(sim.waiting))
                self.assertEqual(len(sim.occupied), len({p.id for p in sim.occupied.values()}))
                for part in sim.partitions:
                    if part.id in sim.occupied:
                        proc = sim.occupied[part.id]
                        self.assertLessEqual(proc.size, part.size)
                        self.assertEqual(proc.partition_id, part.id)
                        self.assertEqual(proc.state, 'en memoria')
                for proc in sim.waiting:
                    self.assertIsNone(proc.partition_id)
                    self.assertFalse(any(p.id not in sim.occupied and p.size >= proc.size for p in sim.partitions))

    def test_menu_end_to_end_and_invalid_input(self):
        inputs = ['x', '1', 'no', '1', '1', '1', '100', '2', '1',
                  '3', 'A', '80', '3', 'B', '70', '4', 'A', '5', '6', '7', '8', '9']
        with patch('builtins.input', side_effect=inputs), patch('sys.stdout', new_callable=StringIO) as out:
            self.assertEqual(run_menu(Simulator()), 0)
        self.assertIn('Admitidos desde la cola: B', out.getvalue())
        self.assertIn('Comprobación: 100 = 70 + 30 + 0 KB', out.getvalue())
        self.assertIn('Opción inválida', out.getvalue())


if __name__ == '__main__':
    unittest.main()
