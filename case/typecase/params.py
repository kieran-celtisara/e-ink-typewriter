"""Load the case's dimensions and track which ones a part depends on."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Iterable

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "measurements.toml"
STATUSES = ("measured", "estimated")


class UnknownDimension(KeyError):
    """A part asked for a dimension that measurements.toml does not define."""


class Params:
    def __init__(self, table: dict[str, dict]):
        for name, row in table.items():
            if row.get("status") not in STATUSES:
                raise ValueError(
                    f"{name}: status must be one of {STATUSES}, got {row.get('status')!r}"
                )
            if not isinstance(row.get("value"), (int, float)):
                raise ValueError(f"{name}: value must be a number")
        self._table = table
        self._used: set[str] = set()

    def _row(self, name: str) -> dict:
        try:
            return self._table[name]
        except KeyError:
            raise UnknownDimension(name) from None

    def __getitem__(self, name: str) -> float:
        value = float(self._row(name)["value"])
        self._used.add(name)
        return value

    def status(self, name: str) -> str:
        return self._row(name)["status"]

    def note(self, name: str) -> str:
        return self._row(name).get("note", "")

    def names(self) -> list[str]:
        return list(self._table)

    def used(self) -> set[str]:
        return set(self._used)

    def reset_used(self) -> None:
        self._used.clear()

    def absorb_used(self, other: "Params") -> None:
        """Count every dimension a `with_values` copy used as used here too."""
        self._used |= other.used()

    def with_values(self, **values: float) -> "Params":
        """A copy with some values changed, for what-if checks. Statuses are kept."""
        table = {name: dict(row) for name, row in self._table.items()}
        for name, value in values.items():
            if name not in table:
                raise UnknownDimension(name)
            table[name]["value"] = value
        return Params(table)

    def estimated(self, names: Iterable[str]) -> list[str]:
        return sorted(n for n in names if self.status(n) == "estimated")


def load(path: Path = DEFAULT_PATH) -> Params:
    with open(path, "rb") as f:
        return Params(tomllib.load(f))
