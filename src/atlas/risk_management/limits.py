"""Независимый риск-менеджер.

Стратегия не может обойти или выключить эти проверки: решение о входе
сначала проходит здесь, и только положительный вердикт допускает ордер.
Проверки касаются новых входов. Выход из позиции не блокируется:
закрыть позицию нужно всегда.

Плеча нет: сумма номиналов открытых позиций не может превышать капитал.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from atlas.config import RiskLimits


@dataclass(frozen=True)
class PortfolioState:
    equity: Decimal            # текущий виртуальный капитал
    peak_equity: Decimal       # максимум капитала с начала работы
    day_start_equity: Decimal  # капитал на начало торговых суток
    exposures: Mapping[str, Decimal] = field(default_factory=dict)  # символ -> номинал позиции

    @property
    def total_exposure(self) -> Decimal:
        return sum(self.exposures.values(), Decimal("0"))

    @property
    def open_positions(self) -> int:
        return len(self.exposures)


@dataclass(frozen=True)
class Verdict:
    approved: bool
    reasons: tuple[str, ...]


def position_size(equity: Decimal, risk_fraction: Decimal, entry: Decimal, stop: Decimal) -> Decimal:
    """Количество актива, при котором убыток по стопу равен risk_fraction капитала."""
    if equity <= 0:
        raise ValueError("капитал должен быть положительным")
    if entry <= 0 or stop <= 0:
        raise ValueError("цены входа и стопа должны быть положительными")
    distance = abs(entry - stop)
    if distance == 0:
        raise ValueError("стоп-уровень совпадает с ценой входа")
    return (equity * risk_fraction) / distance


class RiskManager:
    def __init__(self, limits: RiskLimits) -> None:
        self._limits = limits  # объект frozen: изменить его во время работы нельзя

    def halt_reasons(self, state: PortfolioState) -> list[str]:
        """Причины, по которым новые входы запрещены полностью."""
        reasons: list[str] = []

        if state.equity <= 0:
            reasons.append("капитал не положительный")

        if state.peak_equity > 0:
            drawdown = (state.peak_equity - state.equity) / state.peak_equity
            if drawdown >= self._limits.max_drawdown:
                reasons.append(f"просадка {float(drawdown):.2%} достигла предела")

        if state.day_start_equity > 0:
            daily_loss = (state.day_start_equity - state.equity) / state.day_start_equity
            if daily_loss >= self._limits.max_daily_loss:
                reasons.append(f"дневной убыток {float(daily_loss):.2%} достиг предела")

        return reasons

    def check_new_position(
        self,
        state: PortfolioState,
        symbol: str,
        notional: Decimal,
        risk_amount: Decimal,
    ) -> Verdict:
        """notional — номинал новой позиции, risk_amount — убыток, если сработает стоп."""
        reasons = self.halt_reasons(state)

        if notional <= 0:
            reasons.append("номинал позиции должен быть положительным")
            return Verdict(approved=False, reasons=tuple(reasons))

        equity = state.equity

        if equity > 0 and risk_amount > equity * self._limits.risk_per_trade:
            reasons.append("риск на сделку больше допустимого")

        is_new_position = symbol not in state.exposures
        if is_new_position and state.open_positions >= self._limits.max_open_positions:
            reasons.append("достигнут лимит открытых позиций")

        asset_after = state.exposures.get(symbol, Decimal("0")) + notional
        if equity > 0 and asset_after > equity * self._limits.max_asset_exposure:
            reasons.append("превышена допустимая доля капитала в одном активе")

        total_after = state.total_exposure + notional
        if equity > 0 and total_after > equity * self._limits.max_total_exposure:
            reasons.append("превышен допустимый общий объём позиций (плеча нет)")

        return Verdict(approved=not reasons, reasons=tuple(reasons))
