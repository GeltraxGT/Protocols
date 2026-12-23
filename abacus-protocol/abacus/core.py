"""Abacus rod model: bead arithmetic as visible state.

Research toy / simulation, stdlib only. Not a claim about trained human
operators: bead-move counting here is the number of beads whose position
changes between canonical rod states, which is a simplified lower bound,
not a technique-specific finger-move count (complementary-addition
techniques on a real soroban can move beads differently).

Rod model
---------
Each rod holds ``heaven_active`` beads worth 5 and ``earth_active`` beads
worth 1, counted as beads moved to the reckoning bar.

- soroban: 1 heaven + 4 earth beads. Every digit 0-9 has exactly one
  representation (canonical: heaven = digit // 5, earth = digit % 5).
  A slipped bead therefore always lands in another *valid* digit, so
  position alone cannot reveal the slip.
- suanpan: 2 heaven + 5 earth beads. Digits have redundant
  representations (e.g. 5 as one heaven bead or five earth beads,
  10 as two heaven beads). The canonical form is the same as soroban;
  any other form is non-canonical and detectable by ``check()``. A slip
  that pushes a rod into a non-canonical form is therefore detectable
  by position, while a slip between two canonical forms is not.

Rod index 0 is the leftmost (most significant) rod.
"""

from __future__ import annotations

from dataclasses import dataclass

_STYLES = {
    # style: (heaven beads per rod, earth beads per rod)
    "soroban": (1, 4),
    "suanpan": (2, 5),
}


@dataclass
class Rod:
    """One rod: counts of beads moved to the reckoning bar."""

    heaven_active: int = 0
    earth_active: int = 0

    @property
    def digit(self) -> int:
        """Value shown by this rod (may exceed 9 in an injected state)."""
        return self.heaven_active * 5 + self.earth_active

    def as_list(self) -> list[int]:
        return [self.heaven_active, self.earth_active]


