"""The Ethiopian calendar (Amete Mihret), used for every date a school sees.

Twelve months of 30 days and Pagume, a 13th month of 5 days (6 in the year
before a Gregorian leap year). The year starts on 1 Meskerem, which is
11 September, or 12 September before a Gregorian leap year.

Dates are stored in the Gregorian calendar (``datetime.date``) and converted
here when they are entered or shown. Conversion goes through the Julian Day
Number, so it is exact for any date.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .errors import ValidationFailed

_JDN_EPOCH = 1724221  # Julian Day Number of 1 Meskerem, year 1 (Amete Mihret)
_JDN_OF_ORDINAL_0 = 1721425  # date.fromordinal(1) is JDN 1721426

MONTHS_EN = (
    "Meskerem", "Tikimt", "Hidar", "Tahsas", "Tir", "Yekatit",
    "Megabit", "Miyazya", "Ginbot", "Sene", "Hamle", "Nehase", "Pagume",
)
MONTHS_AM = (
    "መስከረም", "ጥቅምት", "ኅዳር", "ታኅሣሥ", "ጥር", "የካቲት",
    "መጋቢት", "ሚያዝያ", "ግንቦት", "ሰኔ", "ሐምሌ", "ነሐሴ", "ጳጉሜን",
)

_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def is_leap_year(year: int) -> bool:
    """Pagume has 6 days in an Ethiopian leap year (every fourth year)."""
    return year % 4 == 3


@dataclass(frozen=True, order=True)
class EthiopianDate:
    year: int
    month: int  # 1-13
    day: int

    def __post_init__(self) -> None:
        if not 1 <= self.month <= 13:
            raise ValidationFailed(f"Month must be 1-13, not {self.month}")
        last = 30 if self.month < 13 else (6 if is_leap_year(self.year) else 5)
        if not 1 <= self.day <= last:
            raise ValidationFailed(f"{MONTHS_EN[self.month - 1]} {self.year} has days 1-{last}, not {self.day}")
        if self.year < 1:
            raise ValidationFailed("Year must be positive")

    # ------------------------------------------------------------ conversion

    def to_gregorian(self) -> date:
        return date.fromordinal(_jdn(self.year, self.month, self.day) - _JDN_OF_ORDINAL_0)

    @classmethod
    def from_gregorian(cls, value: date) -> EthiopianDate:
        # Dershowitz & Reingold, "Calendrical Calculations": the year first,
        # then month and day as offsets from its first day.
        jdn = value.toordinal() + _JDN_OF_ORDINAL_0
        year = (4 * (jdn - _JDN_EPOCH) + 1463) // 1461
        month = (jdn - _jdn(year, 1, 1)) // 30 + 1
        return cls(year, month, jdn - _jdn(year, month, 1) + 1)

    # -------------------------------------------------------------- text

    @classmethod
    def parse(cls, text: str) -> EthiopianDate:
        """``YYYY-MM-DD`` in the Ethiopian calendar, e.g. ``2019-01-01`` = 1 Meskerem 2019."""
        match = _ISO.match(text.strip())
        if not match:
            raise ValidationFailed(f"Expected an Ethiopian date as YYYY-MM-DD, got {text!r}")
        return cls(int(match[1]), int(match[2]), int(match[3]))

    def iso(self) -> str:
        return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"

    def label(self, language: str = "en") -> str:
        months = MONTHS_AM if language == "am" else MONTHS_EN
        return f"{months[self.month - 1]} {self.day}, {self.year}"

    def __str__(self) -> str:
        return self.iso()


def _jdn(year: int, month: int, day: int) -> int:
    return _JDN_EPOCH - 1 + 365 * (year - 1) + year // 4 + 30 * (month - 1) + day


def new_year(ec_year: int) -> date:
    """Gregorian date of 1 Meskerem of an Ethiopian year."""
    return EthiopianDate(ec_year, 1, 1).to_gregorian()
