"""Adapters for the CurriculumCatalog port."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from ..domain.school.learning import CatalogSection, CatalogUnit


class StaticCatalog:
    """A fixed list of units (tests, and a school with no textbooks loaded yet)."""

    def __init__(self, units: Iterable[CatalogUnit] = ()) -> None:
        self._units = {u.id: u for u in units}

    def units(self) -> list[CatalogUnit]:
        return list(self._units.values())

    def unit(self, unit_id: str) -> CatalogUnit | None:
        return self._units.get(unit_id)


class IndexCatalog:
    """The units in the study assistant's search index.

    ``source`` returns the index's ``units`` mapping each time, so a rebuilt
    index is picked up without restarting the school services.
    """

    def __init__(self, source: Callable[[], Mapping[str, Any]]) -> None:
        self._source = source
        self._cache: dict[int, CatalogUnit] = {}

    def units(self) -> list[CatalogUnit]:
        return [self._convert(u) for u in self._source().values()]

    def unit(self, unit_id: str) -> CatalogUnit | None:
        u = self._source().get(unit_id)
        return self._convert(u) if u is not None else None

    def _convert(self, u: Any) -> CatalogUnit:
        key = id(u)
        if key not in self._cache:
            self._cache[key] = CatalogUnit(
                u.id, str(u.grade), u.number, u.title,
                tuple(CatalogSection(s.id, s.number, s.title) for s in u.sections),
            )
        return self._cache[key]
