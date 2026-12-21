"""Fixtures for the school module: a real in-memory database, a controllable clock."""

from __future__ import annotations

from datetime import date

import pytest

from studyassistant.application.school.setup import FirstAdmin, SchoolProfile
from studyassistant.container import SchoolServices, build_school_services
from studyassistant.domain.school.entities import SchoolType, Staff
from studyassistant.infrastructure.db.engine import SQLiteEngine


class FakeClock:
    def __init__(self, now: float = 1_800_000_000.0) -> None:
        self.t = now

    def now(self) -> float:
        return self.t

    def today(self) -> date:
        return date.fromtimestamp(self.t)


class PlainHasher:
    """Fast stand-in for scrypt; the real hasher has its own test."""

    def hash(self, password: str) -> str:
        return "plain$" + password

    def verify(self, password: str, hashed: str) -> bool:
        return hashed == "plain$" + password


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def engine() -> SQLiteEngine:
    return SQLiteEngine(":memory:")


@pytest.fixture
def svc(engine: SQLiteEngine, clock: FakeClock) -> SchoolServices:
    return build_school_services(engine, clock=clock, hasher=PlainHasher())


@pytest.fixture
def admin(svc: SchoolServices) -> Staff:
    _, staff = svc.setup.run(
        SchoolProfile("Bole Primary School", SchoolType.GOVERNMENT, region="Addis Ababa", woreda="03"),
        FirstAdmin("Almaz Tesfaye", "almaz", "director-pass"),
    )
    return staff
