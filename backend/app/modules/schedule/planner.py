"""Planejador do cronograma: distribui itens pelos dias respeitando o tempo disponível de cada um.

Função pura (sem banco): recebe as filas de cada fonte (um curso, um mapa) e os dias com o orçamento em
minutos, e devolve em que dia cada item cai. As fontes se alternam, para o dia misturar vídeo e tópico.
"""

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class Entry:
    key: Any
    minutes: int
    payload: Any = None


def plan(sources: list[list[Entry]], days: list[tuple[date, int]]) -> list[tuple[date, Entry]]:
    placed: list[tuple[date, Entry]] = []
    next_index = [0] * len(sources)
    for day, budget in days:
        if budget <= 0:
            continue
        remaining, count, blocked = budget, 0, set()
        while remaining > 0:
            progressed = False
            for source, queue in enumerate(sources):
                if source in blocked or next_index[source] >= len(queue):
                    continue
                entry = queue[next_index[source]]
                # Item maior que o resto do dia só entra se o dia ainda estiver vazio (não estoura o dia dos outros).
                if entry.minutes <= remaining or count == 0:
                    placed.append((day, entry))
                    next_index[source] += 1
                    remaining -= entry.minutes
                    count += 1
                    progressed = True
                else:
                    blocked.add(source)
                if remaining <= 0:
                    break
            if not progressed:
                break
    return placed
