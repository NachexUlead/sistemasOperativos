"""Selección entre particiones libres, sin modificar su tamaño ni su orden."""


def first_fit(partitions, occupied, size):
    for partition in partitions:
        if partition.id not in occupied and partition.size >= size:
            return partition
    return None


def best_fit(partitions, occupied, size):
    candidates = [p for p in partitions if p.id not in occupied and p.size >= size]
    return min(candidates, key=lambda p: (p.size, p.id), default=None)
