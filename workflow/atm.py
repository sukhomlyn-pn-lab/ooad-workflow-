"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``;
        backtrack to fewer notes when the remaining chain cannot dispense the rest.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount < 0:
            raise ValueError("amount must be non-negative")
        if amount == 0:
            return {}

        tail_sum = 0
        node = self.next
        while node is not None:
            tail_sum += node.denomination * node.count
            node = node.next

        max_take = min(self.count, amount // self.denomination)
        for take in range(max_take, -1, -1):
            rest = amount - take * self.denomination
            if rest == 0:
                return {self.denomination: take} if take > 0 else {}
            if rest > tail_sum or self.next is None:
                # Smaller take only increases rest, so no downstream tray can cover it.
                break
            try:
                sub_plan = self.next.plan(rest)
            except CannotDispenseError:
                continue
            return ({self.denomination: take} if take > 0 else {}) | sub_plan

        raise CannotDispenseError(f"cannot dispense {amount}")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays: dict[int, Tray] = {}
        self._head: Tray | None = None
        prev: Tray | None = None
        for denomination in sorted(cash, reverse=True):
            tray = Tray(denomination, cash[denomination])
            self._trays[denomination] = tray
            if prev is None:
                self._head = tray
            else:
                prev.set_next(tray)
            prev = tray

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays.values())

    def notes(self) -> dict[int, int]:
        return {denomination: tray.count for denomination, tray in self._trays.items()}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance or self._head is None:
            raise InsufficientFundsError(f"requested {amount}, available {self.balance}")
        dispensed = self._head.plan(amount)
        for denomination, count in dispensed.items():
            self._trays[denomination].count -= count
        return dispensed
