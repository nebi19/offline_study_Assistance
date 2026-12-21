"""Clean-architecture dependency rule, checked on every test run.

    api / container  →  application  →  domain
    infrastructure   →  application  →  domain

Inner layers never import outer layers or frameworks. If this test fails,
move the code to the right layer or depend on a port (application/ports.py).
"""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parent.parent / "studyassistant"

# For each layer: imports it must never make (project layers and frameworks).
FORBIDDEN = {
    "domain": {"application", "infrastructure", "api", "container", "app", "fastapi", "pydantic", "sqlite3", "httpx"},
    "application": {"infrastructure", "api", "container", "app", "fastapi", "sqlite3", "httpx"},
    "infrastructure": {"api", "container", "app", "fastapi"},
}


def imported_modules(path: Path) -> set[str]:
    """Top-level names imported by a file, resolved inside the studyassistant package."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    package_parts = path.relative_to(PACKAGE).parent.parts
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")
                names.add(top[1] if top[0] == "studyassistant" and len(top) > 1 else top[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative: resolve against this file's package
                base = list(package_parts[: len(package_parts) - (node.level - 1)])
                target = base + (node.module.split(".") if node.module else [])
                if target:
                    names.add(target[0])
                else:  # "from . import x" at package top
                    names.update(alias.name for alias in node.names)
            elif node.module:
                top = node.module.split(".")
                names.add(top[1] if top[0] == "studyassistant" and len(top) > 1 else top[0])
    return names


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layer_does_not_depend_outward(layer):
    violations = []
    for path in sorted((PACKAGE / layer).rglob("*.py")):
        bad = imported_modules(path) & FORBIDDEN[layer]
        if bad:
            violations.append(f"{path.relative_to(PACKAGE)} imports {sorted(bad)}")
    assert not violations, "\n".join(violations)
