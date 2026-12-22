"""Report card rules: conduct grades, remarks and class rank."""

from __future__ import annotations

from dataclasses import dataclass

from ..errors import ValidationFailed

CONDUCT = ("A", "B", "C", "D")   # the letter scale most Ethiopian schools print
MAX_REMARK = 300
PASS_MARK = 50.0                 # a year average below this is shown for the promotion decision


@dataclass(frozen=True)
class Remark:
    conduct: str = ""
    remark: str = ""

    def __post_init__(self) -> None:
        conduct = (self.conduct or "").strip().upper()
        if conduct and conduct not in CONDUCT:
            raise ValidationFailed(f"Conduct must be one of {', '.join(CONDUCT)}")
        remark = " ".join((self.remark or "").split())
        if len(remark) > MAX_REMARK:
            raise ValidationFailed(f"A remark can have at most {MAX_REMARK} characters")
        object.__setattr__(self, "conduct", conduct)
        object.__setattr__(self, "remark", remark)

    @property
    def empty(self) -> bool:
        return not (self.conduct or self.remark)


def rank(scores: dict[str, float | None]) -> dict[str, int]:
    """Class rank by average, highest first. Equal averages share a rank (1, 2, 2, 4).

    Students without an average (missing marks) get no rank.
    """
    ordered = sorted(((v, k) for k, v in scores.items() if v is not None), key=lambda x: -x[0])
    ranks: dict[str, int] = {}
    for i, (value, key) in enumerate(ordered):
        ranks[key] = ranks[ordered[i - 1][1]] if i and value == ordered[i - 1][0] else i + 1
    return ranks


def mean(values: list[float | None]) -> float | None:
    """The average, only when every value is there."""
    if not values or any(v is None for v in values):
        return None
    return round(sum(values) / len(values), 2)  # type: ignore[arg-type]
