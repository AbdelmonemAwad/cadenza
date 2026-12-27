"""An unmatched track says which of three things happened to it.

On a real library 235 of 481 tracks came back "no confident match (0.00 <
0.55); nothing was changed" -- one sentence for three situations with three
different remedies (#116):

  untagged        the file has no title tag, so no source could be asked by
                  name at all, and its fingerprint is not one AcoustID knows
  not_found       it was asked for by name and nothing came back
  low_confidence  candidates came back, below the threshold -- and the best
                  one was thrown away, so nobody could judge the threshold
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pytest

from app.db.base import SessionFactory, init_db
from app.db.models import Track, TrackStatus
from app.providers.aggregator import MergedResult
from app.providers.base import TrackMetadata
from app.services import job_runner
from app.services.enrichment import EnrichmentService
from app.services.job_runner import handle_enrich, runner

pytestmark = pytest.mark.asyncio


class _Aggregator:
    def __init__(self, merged: MergedResult) -> None:
        self.merged = merged

    async def identify(self, **_kw) -> MergedResult:
        return self.merged

    async def aclose(self) -> None:
        return None


def _track(tmp_path: Path, **tags) -> Track:
    song = tmp_path / "song.mp3"
    song.write_bytes(b"\x00" * 1024)
    return Track(id=1, path=str(song), filename="song.mp3", ext=".mp3",
                 status=TrackStatus.ACTIVE, size_bytes=1024, **tags)


async def _enrich(track: Track, merged: MergedResult):
    service = EnrichmentService(None, aggregator=_Aggregator(merged))  # type: ignore[arg-type]
    return await service.enrich(track, dry_run=True, min_confidence=0.55)


async def test_a_file_with_no_title_and_no_candidates_is_untagged(tmp_path: Path) -> None:
    result = await _enrich(_track(tmp_path), MergedResult())
    assert result.unmatched and result.error is None
    assert result.reason_code == "untagged"
    assert "no title tag" in (result.reason or "")
    assert result.best_guess is None


async def test_a_tagged_file_nothing_answered_for_is_not_found(tmp_path: Path) -> None:
    result = await _enrich(_track(tmp_path, title="Aktar Wahed", artist="Amr Diab"),
                           MergedResult())
    assert result.reason_code == "not_found"
    assert result.best_guess is None


async def test_a_lyrics_hit_alone_is_not_a_candidate(tmp_path: Path) -> None:
    merged = MergedResult(overall_confidence=0.0, candidates_by_source={"lrclib": 1})
    result = await _enrich(_track(tmp_path, title="Aktar Wahed", artist="Amr Diab"), merged)
    assert result.reason_code == "not_found"


async def test_a_near_miss_keeps_the_best_guess_it_turned_down(tmp_path: Path) -> None:
    merged = MergedResult(
        metadata=TrackMetadata(title="Aktar Wahed", artist="Amr Diab",
                               album="Aktar Wahed", year=2001),
        overall_confidence=0.41, candidates_by_source={"musicbrainz": 3, "discogs": 1})
    result = await _enrich(_track(tmp_path, title="Aktar wa7ed"), merged)
    assert result.unmatched and result.reason_code == "low_confidence"
    assert "0.41" in (result.reason or "") and "0.55" in (result.reason or "")
    assert result.best_guess == {"title": "Aktar Wahed", "artist": "Amr Diab",
                                 "album": "Aktar Wahed", "year": 2001}
    assert result.confidence == 0.41


@dataclass
class _Outcome:
    track_id: int
    path: str
    confidence: float = 0.0
    applied: bool = False
    changed_fields: dict = field(default_factory=dict)
    field_sources: dict = field(default_factory=dict)
    conflicts: list = field(default_factory=list)
    artwork: None = None
    lyrics: None = None
    error: str | None = None
    unmatched: bool = False
    reason: str | None = None
    reason_code: str | None = None
    best_guess: dict | None = None


async def test_the_job_counts_each_reason_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    await init_db()
    async with SessionFactory() as s:
        tracks = [Track(path=f"/music/reason-{i}.mp3", filename=f"reason-{i}.mp3", ext=".mp3",
                        status=TrackStatus.ACTIVE, size_bytes=1000, tag_completeness=0.1)
                  for i in range(5)]
        s.add_all(tracks)
        await s.commit()
        ids = [t.id for t in tracks]

    guess = {"title": "Aktar Wahed", "artist": "Amr Diab"}
    plan = {ids[0]: {"unmatched": True, "reason_code": "untagged"},
            ids[1]: {"unmatched": True, "reason_code": "untagged"},
            ids[2]: {"unmatched": True, "reason_code": "not_found"},
            ids[3]: {"unmatched": True, "reason_code": "low_confidence",
                     "confidence": 0.41, "best_guess": guess},
            ids[4]: {"applied": True, "confidence": 0.9,
                     "changed_fields": {"year": (None, 1999)}}}

    class FakeService:
        def __init__(self, session, **_kw):
            self.session = session

        async def enrich(self, track, **_kw):
            return _Outcome(track_id=track.id, path=track.path, **plan[track.id])

        async def aclose(self):
            return None

    monkeypatch.setattr(job_runner, "EnrichmentService", FakeService)
    out = await handle_enrich(0, {"track_ids": ids, "limit": 10}, True, runner)

    assert out["unmatched"] == 4
    assert out["unmatched_reasons"] == {"untagged": 2, "not_found": 1, "low_confidence": 1}
    near_miss = next(i for i in out["items"] if i["reason_code"] == "low_confidence")
    assert near_miss["best_guess"] == guess and near_miss["confidence"] == 0.41
