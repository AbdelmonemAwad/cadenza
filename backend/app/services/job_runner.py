"""Background job execution and live progress broadcasting."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError

from app.config import get_settings
from app.core import fingerprint, hashing
from app.core.cleanup import CATEGORIES as CLEANUP_CATEGORIES
from app.core.cleanup import LibraryCleaner
from app.core.dedup import DeduplicationEngine, build_dry_run_report
from app.core.organizer import Organizer
from app.core.paths import contained
from app.core.quarantine import QuarantineManager
from app.core.scanner import LibraryScanner
from app.core.transcode import LEGACY_CODECS, PRESETS, Transcoder
from app.db.base import session_scope
from app.db.models import (
    AuditLog,
    DupAction,
    DuplicateGroup,
    DuplicateMember,
    Job,
    JobState,
    Track,
    TrackStatus,
)
from app.services.enrichment import EnrichmentService

log = logging.getLogger(__name__)

JobHandler = Callable[[int, dict, bool, "JobRunner"], Awaitable[dict]]


class JobRunner:
    """Single-concurrency queue: prevents two jobs from racing on the same files."""

    def __init__(self) -> None:
        self.settings = get_settings()
        # Created in start(), not here. An asyncio.Queue binds to the running
        # loop on first use, and this class is instantiated at module import
        # where there is no loop yet -- so a queue made here would latch onto
        # whichever loop happened to touch it first and raise
        # "bound to a different event loop" for every later one.
        self._queue: asyncio.Queue[int] | None = None
        self._task: asyncio.Task | None = None
        self._current: int | None = None
        self._cancel_flags: set[int] = set()
        self._subscribers: set[asyncio.Queue] = set()
        self.handlers: dict[str, JobHandler] = {
            "scan": handle_scan,
            "dedup_analyze": handle_dedup_analyze,
            "dedup_apply": handle_dedup_apply,
            "enrich": handle_enrich,
            "organize": handle_organize,
            "convert": handle_convert,
            "fingerprint": handle_fingerprint,
            "cleanup": handle_cleanup,
            "quarantine_purge": handle_purge,
        }

    # ---- Lifecycle ----

    def _get_queue(self) -> asyncio.Queue[int]:
        if self._queue is None:
            self._queue = asyncio.Queue()
        return self._queue

    async def start(self) -> None:
        # A fresh queue per start, bound to the loop that is actually running.
        self._queue = asyncio.Queue()
        self._subscribers.clear()
        await reconcile_orphaned_jobs()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop(), name="cadenza-job-runner")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            # Awaiting the cancelled task is what lets its `finally` blocks run.
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def submit(self, kind: str, params: dict | None = None,
                     dry_run: bool | None = None) -> int:
        if kind not in self.handlers:
            raise ValueError(f"unknown job kind: {kind}")
        # get_settings(), not self.settings. `self.settings` was captured once
        # in __init__, which runs at module import, and save_settings rebuilds
        # the cache as a brand-new object -- so the runner kept the values the
        # process booted with, for ever.
        #
        # The visible half was a scheduled purge staying in preview mode after
        # the user turned preview off. The dangerous half is the other
        # direction: turning preview back ON left every scheduled enrich,
        # organize and convert executing for real until the package was
        # restarted, with the interface showing the setting as saved.
        dry = get_settings().dry_run_default if dry_run is None else dry_run
        async with session_scope() as s:
            job = Job(kind=kind, params=params or {}, dry_run=dry, state=JobState.PENDING)
            s.add(job)
            await s.flush()
            job_id = job.id
        await self._get_queue().put(job_id)
        await self.broadcast({"type": "job.queued", "job_id": job_id, "kind": kind})
        return job_id

    async def cancel(self, job_id: int) -> bool:
        self._cancel_flags.add(job_id)
        async with session_scope() as s:
            job = await s.get(Job, job_id)
            if job and job.state == JobState.PENDING:
                job.state = JobState.CANCELLED
                return True
        return job_id == self._current

    def is_cancelled(self, job_id: int) -> bool:
        return job_id in self._cancel_flags

    # ---- Main loop ----

    async def _loop(self) -> None:
        while True:
            job_id = await self._get_queue().get()
            self._current = job_id
            try:
                await self._run(job_id)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("job %s crashed", job_id)
            finally:
                self._current = None
                self._cancel_flags.discard(job_id)
                self._get_queue().task_done()

    async def _run(self, job_id: int) -> None:
        async with session_scope() as s:
            job = await s.get(Job, job_id)
            if job is None or job.state == JobState.CANCELLED:
                return
            job.state = JobState.RUNNING
            job.started_at = datetime.now(UTC).replace(tzinfo=None)
            kind, params, dry_run = job.kind, dict(job.params or {}), job.dry_run

        await self.broadcast({"type": "job.started", "job_id": job_id, "kind": kind})
        try:
            result = await self.handlers[kind](job_id, params, dry_run, self)
            # A handler that honoured a stop request returns normally, with
            # whatever it managed to do. Without this it was then recorded as
            # `done`, so a scan the user stopped halfway reported success and
            # its partial numbers looked like the whole library.
            if self.is_cancelled(job_id):
                state, message = JobState.CANCELLED, "stopped on request"
            else:
                state, message = JobState.DONE, None
        except Exception as exc:
            log.exception("job %s (%s) failed", job_id, kind)
            result, state, message = {}, JobState.FAILED, str(exc)[:1000]

        async with session_scope() as s:
            job = await s.get(Job, job_id)
            if job:
                job.state = state
                job.result = result
                job.message = message
                job.finished_at = datetime.now(UTC).replace(tzinfo=None)
                # These two columns existed, were returned by the API, and were
                # rendered in the job result panel -- and nothing ever wrote
                # them, so every job that had ever run reported 0 succeeded and
                # 0 failed however much it had done. Each handler already
                # counts its own outcome under its own name; this reads
                # whichever it used.
                succeeded, failed_count = _outcome(result)
                if succeeded is not None:
                    job.succeeded = succeeded
                if failed_count is not None:
                    job.failed = failed_count
            s.add(AuditLog(action=f"job.{kind}", job_id=job_id,
                           level="error" if state == JobState.FAILED else "info",
                           detail={"state": state.value, "result_keys": list(result)}))
        await self.broadcast({"type": "job.finished", "job_id": job_id,
                              "state": state.value, "message": message,
                              "result": _trim(result)})

    # ---- Progress and broadcasting ----

    async def progress(self, job_id: int, processed: int, total: int,
                       message: str | None = None) -> None:
        # One statement that sets both columns. Loading the row and assigning
        # the attributes let SQLAlchemy write only what had changed, so two
        # reports in flight at once -- a worker thread's last block count and
        # the stage after it -- could each land one column, and a job ended
        # reading 20000/4 for ever (issue #54). Whole pairs can still arrive
        # out of order; that is the caller's to serialise, and
        # handle_dedup_analyze does.
        values: dict = {"processed": processed, "total": total}
        if message:
            values["message"] = message[:500]
        try:
            async with session_scope() as s:
                await s.execute(update(Job).where(Job.id == job_id).values(**values))
        except OperationalError as exc:
            # Bookkeeping must never take the job with it. SQLite has one
            # writer; if the handler's own session is holding it -- enrichment
            # did, across every provider lookup -- this write waits out
            # busy_timeout and raises, and the job that was doing real work
            # died of the line meant to say how far it had got (issue #61).
            log.warning("progress for job %s was not written (%s); the job continues",
                        job_id, str(exc).splitlines()[0][:160])
        await self.broadcast({"type": "job.progress", "job_id": job_id,
                              "processed": processed, "total": total,
                              "message": message})

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    async def broadcast(self, payload: dict) -> None:
        for q in list(self._subscribers):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                # Drop a stalled subscriber rather than block the running job.
                self._subscribers.discard(q)


async def reconcile_orphaned_jobs() -> int:
    """Close out jobs a previous process left behind. Returns how many.

    The queue is rebuilt empty on every start and nothing used to look at what
    was already in the database, so a job that was pending or running when the
    package stopped -- an update, a reboot, a crash mid-scan -- stayed in that
    state for ever. The Jobs page showed a permanent "running" row, the
    dashboard counted it as active work, and the Stop button could not help
    either: `cancel` only rewrites a PENDING row and otherwise reports whether
    the job is the one currently in flight. An orphan is neither.

    Marked cancelled rather than failed: nothing went wrong with the job, it
    simply did not survive a restart, and `failed` is a signal the user should
    be able to trust.

    Module level, not a method: it touches no instance state, and the runner is
    a singleton whose task binds to whichever loop first started it -- so a
    test that drove start()/stop() to reach this would fight the event loop
    rather than exercise the behaviour.
    """
    async with session_scope() as s:
        orphans = list((await s.execute(
            select(Job).where(Job.state.in_((JobState.RUNNING, JobState.PENDING)))
        )).scalars().all())
        for job in orphans:
            job.state = JobState.CANCELLED
            job.message = "stopped when Cadenza restarted"
            job.finished_at = datetime.now(UTC).replace(tzinfo=None)

    if orphans:
        log.info("closed %d job(s) left behind by a previous run", len(orphans))
    return len(orphans)


# Each handler counts its outcome under the name that reads best in its own
# result -- a scan reports `added`, a conversion `converted`, an organize run
# `moved`. Rather than make every handler also fill in two generic columns and
# risk them drifting apart, the generic pair is derived from whichever key the
# handler used.
_SUCCEEDED_KEYS = ("succeeded", "converted", "moved", "applied", "computed",
                   "restored", "purged", "enriched", "updated", "added")
_FAILED_KEYS = ("failed", "errors", "quarantine_failed")


def _outcome(result: dict) -> tuple[int | None, int | None]:
    def first_int(keys: tuple[str, ...]) -> int | None:
        for key in keys:
            value = result.get(key)
            if isinstance(value, bool):
                continue
            if isinstance(value, int):
                return value
            if isinstance(value, list):
                return len(value)
        return None

    return first_int(_SUCCEEDED_KEYS), first_int(_FAILED_KEYS)


def _trim(d: dict, limit: int = 4000) -> dict:
    """Keep the WebSocket payload small; the full result stays in the database."""
    try:
        if len(json.dumps(d, default=str)) <= limit:
            return d
    except (TypeError, ValueError):
        pass
    return {k: (v if isinstance(v, (int, float, str, bool, type(None))) else "...")
            for k, v in d.items()}


# ------------------------------- Handlers -------------------------------

async def handle_scan(job_id: int, params: dict, dry_run: bool, runner: JobRunner) -> dict:
    # A caller-supplied scan root must stay inside the library. Unconstrained,
    # it indexed any readable directory on the NAS into the database, whose
    # absolute paths were then readable back through /library/tracks.
    root = contained(params.get("path") or runner.settings.music_root,
                     runner.settings.music_root)

    async def progress(done: int, total: int, current: str) -> None:
        await runner.progress(job_id, done, total, current)

    # Indexing only, by default. The fingerprint and audio-checksum figures are
    # 94% of a scan's cost and are needed by nothing except duplicate
    # detection, so they run afterwards as their own job -- one the user can
    # watch, stop, and resume. Before this, a 3801-file library took 40 minutes
    # before it could be browsed at all; it now takes about two.
    fingerprints = bool(params.get("fingerprints", False))
    audio_md5 = bool(params.get("audio_md5", False))

    async with session_scope() as s:
        stats = await LibraryScanner(
            s, progress, should_stop=lambda: runner.is_cancelled(job_id)
        ).scan(
            root, full=bool(params.get("full")),
            compute_fingerprints=fingerprints,
            compute_audio_md5=audio_md5,
        )

    result = stats.as_dict()

    # Queue the expensive pass unless the caller did that work inline, or asked
    # not to, or the scan itself was stopped -- in which case the user wants
    # things to stop, not to start something longer.
    if not (fingerprints and audio_md5) and not stats.stopped \
            and params.get("analyze", True):
        result["analysis_job_id"] = await runner.submit(
            "fingerprint", {"path": str(root)}, dry_run=False)
    return result


async def handle_fingerprint(job_id: int, params: dict, dry_run: bool,
                             runner: JobRunner) -> dict:
    """Compute the figures duplicate detection needs, for tracks that lack them.

    Split out of the scan because it dominates it. Measured on a DS1821+:
    audio_md5 averages 1705ms per file and the fingerprint 678ms, against 64ms
    for ffprobe and 19ms for the tags. Everything Cadenza shows you -- the
    library, search, quality, artwork and lyrics coverage -- is ready without
    either of them.

    Resumable by construction: it selects the tracks still missing a value and
    commits each batch, so stopping it and starting it again continues rather
    than repeats. That also makes it safe to run on a schedule.
    """
    scope = str(contained(params["path"], get_settings().music_root)) \
        if params.get("path") else None
    settings = get_settings()
    want_fingerprints = settings.acoustic_enabled

    async with session_scope() as s:
        stmt = select(Track).where(Track.status == TrackStatus.ACTIVE)
        if scope:
            stmt = stmt.where(Track.path.startswith(os.path.join(scope, "")))
        missing = Track.audio_md5.is_(None)
        if want_fingerprints:
            missing = missing | Track.fingerprint.is_(None)
        stmt = stmt.where(missing)
        pending = [(t.id, t.path) for t in (await s.execute(stmt)).scalars().all()]

    total = len(pending)
    done = computed = failed = 0
    await runner.progress(job_id, 0, total, "starting")

    sem = asyncio.Semaphore(max(1, settings.workers))

    async def one(track_id: int, path_str: str) -> tuple[int, str | None, str | None]:
        async with sem:
            path = Path(path_str)
            if not path.is_file():
                return track_id, None, None
            md5 = await hashing.audio_stream_md5_async(path)
            fpr = None
            if want_fingerprints:
                result = await fingerprint.compute_async(path)
                fpr = result.fingerprint
            return track_id, md5, fpr

    batch = 25
    for start in range(0, total, batch):
        if runner.is_cancelled(job_id):
            break
        chunk = pending[start:start + batch]
        results = await asyncio.gather(*(one(tid, p) for tid, p in chunk),
                                       return_exceptions=True)
        async with session_scope() as s:
            for item in results:
                done += 1
                if isinstance(item, BaseException):
                    failed += 1
                    continue
                track_id, md5, fpr = item
                if md5 is None and fpr is None:
                    continue
                track = await s.get(Track, track_id)
                if track is None:
                    continue
                if md5:
                    track.audio_md5 = md5
                if fpr:
                    track.fingerprint = fpr
                computed += 1
        await runner.progress(job_id, done, total, chunk[-1][1])

    return {"candidates": total, "computed": computed, "failed": failed,
            "stopped": done < total}


class ProgressRelay:
    """Applies progress reports in the order they were made, from any thread.

    `run_coroutine_threadsafe` scheduled each report as its own coroutine and
    awaited none of them, so they ran concurrently and committed in whatever
    order the database let them: the last write was not the last report, and
    a duplicate analysis could finish showing a block count from its middle
    (issue #54). One task on the loop drains a queue instead, so writes happen
    in order; a report that arrives while an earlier one is still being
    written replaces the ones waiting behind it, so a hot loop never queues
    hundreds of updates that are all stale by the time they land.
    """

    def __init__(self, runner: JobRunner, job_id: int,
                 loop: asyncio.AbstractEventLoop) -> None:
        self._runner = runner
        self._job_id = job_id
        self._loop = loop
        self._queue: asyncio.Queue[tuple[str, int, int] | None] = asyncio.Queue()
        self._task = loop.create_task(self._drain())

    def report(self, stage: str, done: int, total: int) -> None:
        """Safe from a worker thread and from the loop's own thread alike."""
        self._loop.call_soon_threadsafe(self._queue.put_nowait, (stage, done, total))

    async def _drain(self) -> None:
        while True:
            item = await self._queue.get()
            if item is None:
                return
            closing = False
            while not self._queue.empty():
                nxt = self._queue.get_nowait()
                if nxt is None:
                    closing = True
                    break
                item = nxt
            try:
                await self._runner.progress(self._job_id, item[1], item[2], item[0])
            except Exception:       # progress reporting must never fail the job
                log.debug("progress write failed", exc_info=True)
            if closing:
                return

    async def close(self) -> None:
        """Wait for every report made so far to be written."""
        self._queue.put_nowait(None)
        await self._task


async def handle_dedup_analyze(job_id: int, params: dict, dry_run: bool,
                               runner: JobRunner) -> dict:
    relay = ProgressRelay(runner, job_id, asyncio.get_running_loop())
    scope = (str(contained(params["path"], get_settings().music_root))
             if params.get("path") else None)
    try:
        async with session_scope() as s:
            report = await DeduplicationEngine(s, relay.report).analyze(
                scope_prefix=scope,
                use_acoustic=params.get("acoustic"),
            )
            summary = await build_dry_run_report(s, limit=params.get("limit", 500))
    finally:
        await relay.close()
    # Written after every relayed report, so the row ends where the job did.
    await runner.progress(job_id, 100, 100, "done")

    summary["engine"] = {
        "scanned": report.scanned,
        "clusters": len(report.clusters),
        "duplicate_files": report.duplicate_files,
        "fingerprint_comparisons": report.comparisons,
    }
    return summary


async def handle_dedup_apply(job_id: int, params: dict, dry_run: bool,
                             runner: JobRunner) -> dict:
    group_ids: list[int] | None = params.get("group_ids")
    moved = failed = freed = 0
    errors: list[str] = []

    # The plan is read in one pass and each move is then applied in its own
    # transaction. The whole loop used to share a single transaction, so a
    # failure on file 40 rolled back the rows for files 1-39 that were already
    # sitting in quarantine on disk: no QuarantineItem, no audit entry, and
    # nothing for the user to restore from. A file and the record of where it
    # went now commit together or not at all.
    async with session_scope() as s:
        stmt = select(DuplicateGroup).where(DuplicateGroup.resolved == False)  # noqa: E712
        if group_ids:
            stmt = stmt.where(DuplicateGroup.id.in_(group_ids))
        groups = list((await s.execute(stmt)).scalars().all())
        plan: list[tuple[int, str, int, int, str, int]] = []
        for g in groups:
            for m in g.members:
                action = m.proposed_action
                action = action if isinstance(action, str) else action.value
                if action != DupAction.QUARANTINE.value:
                    continue
                plan.append((g.id, g.kind, m.id, m.track.id,
                             m.track.path, m.track.size_bytes or 0))

    total = len(plan)
    if dry_run:
        return {"dry_run": True, "quarantined": total, "failed": 0,
                "freed_bytes": sum(row[5] for row in plan), "errors": []}

    touched_groups: set[int] = set()
    # Reported every twenty files and, below the loop, for the last one:
    # progress written only inside the loop left a job that moved all 838 of
    # its files reading "done 820/838" (#84), and a finished job that reads
    # short is read as one that did not finish.
    done = 0
    for done, (group_id, kind, member_id, track_id, path, size) in enumerate(plan, 1):
        if runner.is_cancelled(job_id):
            done -= 1
            break
        if done % 20 == 0:
            await runner.progress(job_id, done, total, f"group {group_id}")
        try:
            async with session_scope() as s:
                track = await s.get(Track, track_id)
                if track is None:
                    raise RuntimeError("track disappeared before it could be moved")
                await QuarantineManager(s).quarantine(
                    track, reason=f"duplicate:{kind}", group_id=group_id, job_id=job_id)
                member = await s.get(DuplicateMember, member_id)
                if member is not None:
                    member.applied = True
            moved += 1
            freed += size
            touched_groups.add(group_id)
        except Exception as exc:
            failed += 1
            errors.append(f"{path}: {exc}")

    if total:
        await runner.progress(job_id, done, total,
                              "stopped" if done < total else "done")

    # Only groups whose members were actually dealt with are closed. Marking a
    # group resolved when every move in it failed would hide the failure.
    if touched_groups:
        async with session_scope() as s:
            for g in (await s.execute(
                select(DuplicateGroup).where(DuplicateGroup.id.in_(touched_groups))
            )).scalars().all():
                g.resolved = True

    return {"dry_run": dry_run, "quarantined": moved, "failed": failed,
            "freed_bytes": freed, "errors": errors[:50]}


async def handle_enrich(job_id: int, params: dict, dry_run: bool,
                        runner: JobRunner) -> dict:
    track_ids: list[int] | None = params.get("track_ids")
    limit = int(params.get("limit", 500))
    results: list[dict] = []
    applied = skipped = failed = unmatched = 0
    unmatched_reasons: dict[str, int] = {}

    async with session_scope() as s:
        stmt = select(Track).where(Track.status == TrackStatus.ACTIVE)
        if track_ids:
            stmt = stmt.where(Track.id.in_(track_ids))
        elif params.get("only_incomplete", True):
            stmt = stmt.where(Track.tag_completeness < 0.85)
        stmt = stmt.order_by(Track.tag_completeness.asc()).limit(limit)
        tracks = list((await s.execute(stmt)).scalars().all())

        service = EnrichmentService(s)
        try:
            total = len(tracks)
            for i, t in enumerate(tracks, 1):
                if runner.is_cancelled(job_id):
                    break
                r = await service.enrich(
                    t, dry_run=dry_run,
                    overwrite=bool(params.get("overwrite", False)),
                    min_confidence=float(params.get("min_confidence", 0.55)),
                    want_artwork=params.get("artwork", True),
                    want_lyrics=params.get("lyrics", True),
                    job_id=job_id,
                )
                # Commit per track. The providers cache every response through
                # this session, so from the first lookup onwards it held the
                # database's only write lock -- for the whole run, across every
                # rate-limited network call -- and the progress write below,
                # made through another session, waited out busy_timeout and
                # killed the job at track five, every time (issue #61). A
                # track's own writes are also safe the moment it is done,
                # rather than only if the entire run gets to the end.
                await s.commit()
                if r.error:
                    failed += 1
                elif r.unmatched:
                    # Nothing confident enough from any source. An outcome,
                    # not an error: 234 of 300 on a real library once read
                    # as "234 failed" in red when nothing had failed at all.
                    unmatched += 1
                    code = r.reason_code or "low_confidence"
                    unmatched_reasons[code] = unmatched_reasons.get(code, 0) + 1
                elif r.applied or (dry_run and r.changed_fields):
                    applied += 1
                else:
                    skipped += 1
                results.append({
                    "track_id": r.track_id, "path": r.path,
                    "confidence": r.confidence, "applied": r.applied,
                    "changed": {k: list(v) for k, v in r.changed_fields.items()},
                    "sources": r.field_sources, "conflicts": r.conflicts,
                    "artwork": r.artwork, "lyrics": r.lyrics, "error": r.error,
                    "unmatched": r.unmatched, "reason": r.reason,
                    "reason_code": r.reason_code, "best_guess": r.best_guess,
                })
                if i % 5 == 0:
                    await runner.progress(job_id, i, total, t.filename)
        finally:
            await service.aclose()

    out = {"dry_run": dry_run, "processed": len(results), "applied": applied,
           "unmatched": unmatched, "skipped": skipped, "failed": failed,
           # The three situations behind "unmatched", counted apart: they have
           # different remedies, and one number hid which one a library had.
           "unmatched_reasons": unmatched_reasons,
           "items": results[:300]}
    # The tracks a name lookup cannot place are exactly the ones a fingerprint
    # can. Said here, next to the number, rather than in a document.
    if unmatched > applied and not get_settings().acoustid_api_key:
        # The code is what the interface translates; the sentence stays for
        # anyone reading the result through the API.
        out["hint_code"] = "acoustid_key"
        out["hint"] = ("Most of these could not be identified by name. A free AcoustID "
                       "key identifies a recording from its audio; add it under "
                       "Settings -> Provider API keys and run this again.")
    return out


async def handle_organize(job_id: int, params: dict, dry_run: bool,
                          runner: JobRunner) -> dict:
    async with session_scope() as s:
        stmt = select(Track).where(Track.status == TrackStatus.ACTIVE)
        if params.get("track_ids"):
            stmt = stmt.where(Track.id.in_(params["track_ids"]))
        if params.get("path"):
            scope = contained(params["path"], get_settings().music_root)
            # The separator belongs in the prefix. Without it, scoping a run to
            # /music/Rock also reorganised /music/Rockabilly and /music/Rocksteady
            # -- moving files outside the folder the user chose and pruning
            # their directories. handle_fingerprint already gets this right.
            stmt = stmt.where(Track.path.startswith(os.path.join(str(scope), "")))
        tracks = list((await s.execute(stmt)).scalars().all())

        organizer = Organizer(s)
        await organizer.recover_numbers(tracks)
        plans = organizer.plan(tracks, params.get("template"))

        movable = [p for p in plans if p.changed]
        await runner.progress(job_id, 0, len(movable), "planning")

        # The only progress call used to be that one, before apply() looped
        # over every plan without a callback -- so the Jobs page showed 0/N for
        # the whole run and kept showing it afterwards. On a library where the
        # run takes a quarter of an hour that is indistinguishable from a job
        # that has hung.
        async def on_progress(done: int, total: int, current: str) -> None:
            await runner.progress(job_id, done, total, current)

        out = await organizer.apply(plans, dry_run=dry_run, job_id=job_id,
                                    tracks_by_id={t.id: t for t in tracks},
                                    progress=on_progress,
                                    should_stop=lambda: runner.is_cancelled(job_id))

    # Both the moves and the ones that could not be planned. `if p.changed`
    # filtered out exactly the rows the `reason` field exists for: a plan
    # carrying a reason is always built with changed=False, so every template
    # error and every "no free target name" was dropped from the result the
    # user reads, and the run looked like it had simply skipped them.
    out["preview"] = [
        {"track_id": p.track_id, "from": p.src, "to": p.dst, "reason": p.reason}
        for p in movable
    ][:300]
    out["not_planned"] = [
        {"track_id": p.track_id, "path": p.src, "reason": p.reason}
        for p in plans if not p.changed and p.reason
    ][:300]
    out["unchanged"] = sum(1 for p in plans if not p.changed and not p.reason)
    return out


async def handle_cleanup(job_id: int, params: dict, dry_run: bool,
                         runner: JobRunner) -> dict:
    """Remove what a long-lived library leaves behind. Never the music.

    Every category is opt-in: with no `categories` this does nothing rather
    than guessing, because the difference between the categories is the
    difference between deleting a thumbnail cache and quarantining someone's
    hand-written lyrics.
    """
    categories = set(params.get("categories") or [])
    if not categories:
        return {"dry_run": dry_run, "note": "no categories selected",
                "removed": 0, "quarantined": 0, "rows_removed": 0,
                "by_category": {}}

    unknown = categories - set(CLEANUP_CATEGORIES)
    if unknown:
        raise ValueError(f"unknown cleanup categories: {sorted(unknown)}")

    async with session_scope() as s:
        cleaner = LibraryCleaner(s)
        await runner.progress(job_id, 0, 1, "looking for what can go")
        report = await cleaner.scan(categories, limit=int(params.get("limit", 5000)))
        await runner.progress(job_id, 0, len(report.items), "found")
        out = await cleaner.apply(report, dry_run=dry_run, job_id=job_id)

    out["preview"] = [item.as_dict() for item in report.items][:300]
    out["found"] = len(report.items)
    return out


async def handle_convert(job_id: int, params: dict, dry_run: bool,
                         runner: JobRunner) -> dict:
    """Audio format conversion. Selection is either explicit, by source codec,
    or the engine's own suggestions for legacy and oversized files."""
    preset = params.get("preset", "flac")
    if preset not in PRESETS:
        raise ValueError(f"unknown preset '{preset}'; available: {sorted(PRESETS)}")

    keep_original = bool(params.get("keep_original", True))
    # ffmpeg writes here and creates directories on the way, so an
    # unconstrained value let a caller write anywhere the container could reach.
    dest_dir = (contained(params["dest_dir"], get_settings().music_root)
                if params.get("dest_dir") else None)
    transcoder = Transcoder()

    async with session_scope() as s:
        stmt = select(Track).where(Track.status == TrackStatus.ACTIVE)
        if params.get("track_ids"):
            stmt = stmt.where(Track.id.in_(params["track_ids"]))
        elif params.get("source_codecs"):
            stmt = stmt.where(Track.codec.in_(tuple(params["source_codecs"])))
        elif params.get("legacy_only", True):
            stmt = stmt.where(Track.codec.in_(tuple(LEGACY_CODECS)))
        stmt = stmt.limit(int(params.get("limit", 200)))
        tracks = list((await s.execute(stmt)).scalars().all())

    by_path = {t.path: t.id for t in tracks}
    items = [(Path(t.path), preset) for t in tracks if Path(t.path).is_file()]
    await runner.progress(job_id, 0, len(items), f"preset={preset}")

    # Reported per file, and stoppable between files. The one progress call
    # used to be the line above: a four-hour conversion of 1,610 files read
    # 0/1610 the whole way through and after, and was taken for a run that
    # had done nothing (#81).
    async def on_progress(done: int, total: int, current: str) -> None:
        await runner.progress(job_id, done, total, current)

    results = await transcoder.batch(items, dry_run=dry_run,
                                     keep_original=keep_original, dest_dir=dest_dir,
                                     progress=on_progress,
                                     should_stop=lambda: runner.is_cancelled(job_id))

    # keep_original=false used to mean the transcoder called src.unlink(): the
    # one deletion in the whole project that skipped quarantine, ignored
    # hard_delete_allowed and left no audit entry. A failed tag copy or a
    # subtly bad conversion took the only copy of the track with it. The
    # replaced source is now moved to quarantine like any other removal, so it
    # is restorable for the retention period.
    replaced = quarantine_failed = 0
    for r in results:
        if not (r.ok and r.source_replaced) or dry_run:
            continue
        track_id = by_path.get(r.src)
        try:
            async with session_scope() as s:
                track = await s.get(Track, track_id) if track_id else None
                if track is None:
                    raise RuntimeError("source track is no longer in the library")
                await QuarantineManager(s).quarantine(
                    track, reason=f"converted:{preset}", job_id=job_id)
            replaced += 1
        except Exception as exc:
            # The conversion itself succeeded and the new file is on disk, so
            # this is not a job failure: the original simply stays put.
            quarantine_failed += 1
            log.warning("kept original %s, could not quarantine it: %s", r.src, exc)

    converted = sum(1 for r in results if r.ok)
    # A file the batch never reached because the job was stopped is not a
    # failure, and is reported apart from one.
    not_attempted = sum(1 for r in results if not r.ok and r.skipped_reason)
    return {
        "dry_run": dry_run, "preset": preset, "total": len(results),
        "converted": converted, "failed": len(results) - converted - not_attempted,
        "skipped": not_attempted, "stopped": not_attempted > 0,
        "saved_bytes": sum(r.saved_bytes for r in results),
        # What the run added to the disk. `saved_bytes` is source minus output
        # and reads the same whether the originals were kept or replaced;
        # with them kept nothing was saved and the library grew by this much.
        "written_bytes": 0 if dry_run else sum(r.dst_bytes for r in results if r.ok),
        "originals_kept": keep_original,
        "sources_quarantined": replaced,
        "sources_kept_after_error": quarantine_failed,
        "items": [{"src": r.src, "dst": r.dst, "ok": r.ok, "error": r.error,
                   "skipped_reason": r.skipped_reason,
                   "src_bytes": r.src_bytes, "dst_bytes": r.dst_bytes}
                  for r in results[:200]],
    }


async def handle_purge(job_id: int, params: dict, dry_run: bool,
                       runner: JobRunner) -> dict:
    async with session_scope() as s:
        manager = QuarantineManager(s)
        if dry_run:
            return {"dry_run": True, **(await manager.stats())}
        return await manager.purge_expired()


runner = JobRunner()