def _canonical(digit: int) -> tuple[int, int]:
    return (digit // 5, digit % 5)


def _bead_delta(old: tuple[int, int], new: tuple[int, int]) -> int:
    """Beads that change position moving a rod between two states."""
    return abs(old[0] - new[0]) + abs(old[1] - new[1])


class Abacus:
    """An unsigned integer abacus with ``rods`` decimal rods.

    Capacity is ``10**rods - 1``. Operations that would overflow, or
    produce a negative result, raise and leave the state unchanged.
    """

    def __init__(self, rods: int = 10, style: str = "soroban"):
        if style not in _STYLES:
            raise ValueError(f"style must be one of {sorted(_STYLES)}, got {style!r}")
        if not isinstance(rods, int) or rods < 1:
            raise ValueError("rods must be a positive int")
        self.style = style
        self.heaven_max, self.earth_max = _STYLES[style]
        self._rods: list[Rod] = [Rod() for _ in range(rods)]

    # -- state access ----------------------------------------------------

    @property
    def rods(self) -> int:
        return len(self._rods)

    @property
    def capacity(self) -> int:
        return 10 ** len(self._rods) - 1

    def rod_states(self) -> list[list[int]]:
        """Copy of ``[heaven_active, earth_active]`` per rod, left to right."""
        return [rod.as_list() for rod in self._rods]

    def snapshot(self) -> list[list[int]]:
        return self.rod_states()

    def restore(self, snapshot: list[list[int]]) -> int:
        """Restore a snapshot; returns the bead moves that takes."""
        if len(snapshot) != len(self._rods):
            raise ValueError("snapshot rod count does not match")
        moves = 0
        for rod, (heaven, earth) in zip(self._rods, snapshot):
            moves += _bead_delta(
                (rod.heaven_active, rod.earth_active), (heaven, earth)
            )
            rod.heaven_active, rod.earth_active = heaven, earth
        return moves

    def value(self) -> int:
        total = 0
        for rod in self._rods:
            total = total * 10 + rod.digit
        return total

    def _set_digit(self, index: int, digit: int) -> int:
        """Set rod ``index`` to canonical ``digit``; returns bead moves."""
        rod = self._rods[index]
        new = _canonical(digit)
        moves = _bead_delta((rod.heaven_active, rod.earth_active), new)
        rod.heaven_active, rod.earth_active = new
        return moves

    def set_value(self, value: int) -> dict:
        """Set the whole abacus to ``value`` (canonical). Returns a trace."""
        if not isinstance(value, int):
            raise TypeError("value must be an int")
        if value < 0 or value > self.capacity:
            raise OverflowError(
                f"{value} does not fit in {self.rods} rods (0..{self.capacity})"
            )
        digits = [int(c) for c in str(value).rjust(self.rods, "0")]
        moves = sum(self._set_digit(i, d) for i, d in enumerate(digits))
        return {
            "op": "set",
            "operand": value,
            "moves": moves,
            "carries": 0,
            "result": self.value(),
            "steps": [
                {
                    "description": f"set to {value}",
                    "value": self.value(),
                    "rods": self.rod_states(),
                }
            ],
        }

    def set_rod(self, index: int, heaven_active: int, earth_active: int) -> None:
        """Raw rod injection, bypassing canonical form.

        Exists so tests / simulations can inject impossible or
        non-canonical states for ``check()`` to find. Normal arithmetic
        never produces such states.
        """
        rod = self._rods[index]  # IndexError if out of range, as expected
        rod.heaven_active = heaven_active
        rod.earth_active = earth_active

    # -- error detection by bead position --------------------------------

    def check(self) -> list[str]:
        """Issues detectable from bead position alone; [] means clean.

        Detects impossible bead counts, digits over 9 that were never
        carried, and (suanpan) non-canonical redundant representations.
        It cannot detect a slip between two canonical digits: that state
        looks exactly like a correct one.
        """
        issues: list[str] = []
        for i, rod in enumerate(self._rods):
            power = self.rods - 1 - i
            where = f"rod {i} (10^{power})"
            if not 0 <= rod.heaven_active <= self.heaven_max:
                issues.append(
                    f"{where}: impossible heaven bead count "
                    f"{rod.heaven_active} (max {self.heaven_max} on {self.style})"
                )
            if not 0 <= rod.earth_active <= self.earth_max:
                issues.append(
                    f"{where}: impossible earth bead count "
                    f"{rod.earth_active} (max {self.earth_max} on {self.style})"
                )
            if rod.digit > 9:
                issues.append(
                    f"{where}: heaven+earth = {rod.digit} > 9 without carry"
                )
            elif (rod.heaven_active, rod.earth_active) != _canonical(rod.digit):
                # Only reachable on suanpan within physical bead counts
                # (e.g. five earth beads showing 5, two heaven showing 10
                # is caught above); on soroban it implies an impossible
                # count already reported.
                if self.style == "suanpan":
                    issues.append(
                        f"{where}: non-canonical suanpan representation "
                        f"heaven={rod.heaven_active} earth={rod.earth_active} "
                        f"for digit {rod.digit}"
                    )
        return issues

    # -- slip injection ----------------------------------------------------

    def slip(self, index: int, bead: str = "earth", direction: int = 1) -> dict:
        """Move one bead unintentionally on rod ``index``.

        ``direction`` +1 moves a bead to the bar, -1 away from it. Raises
        ``ValueError`` (state unchanged) if that bead cannot physically
        move that way -- e.g. a fifth earth bead on a soroban rod does
        not exist. On suanpan the same slip can land in a non-canonical
        state that ``check()`` catches.
        """
        if bead not in ("earth", "heaven"):
            raise ValueError(f"bead must be 'earth' or 'heaven', got {bead!r}")
        if direction not in (1, -1):
            raise ValueError("direction must be +1 or -1")
        rod = self._rods[index]
        before = self.value()
        if bead == "earth":
            new = rod.earth_active + direction
            if not 0 <= new <= self.earth_max:
                raise ValueError(
                    f"earth bead cannot slip {direction:+d} from "
                    f"{rod.earth_active} on {self.style} (max {self.earth_max})"
                )
            rod.earth_active = new
        else:
            new = rod.heaven_active + direction
            if not 0 <= new <= self.heaven_max:
                raise ValueError(
                    f"heaven bead cannot slip {direction:+d} from "
                    f"{rod.heaven_active} on {self.style} (max {self.heaven_max})"
                )
            rod.heaven_active = new
        return {
            "rod": index,
            "bead": bead,
            "direction": direction,
            "value_before": before,
            "value_after": self.value(),
            "issues": self.check(),
        }

    # -- arithmetic --------------------------------------------------------

    def add(self, operand: int) -> dict:
        """Add ``operand`` digit by digit with carry propagation."""
        if not isinstance(operand, int):
            raise TypeError("operand must be an int")
        if operand < 0:
            return self.subtract(-operand)
        if self.value() + operand > self.capacity:
            raise OverflowError(
                f"{self.value()} + {operand} exceeds {self.rods}-rod capacity"
            )
        moves = carries = 0
        steps = []
        carry = 0
        remaining = operand
        for i in range(self.rods - 1, -1, -1):
            add_digit = remaining % 10
            remaining //= 10
            if add_digit == 0 and carry == 0 and remaining == 0:
                continue
            old_digit = self._rods[i].digit
            total = old_digit + add_digit + carry
            new_digit, carry_out = total % 10, total // 10
            moves += self._set_digit(i, new_digit)
            if carry_out:
                carries += 1
            steps.append(
                {
                    "description": (
                        f"rod {i} (10^{self.rods - 1 - i}): "
                        f"{old_digit}+{add_digit}+carry{carry}={total} "
                        f"-> {new_digit}, carry {carry_out}"
                    ),
                    "value": self.value(),
                    "rods": self.rod_states(),
                }
            )
            carry = carry_out
        return {
            "op": "add",
            "operand": operand,
            "moves": moves,
            "carries": carries,
            "result": self.value(),
            "steps": steps,
        }

    def subtract(self, operand: int) -> dict:
        """Subtract ``operand`` digit by digit with borrow propagation.

        Borrows are reported in ``carries`` (and separately in
        ``borrows``) so every trace has the same shape.
        """
        if not isinstance(operand, int):
            raise TypeError("operand must be an int")
        if operand < 0:
            return self.add(-operand)
        if operand > self.value():
            raise ValueError(
                f"{self.value()} - {operand} would be negative; "
                "this abacus is unsigned"
            )
        moves = borrows = 0
        steps = []
        borrow = 0
        remaining = operand
        for i in range(self.rods - 1, -1, -1):
            sub_digit = remaining % 10
            remaining //= 10
            if sub_digit == 0 and borrow == 0 and remaining == 0:
                continue
            old_digit = self._rods[i].digit
            total = old_digit - sub_digit - borrow
            borrow_out = 1 if total < 0 else 0
            new_digit = total + 10 * borrow_out
            moves += self._set_digit(i, new_digit)
            borrows += borrow_out
            steps.append(
                {
                    "description": (
                        f"rod {i} (10^{self.rods - 1 - i}): "
                        f"{old_digit}-{sub_digit}-borrow{borrow}={total} "
                        f"-> {new_digit}, borrow {borrow_out}"
                    ),
                    "value": self.value(),
                    "rods": self.rod_states(),
                }
            )
            borrow = borrow_out
        return {
            "op": "subtract",
            "operand": operand,
            "moves": moves,
            "carries": borrows,
            "borrows": borrows,
            "result": self.value(),
            "steps": steps,
        }

    def multiply(self, operand: int) -> dict:
        """Multiply by ``operand`` via partial products.

        The multiplicand is read off, the rods are cleared (those bead
        moves count), then each partial product
        ``multiplicand * digit * 10**position`` is added in turn.
        """
        if not isinstance(operand, int):
            raise TypeError("operand must be an int")
        if operand < 0:
            raise ValueError("this abacus is unsigned; operand must be >= 0")
        multiplicand = self.value()
        if multiplicand * operand > self.capacity:
            raise OverflowError(
                f"{multiplicand} * {operand} exceeds {self.rods}-rod capacity"
            )
        moves = carries = 0
        steps = []
        clear = self.set_value(0)
        moves += clear["moves"]
        steps.append(
            {
                "description": f"clear {multiplicand} before partial products",
                "value": 0,
                "rods": self.rod_states(),
            }
        )
        for position, ch in enumerate(reversed(str(operand))):
            digit = int(ch)
            if digit == 0:
                continue
            partial = multiplicand * digit * (10**position)
            trace = self.add(partial)
            moves += trace["moves"]
            carries += trace["carries"]
            steps.append(
                {
                    "description": (
                        f"partial product {multiplicand}*{digit}*10^{position}"
                        f" = {partial}; running total {self.value()}"
                    ),
                    "value": self.value(),
                    "rods": self.rod_states(),
                }
            )
        return {
            "op": "multiply",
            "operand": operand,
            "moves": moves,
            "carries": carries,
            "result": self.value(),
            "steps": steps,
        }

    def __repr__(self) -> str:
        return f"Abacus(rods={self.rods}, style={self.style!r}, value={self.value()})"
