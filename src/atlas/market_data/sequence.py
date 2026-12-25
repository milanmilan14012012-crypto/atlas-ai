"""Контроль порядка событий потока.

Если биржа пропустила номер обновления, локальная копия стакана (order book)
уже не совпадает с биржевой. Такой стакан нельзя использовать:
его нужно пересобрать с нуля и вызвать reset().

Важно: у Binance для diff-потока стакана правило другое (диапазон U..u),
поэтому в адаптере этой биржи будет своя проверка.
"""

from enum import Enum


class SeqResult(Enum):
    ACCEPTED = "accepted"    # следующее по порядку, обрабатываем
    DUPLICATE = "duplicate"  # уже видели или устаревшее, игнорируем
    GAP = "gap"              # есть пропуск, состояние недостоверно


class SequenceTracker:
    """Следит за номерами одного потока (например, стакана одной пары)."""

    def __init__(self, last_seq: int | None = None) -> None:
        self._last = last_seq

    @property
    def last_seq(self) -> int | None:
        return self._last

    def accept(self, seq: int) -> SeqResult:
        if self._last is None:
            self._last = seq
            return SeqResult.ACCEPTED
        if seq <= self._last:
            return SeqResult.DUPLICATE
        if seq == self._last + 1:
            self._last = seq
            return SeqResult.ACCEPTED
        # Пропуск: номер не двигаем, пока поток не пересоберут
        return SeqResult.GAP

    def reset(self, seq: int | None = None) -> None:
        """Вызывается после полной пересборки состояния."""
        self._last = seq
