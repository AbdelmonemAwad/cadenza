<div align="center">

# Cadenza

**Music library curation for Synology NAS.**
Deduplicate by sound, not by filename. Complete your tags from five sources.
Convert formats. Never lose a file.

[![CI](https://github.com/AbdelmonemAwad/cadenza/actions/workflows/ci.yml/badge.svg)](https://github.com/AbdelmonemAwad/cadenza/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![DSM](https://img.shields.io/badge/DSM-7.x-0f7bd8.svg)](https://www.synology.com/dsm)
[![arch](https://img.shields.io/badge/arch-x86__64-lightgrey.svg)](#requirements)

[العربية](README.ar.md) · [Roadmap](docs/ROADMAP.md) · [Install](docs/INSTALL.md) · [Operations](docs/OPERATIONS.md) · [Architecture](docs/ARCHITECTURE.md) · [Third-party licences](docs/THIRD-PARTY.md) · [Contributing](CONTRIBUTING.md)

<img src="docs/images/social-preview.png" alt="Cadenza — music library curation for Synology NAS" width="880">

</div>

---

## What it does

A music library that grew over fifteen years has the same song four times: a
FLAC rip, a 192 kbps MP3 from a phone backup, an untagged copy in
`Downloads/New folder/`, and a duplicate with different cover art. Filename
comparison finds none of these. Cadenza finds all four, tells you which one to
keep and why, and moves the rest somewhere you can get them back from.

- **Four-layer duplicate detection** — byte-identical files, identical audio
  streams under different tags, acoustic fingerprint matches across formats and
  bitrates, and a textual fallback for files that cannot be fingerprinted.
- **Explainable decisions** — every copy gets a scored breakdown across eight
  criteria. You see *why* the FLAC won before anything moves, and you can
  override it.
- **Nothing is ever deleted** — flagged files move to a quarantine folder and
  restore to their original path with one click. Permanent deletion is off by
  default and must be explicitly enabled.
- **Metadata from five sources** — MusicBrainz, Apple Music, Discogs, Last.fm
  and AcoustID, merged by a per-field weighted vote rather than
  first-source-wins. Discogs knows pressing years; Apple has the best artwork;
  MusicBrainz owns the identifiers.
- **Audio conversion** — twelve FFmpeg presets, from FLAC archival down to
  Opus 96k, with tags and cover art carried across.
- **Arabic and English UI** — full right-to-left support, switchable at runtime.
- **Runs on a schedule** — cron-based background scanning and cleanup.

## Screenshots

Taken from a DS1821+ running Cadenza over a real library of 4,025 tracks.

**Dashboard** — the library at a glance: totals, duplicates found, quality,
what is in quarantine, metadata gaps and incomplete albums.

![Dashboard](docs/images/dashboard.png)

**Duplicate detection** — every group shows its match type, confidence and
saving; every copy carries a score and the reason it won or lost, and the
breakdown shows the eight criteria behind that score. Nothing moves until you
say so.

![Duplicate detection with the score breakdown open](docs/images/duplicates.png)

**Audio conversion** — twelve FFmpeg presets, whole-format conversion, and the
files the engine suggests converting and why. The original is kept by default.

![Audio conversion](docs/images/convert.png)

**Statistics** — what Cadenza has been doing over a window you choose:
activity per day, coverage for lossless, artwork and lyrics, jobs by kind.

![Statistics](docs/images/statistics.png)

**Jobs & Schedule** — recurring tasks and the history of every run, with real
start times and a Stop button that stops.

![Jobs and schedule](docs/images/jobs.png)

**Library** — browse, search and sort the index.

![Library](docs/images/library.png)

The interface is bilingual and mirrors fully for Arabic:

![Dashboard in Arabic](docs/images/dashboard-ar.png)

## Requirements

| | |
|---|---|
| **Hardware** | Synology NAS, `x86_64` — DS1821+, DVA3221, DS920+, DS1621+, and similar |
| **DSM** | 7.2 or newer |
| **Prerequisite** | None for the DSM package. Container Manager only if you choose to run the container instead |
| **Free space** | ~1 GB for the package, plus the library index |

ARM-based models (DS220j, DS223, …) are not supported: the bundled interpreter
and FFmpeg are built for `x86_64`.

## Install

Two ways, and they are equals. Pick on how you prefer to run things, not on
capability — both give you the same application.

| | **DSM package** (`.spk`) | **Container Manager** |
|---|---|---|
| Needs Docker | No | Yes |
| Managed from | Package Center | Container Manager |
| DSM desktop icon | Yes | No |
| Start/stop | Package Center | Container Manager |
| Updates | Install a newer `.spk` | Pull a newer image |
| Download | Larger — it carries its own Python and ffmpeg | Smaller `.spk`, image pulled separately |

Full walkthrough for both, including what to prepare first:
**[docs/INSTALL.md](docs/INSTALL.md)**.

### A. DSM package

The package runs Cadenza itself. It bundles its own Python interpreter, its
dependencies and static `ffmpeg`/`ffprobe`/`fpcalc`, so it needs neither Docker
nor anything else installed on the NAS.

**Nothing to prepare.** Leave the wizard's data folder empty and Cadenza keeps
its database, settings and API keys inside its own package folder — always
writable by its service account, and preserved when you update. Name a folder
only if you want the data somewhere specific, and then grant the `cadenza`
account access to it the same way as the music folder.

Wherever the data ends up, Cadenza records it and keeps using it. An update
never starts you from scratch, and if that folder ever becomes unreachable
Cadenza refuses to start and says so rather than opening an empty library.

**1.** Download the `.spk` from [Releases](https://github.com/AbdelmonemAwad/cadenza/releases).

**2.** Package Center → **Manual Install** → select the file.

**3.** The wizard asks for your music folder, the web port, the config folder
and the account to run as. Each field explains what it affects.

**4.** Open Cadenza from its DSM desktop icon, or `http://<nas-address>:8760`.

> DSM's firewall, if enabled, may need the port opened by hand under
> **Control Panel → Security → Firewall**. The install log says so if the
> package could not do it. Package Center's own *Open* button always uses 8760,
> because that value is fixed when the package is built.

### B. Container Manager

**1.** Install **Container Manager** from Package Center if it is not already there.

**2.** Download [`docker-compose.yml`](docker-compose.yml) and edit three things:

| Line | Change it to |
|---|---|
| `/volume1/music` | the real path to your music share |
| `/volume1/docker/cadenza/config` | where the database and settings should live |
| `user: "1026:100"` | the UID:GID that owns your music — find it with `id <your-dsm-user>` over SSH |

**3.** Container Manager → **Project** → **Create** → point it at that file → **Start**.

**4.** Open `http://<nas-address>:8760`.

Getting `user:` wrong is the most common mistake: files Cadenza writes end up
owned by the wrong account. Check it rather than guessing.

### Try it read-only first

Duplicate analysis and scanning never write to your library. To prove that to
yourself before granting write access, mount the library read-only:

```yaml
- /volume1/music:/music:ro
```

Scan, review the duplicate report, then switch to `:rw` when you are satisfied.

### First run

1. **Settings → Provider API keys.** Add at least an
   [AcoustID key](https://acoustid.org/new-application) (free) — acoustic
   fingerprinting is what makes cross-format duplicate detection work.
   MusicBrainz needs no key, only a contact address.
2. **Dashboard → Scan library.** A first scan hashes and fingerprints every
   file, so expect roughly 20–60 minutes for 50,000 tracks. Later scans are
   incremental and take seconds.
3. **Duplicates → Analyse.** Review the report. Nothing has moved yet.
4. When the proposed decisions look right, **Move duplicates to quarantine**.

## Security

Read this before exposing Cadenza beyond your own LAN.

### Signing in

**You choose the username and the password**, the first time you open Cadenza.
Nothing is generated, nothing is written to a file for you to go and find, and
there is no default credential — a shared one would look like protection while
giving none.

The setup endpoint works exactly once and answers `409` afterwards, so nobody
can claim an install you have already set up, and it is rate limited like
sign-in because it is reachable without a session until it is used.

Earlier versions did generate a password and write it to `initial-password.txt`.
They no longer do, and that file is removed on upgrade.

Sessions last 14 days. Changing your password ends every other session, and
**Sign out everywhere** does the same on demand if you think a session leaked.

### Known gaps in 1.0

These are real and tracked; read them before granting write access.

- **`PATCH /api/v1/settings` accepts any known field without validating the
  value** ([#6](https://github.com/AbdelmonemAwad/cadenza/issues/6)). An
  authenticated caller can repoint the paths of the binaries Cadenza executes.
  Until that is fixed, treat write access as equivalent to shell access.
- **Some destructive endpoints take parameters in the query string**
  ([#5](https://github.com/AbdelmonemAwad/cadenza/issues/5)), which keeps them
  reachable as simple cross-origin requests despite `SameSite=Strict`.
- **Provider API keys are stored in plain text** in `config/settings.json`,
  along with the Apple Music token. Protect the config volume accordingly.
- **`convert` with "keep original" turned off deletes the source outright**
  ([#8](https://github.com/AbdelmonemAwad/cadenza/issues/8)), bypassing
  quarantine and the audit log. Leave it on.

### Deployment

Keep Cadenza on a trusted network and do not port-forward it. For remote
access, put it behind DSM's reverse proxy with its own authentication.

The container runs as a normal user, never root, with `no-new-privileges`.

## Build from source

```bash
git clone https://github.com/AbdelmonemAwad/cadenza.git
cd cadenza
docker build -f docker/Dockerfile -t cadenza .   # the application image
make spk                                          # optional DSM package
```

The `.spk` build needs only `bash`, `tar` and `md5sum` — no Docker — and
produces a small package containing the compose file, the `cadenza` CLI and the
docs. It does not start the application; see the note under *Install*.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, which needs
neither Docker nor a NAS.

## How duplicate detection works

Four layers run cheapest-first, and each file is attributed to the strongest
layer that catches it.

| Layer | Method | Catches |
|---|---|---|
| `exact_file` | SHA-256 over the whole file | Literal copies |
| `exact_audio` | MD5 over the decoded audio stream | Same audio, different tags or artwork |
| `acoustic` | Chromaprint fingerprint + AcoustID | Same recording as FLAC vs MP3, any bitrate |
| `metadata` | Normalised fuzzy text match | Files that could not be fingerprinted |

The acoustic layer is the expensive one, so candidate pairs are narrowed by a
duration window plus multi-band LSH bucketing before any comparison runs.

**One calibration detail worth knowing.** Fingerprint similarity is a Hamming
bit-agreement ratio, so two *completely different* songs score around **0.50**,
not 0. The baseline is 0.5 because unrelated bits agree half the time. The
default threshold is 0.90; a re-encode of the same master lands at 0.92–0.99.
Setting the threshold below ~0.85 will produce false matches.

### Choosing which copy to keep

Eight weighted criteria, all visible in the UI:

| Criterion | Weight | Rationale |
|---|---|---|
| Format | 30% | Lossless outranks lossy |
| Bitrate | 22% | Measured against the best lossy peer in the cluster |
| Resolution | 12% | Sample rate and bit depth |
| Tag completeness | 16% | Weighted across ten fields |
| Artwork | 8% | Present, and at what resolution |
| Duration | 5% | Catches truncated copies |
| Lyrics | 4% | Synced beats plain |
| Path quality | 3% | Penalises `Downloads/`, `New folder/`, `(1)` |

When the top two scores are within 0.03 the cluster is marked **ambiguous** and
is never auto-actioned — it waits for you.

## Metadata sources

| Source | Key needed | Strongest at |
|---|---|---|
| [MusicBrainz](https://musicbrainz.org) | No (contact e-mail) | Identifiers, canonical titles |
| [AcoustID](https://acoustid.org) | Free | Identifying a recording from audio alone |
| [Apple Music](https://developer.apple.com/musickit/) | No for the catalogue (matching, artwork, track numbers, links); Developer Program only for your playlists and ISRC | Artwork, track numbers, release dates, Apple Music links |
| [Discogs](https://www.discogs.com/developers) | Free token | Pressing years, rare and regional releases |
| [Last.fm](https://www.last.fm/api) | Free | Genres, correcting misspelled artists |
| [LRCLIB](https://lrclib.net) | No | Synced lyrics |

Results are merged with a **per-field weighted vote**: each field is won by the
source with the highest (match confidence × that source's trust for that
field). Conflicts are surfaced in the UI rather than silently resolved.

## Configuration

Everything is editable in **Settings**, and stored in
`/var/packages/Cadenza/var/config/settings.json` on the NAS. Environment
variables use the `CADENZA_` prefix — see [`.env.example`](.env.example).

Path templates support `{albumartist}` `{artist}` `{album}` `{year}` `{track}`
`{disc}` `{title}` `{genre}`:

```
{albumartist}/{year} - {album}/{track:02d} - {title}
```

A field the track has no value for leaves the name together with the separator
beside it — a track with no year goes under `Album`, not `0000 - Album`, and a
track with no number is `Title`, not `00 - Title`. When the track-number tag
is missing, the number at the start of the current filename is used, so
`15 - Song.flac` keeps its 15.

## Preview, then apply

Every job that writes to the library comes in two forms, and each page offers
both. **Preview** queues a dry run and shows what would change. The second
button — **Enrich**, **Organize**, **Start conversion**, **Move to
quarantine** — asks for confirmation and queues the real run. A preview never
writes a file, so a library that has only ever been previewed looks exactly as
it did, including to a media server reading the same share.

| To… | Page | What the real run writes |
| --- | --- | --- |
| Fill in tags, artwork and lyrics | Library → *Enrich metadata* | Tags into the files, embedded artwork and `cover.jpg` beside them, `.lrc` lyrics — each as switched on under Settings |
| Rename files and arrange folders | Organize | Moves each file to the folder its template gives it, carries `.lrc`/`.cue`/`.log` companions and the album cover along, removes emptied folders |
| Change formats | Convert | New files written by FFmpeg next to the originals, which stay unless you choose to replace them (then they go to quarantine). The Jobs page counts the files as they finish, and the page reports what was written when the job ends |
| Remove duplicates | Duplicates | Moves the losing copies to quarantine |

The dashboard's quick actions are previews only.

Every page that starts a job follows it and shows what it did, in words: how
many files changed, which ones, from what to what. The Jobs page shows the
same for any job in the history. For enrichment the result also says *why* a
track was not identified — no title tag to search by, nothing found, or
candidates below the confidence threshold with the best guess shown — because
each has a different remedy.

After a real run, have your media server rescan the folder. In Plex, open the
library's **⋯** menu and choose **Scan Library Files**; choose **Refresh All
Metadata** as well if Plex should read the new tags and artwork, which it does
only when the library's *Prefer local metadata* option is on — otherwise Plex
keeps its own names and covers. Jellyfin and DSM Audio Station rescan from
their library settings.

## Safety model

This software operates on files people cannot re-download. The design reflects
that:

- Every destructive job supports `dry_run`, and **defaults to it**.
- Deletion means moving to quarantine, with the original tree mirrored so
  restores are obvious. Retention is 30 days by default.
- Permanent purge is disabled unless explicitly turned on.
- Every file mutation writes an audit-log entry with source, destination, and
  whether it can be reversed.
- A duplicate cluster must always retain exactly one copy — the API refuses
  anything else.
- The container runs as a normal user, never root, so files written into your
  share stay owned by you.

## Project layout

```
backend/     FastAPI service, engines, providers, tests
frontend/    React + TypeScript UI with en/ar i18n
docker/      Dockerfile, compose file, nginx config, entrypoint
packaging/   Synology .spk build scripts and DSM metadata
docs/        Architecture notes
```

## Licence

[MIT](LICENSE).

Cadenza is not affiliated with Synology, Apple, MusicBrainz, Discogs or Last.fm.
Respect each provider's terms of service and rate limits when configuring keys.
