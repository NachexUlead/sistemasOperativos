"""Simulador por eventos de una impresora exclusiva: rechazo manual o cola FIFO.

Python 3.10 o posterior. Solo utiliza la biblioteca estándar; no hay hilos ni
temporizadores. Ejecutar: python3 impresora_3d.py
"""
from collections import deque
from dataclasses import dataclass
from enum import Enum


class Mode(str, Enum):
    BLOQUEO = 'BLOQUEO'
    COLA = 'COLA'


class State(str, Enum):
    LISTO = 'LISTO'
    USANDO = 'USANDO'
    BLOQUEADO = 'BLOQUEADO'
    ESPERANDO = 'ESPERANDO'


@dataclass
class Process:
    identifier: str
    state: State = State.LISTO


class PrinterSimulator:
    """Gestiona estados, un único propietario y los tres contadores solicitados."""

    def __init__(self, mode):
        self._mode = Mode(mode)
        self.processes = {}  # El orden de inserción conserva P1, P2, P3...
        self.owner = None
        self.waiting = deque()
        self.total_requests = 0
        self.not_immediate = 0
        self.assignments = 0

    @property
    def mode(self):
        """El menú y la API no permiten cambiar el modo de una simulación."""
        return self._mode

    def create_process(self):
        identifier = f'P{len(self.processes) + 1}'
        process = Process(identifier)
        self.processes[identifier] = process
        return process

    def _get_process(self, identifier):
        if not isinstance(identifier, str):
            raise ValueError('Indique un identificador de proceso, por ejemplo P1.')
        identifier = identifier.strip().upper()
        try:
            return self.processes[identifier]
        except KeyError:
            raise ValueError(f'El proceso {identifier or "(vacío)"} no existe.') from None

    def _assign(self, process):
        self.owner = process.identifier
        process.state = State.USANDO
        self.assignments += 1

    def request(self, identifier):
        process = self._get_process(identifier)
        if process.state == State.USANDO:
            raise ValueError(f'{process.identifier} ya está utilizando la impresora.')
        if process.state == State.ESPERANDO:
            raise ValueError(f'{process.identifier} ya se encuentra en la cola.')
        # Solo se cuentan solicitudes válidas: los errores no modifican métricas.
        # Cada reintento manual de un bloqueado sí es una nueva solicitud.
        self.total_requests += 1
        if self.owner is None:
            self._assign(process)
            return 'ASIGNADA'
        self.not_immediate += 1
        if self.mode == Mode.BLOQUEO:
            process.state = State.BLOQUEADO
            return 'BLOQUEADO'
        process.state = State.ESPERANDO
        self.waiting.append(process.identifier)
        return 'EN COLA'

    def release(self, identifier):
        process = self._get_process(identifier)
        if self.owner != process.identifier:
            raise ValueError(f'{process.identifier} no está utilizando la impresora.')
        process.state = State.LISTO
        self.owner = None
        if self.mode == Mode.COLA and self.waiting:
            next_process = self.processes[self.waiting.popleft()]
            self._assign(next_process)
            return next_process.identifier
        # En BLOQUEO, los bloqueados conservan su estado aunque quede libre.
        return None

    def statistics(self):
        return {'solicitudes': self.total_requests,
                'no_inmediatas': self.not_immediate,
                'asignaciones': self.assignments}


def format_state(simulator):
    blocked = [p.identifier for p in simulator.processes.values() if p.state == State.BLOQUEADO]
    rows = [f'Modo: {simulator.mode.value}',
            f'Impresora: {simulator.owner or "LIBRE"}',
            'Cola FIFO: [' + ', '.join(simulator.waiting) + ']',
            'Procesos bloqueados: ' + (', '.join(blocked) or 'ninguno'),
            '', f'{"Proceso":<12} Estado']
    rows.extend(f'{p.identifier:<12} {p.state.value}' for p in simulator.processes.values())
    if not simulator.processes:
        rows.append('(No hay procesos creados.)')
    return '\n'.join(rows)


def format_statistics(simulator):
    counts = simulator.statistics()
    return ('=== RESULTADOS FINALES ===\n'
            f"Solicitudes totales: {counts['solicitudes']}\n"
            f"Solicitudes sin asignación inmediata: {counts['no_inmediatas']}\n"
            f"Asignaciones exitosas: {counts['asignaciones']}")


MENU = '''
1. Crear un proceso
2. Solicitar impresora
3. Liberar impresora
4. Mostrar estado del sistema
5. Salir'''


def select_mode():
    print('=== SIMULADOR DE IMPRESORA 3D ===')
    print('\nSeleccione el modo de administración:\n')
    print('1. BLOQUEO (sin cola)')
    print('2. COLA DE ESPERA (FIFO)')
    while True:
        option = input('\nSeleccione una opción: ').strip()
        if option in ('1', '2'):
            return Mode.BLOQUEO if option == '1' else Mode.COLA
        print('Opción inválida. Seleccione 1 o 2.')


def main():
    simulator = None
    try:
        simulator = PrinterSimulator(select_mode())
        print(f'\nModo seleccionado: {simulator.mode.value}')
        while True:
            print(MENU)
            option = input('Seleccione una opción: ').strip()
            try:
                if option == '1':
                    process = simulator.create_process()
                    print(f'Proceso {process.identifier} creado en estado LISTO.')
                elif option == '2':
                    identifier = input('Proceso que solicita la impresora: ').strip().upper()
                    result = simulator.request(identifier)
                    print(f'{identifier} solicita impresora -> {result}')
                    if result == 'BLOQUEADO':
                        print('Solicitud rechazada. Debe reintentar manualmente con la opción 2.')
                elif option == '3':
                    identifier = input('Proceso que libera la impresora: ').strip().upper()
                    assigned = simulator.release(identifier)
                    print(f'{identifier} libera impresora.')
                    if assigned:
                        print(f'{assigned} recibe impresora automáticamente.')
                    else:
                        print('Impresora: LIBRE')
                elif option == '4':
                    print(format_state(simulator))
                elif option == '5':
                    break
                else:
                    print('Opción inválida. Seleccione del 1 al 5.')
            except ValueError as error:
                print(f'Error: {error}')
    except (EOFError, KeyboardInterrupt):
        print('\nEntrada terminada.')
    if simulator is not None:
        print('\n' + format_statistics(simulator))
    print('Simulación terminada.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
