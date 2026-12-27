"""What the package carries must be pinned, and the inventory must say so.

`backend/requirements.txt` used to pin the packages Cadenza asks for and leave
the ones they bring with them to the resolver. `docs/THIRD-PARTY.md` -- "the
inventory of every third-party component Cadenza distributes, with the version
shipped" -- then listed starlette 1.9.0 while the package carried 1.11.2, had
no row for opentelemetry-api for two releases, and nothing compared the two
(#114). Dependabot, which raises alerts only for what a manifest names, could
not see any of them either.

`scripts/check-licences.py` resolves the real wheels in CI and fails on drift.
These tests cover its comparison, and the half that needs no network: every
pin in the requirements file has its row.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "check_licences", REPO / "scripts" / "check-licences.py")
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


def test_a_wheel_that_is_not_pinned_is_reported() -> None:
    unpinned, undocumented = guard.drift(
        [("fastapi", "0.165.0"), ("starlette", "1.11.2")],
        pins={"fastapi": "0.165.0"},
        rows={"fastapi": {"0.165.0"}, "starlette": {"1.11.2"}})
    assert unpinned == ["starlette 1.11.2"]
    assert undocumented == []


def test_an_inventory_row_at_another_version_or_missing_is_reported() -> None:
    unpinned, undocumented = guard.drift(
        [("starlette", "1.11.2"), ("opentelemetry_api", "1.46.2")],
        pins={"starlette": "1.11.2", "opentelemetry-api": "1.46.2"},
        rows={"starlette": {"1.9.0"}})
    assert unpinned == []
    assert len(undocumented) == 2
    assert "1.11.2" in undocumented[0] and "1.9.0" in undocumented[0]
    assert undocumented[1] == "opentelemetry_api 1.46.2: no row"


def test_names_are_compared_the_way_pip_compares_them(tmp_path: Path) -> None:
    """A wheel is `pydantic_core-…`, the pin `pydantic-core`, the row `PyJWT`."""
    requirements = tmp_path / "requirements.txt"
    requirements.write_text(
        "# a comment\n"
        "pydantic-core==2.50.5\n"
        "pyjwt[crypto]==2.15.1   # pinned with an extra\n"
        "-r other.txt\n", encoding="utf-8")
    inventory = tmp_path / "THIRD-PARTY.md"
    inventory.write_text(
        "| Package | Version | Licence | Comes in via |\n"
        "| --- | --- | --- | --- |\n"
        "| pydantic-core | 2.50.5 | MIT | pydantic |\n"
        "| PyJWT | 2.15.1 | MIT | imported as `jwt` |\n"
        "| ffmpeg | n9.1 (BtbN) | LGPL-3.0-or-later | subprocess |\n", encoding="utf-8")

    pins = guard.pinned(requirements)
    rows = guard.documented(inventory)
    assert pins == {"pydantic-core": "2.50.5", "pyjwt": "2.15.1"}
    assert rows == {"pydantic-core": {"2.50.5"}, "pyjwt": {"2.15.1"}}
    assert guard.drift([("pydantic_core", "2.50.5"), ("PyJWT", "2.15.1")],
                       pins, rows) == ([], [])


def test_a_package_resolved_only_on_a_windows_host_is_held_to_neither() -> None:
    assert guard.drift([("tzdata", "2026.6")], pins={}, rows={}) == ([], [])


def test_every_pin_in_the_repository_has_its_inventory_row() -> None:
    """The half of the guard that needs no download: an update taken without
    its row fails here, on the developer's machine, before CI resolves a wheel."""
    pins = guard.pinned(REPO / "backend" / "requirements.txt")
    rows = guard.documented(REPO / "docs" / "THIRD-PARTY.md")
    assert len(pins) >= 40, "the transitive set is pinned too, not only the direct one"
    _, undocumented = guard.drift(sorted(pins.items()), pins, rows)
    assert undocumented == [], "docs/THIRD-PARTY.md is behind backend/requirements.txt"
