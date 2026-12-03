"""Reglas de memoria, procesos, cola de espera y estadísticas."""
from algorithms import best_fit, first_fit
from models import Partition, Process


def positive_integer(value, label):
    if type(value) is not int or value <= 0:
        raise ValueError(f'{label} debe ser un entero mayor que cero.')


class Simulator:
    def __init__(self):
        self.reset()

    def reset(self):
        self.partitions = ()
        self.strategy = None
        self.processes = {}
        self.occupied = {}  # id de partición -> proceso residente
        self.waiting = []  # orden de llegada; se permite saltar quien no cabe
        self.started = False

    def configure(self, specifications):
        if self.started:
            raise ValueError('Reinicie antes de cambiar las particiones.')
        partitions = []
        for identifier, size in specifications:
            positive_integer(identifier, 'El identificador de partición')
            positive_integer(size, 'El tamaño de partición')
            if any(p.id == identifier for p in partitions):
                raise ValueError('Identificador de partición duplicado.')
            partitions.append(Partition(identifier, size))
        if not partitions:
            raise ValueError('Configure al menos una partición.')
        # Se valida todo antes de sustituir una configuración existente.
        self.partitions = tuple(partitions)

    def select_strategy(self, strategy):
        if self.started:
            raise ValueError('Reinicie antes de cambiar la estrategia.')
        if strategy not in ('first', 'best'):
            raise ValueError('La estrategia debe ser first o best.')
        self.strategy = strategy

    def _assign(self, process):
        select = first_fit if self.strategy == 'first' else best_fit
        partition = select(self.partitions, self.occupied, process.size)
        if partition is None:
            return False
        self.occupied[partition.id] = process
        process.state = 'en memoria'
        process.partition_id = partition.id
        return True

    def create(self, identifier, size):
        if not self.partitions or self.strategy is None:
            raise ValueError('Configure las particiones y seleccione la estrategia primero.')
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError('El identificador de proceso no puede estar vacío.')
        identifier = identifier.strip()
        positive_integer(size, 'El tamaño de proceso')
        previous = self.processes.get(identifier)
        if previous and previous.state != 'finalizado':
            raise ValueError('Ya existe un proceso activo con ese identificador.')
        if size > max(p.size for p in self.partitions):
            raise ValueError('Proceso rechazado: supera la partición de mayor tamaño.')
        process = Process(identifier, size)
        self.started = True
        self.processes[identifier] = process
        if not self._assign(process):
            self.waiting.append(process)
        return process

    def finish(self, identifier):
        process = self.processes.get(identifier)
        if process is None or process.state != 'en memoria':
            raise ValueError('El proceso no existe o no está en memoria.')
        del self.occupied[process.partition_id]
        process.state = 'finalizado'
        process.partition_id = None
        admitted, pending = [], []
        for candidate in self.waiting:
            if self._assign(candidate):
                admitted.append(candidate)
            else:
                pending.append(candidate)
        self.waiting = pending
        return admitted

    def statistics(self):
        total = sum(p.size for p in self.partitions)
        used = sum(p.size for p in self.occupied.values())
        free = sum(p.size for p in self.partitions if p.id not in self.occupied)
        fragmentation = total - free - used
        return dict(total=total, used=used, free=free, fragmentation=fragmentation,
                    utilization=100 * used / total if total else 0.0,
                    waiting=len(self.waiting))
