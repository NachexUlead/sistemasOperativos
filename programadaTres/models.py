"""Entidades de la simulación; los tamaños de las particiones son inmutables."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Partition:
    id: int
    size: int


@dataclass
class Process:
    id: str
    size: int
    state: str = 'esperando'
    partition_id: int | None = None
