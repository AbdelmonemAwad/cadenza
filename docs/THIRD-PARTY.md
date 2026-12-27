# Third-Party Licences

Inventory of every third-party component Cadenza distributes, with the version
shipped, the licence it carries, and how the code is actually used.

Cadenza itself is MIT (`LICENSE`, "Copyright (c) 2026 Cadenza Project").

Two artefacts are covered here, and they ship the same set of components:

- the Synology package built by `packaging/synology/build-native-payload.sh`,
  which vendors a CPython interpreter, every wheel in `backend/requirements.txt`,
  and three native binaries;
- the container image built by `docker/Dockerfile`, which pip-installs the same
  `backend/requirements.txt` (line 28) on top of a base image.

Everything below was read from the shipped wheels' own `dist-info/METADATA` and
from the upstream licence files in the binary archives. Where a package
publishes no SPDX identifier, the section [How this inventory was
produced](#how-this-inventory-was-produced) records what the identifier was
inferred from.

## How to read the "used as" column

| Term | Meaning |
| --- | --- |
| imported | Cadenza's own source contains an `import`; the code runs inside Cadenza's interpreter process. |
| in-process | No literal `import` in `backend/app`, but the module is loaded into the same interpreter at runtime by something that is imported (uvicorn, SQLAlchemy, starlette, PyJWT). Legally identical to "imported". |
| transitive | Pulled in as a dependency of a dependency; loaded in the same interpreter when the dependent code path runs. |
| subprocess | A separate executable launched with `subprocess.run()`. Its own process, its own address space. |
| shipped, unused | Present in the payload but never loaded. |

The distinction between the first three and `subprocess` is the one that carries
legal weight. It is explained in [Why linkage matters](#why-linkage-matters).

## Copyleft components

These six components carry copyleft licences. They are listed separately because
they are the ones that constrain how Cadenza may be distributed.

| Component | Version | Licence | Copyleft | Used as |
| --- | --- | --- | --- | --- |
| mutagen | 1.48.1 | GPL-2.0-or-later | strong | **imported** |
| ffmpeg | n9.1 at `b19b76de55` (BtbN, linux64 lgpl-shared) | LGPL-3.0-or-later | weak | subprocess |
| ffprobe | n9.1 at `b19b76de55` (BtbN, linux64 lgpl-shared) | LGPL-3.0-or-later | weak | subprocess |
| fpcalc | 1.5.1 (chromaprint, linux-x86_64) | LGPL-2.1-only | weak | subprocess |
| certifi | 2026.11.20 | MPL-2.0 | file-level | transitive |

### mutagen 1.48.1 — GPL-2.0-or-later, imported

Tag reading and writing. Imported into Cadenza's own modules, so it runs in the
same interpreter process as Cadenza's MIT-licensed code. This is the unresolved
item; see [The open question](#the-open-question-mutagen).

Licence determined from `mutagen-1.48.1.dist-info/METADATA`
(`License: GPL-2.0-or-later`, plus the GPLv2+ classifier); full text in
`mutagen-1.48.1.dist-info/COPYING`.

### Unidecode — removed

It was pinned directly at `backend/requirements.txt` and is GPL-2.0-or-later,
but it was imported nowhere: a repository-wide, case-insensitive search returned
exactly one hit, the requirements line itself. It was not a transitive
dependency either — removing the pin removes it from the resolved tree
entirely, so nothing else needed it.

It was nevertheless distributed, into the container image by
`docker/Dockerfile` and into the native payload by
`packaging/synology/build-native-payload.sh`. That put a copyleft component
inside an MIT-licensed package in exchange for no functionality at all.

The pin was deleted. Arabic and Latin normalisation is done by
`backend/app/core/dedup.py` without it. A comment in `requirements.txt` records
why it is absent, so it is not innocently added back.

### ffmpeg and ffprobe n9.1 — LGPL-3.0-or-later, subprocess

Downloaded by `packaging/synology/build-native-payload.sh` from BtbN's builds
(`github.com/FFmpeg-Builds/FFmpeg-Builds`): the archive
`ffmpeg-n9.1-7-gb19b76de55-linux64-lgpl-shared-9.1.tar.xz` of the release
`autobuild-2026-11-30-12-45`, checked against its sha256. The binaries land in
`STAGE/bin/`, the shared `libav*` objects in `STAGE/ffmpeg-lib/`.

One exact archive is pinned (`FFMPEG_RELEASE`, `FFMPEG_ASSET` and
`FFMPEG_SHA256` in that script), so every build of a commit carries the same
FFmpeg, built from commit `b19b76de55`. Until 2.12.2 the pin was to a branch of
the floating `latest` release, which carries only the branches upstream still
maintains: the 7.1 build vanished from it in 2026 and the 9.0 build a few
months later, and both times every package build failed at the download until
the pin moved. The last build of each month is kept for two years, so this pin
holds until November 2028. When it moves, the mentions above move with it.

Both are invoked only through `subprocess.run()`:

- `ffprobe` — `backend/app/core/audio_probe.py:61` (the preflight) and `:89`
- `ffmpeg` — `backend/app/core/audio_probe.py:154`, plus transcode paths

**The version is LGPL 3, not LGPL 2.1.** BtbN's `lgpl-shared` variant resolves
through `variants/linux64-lgpl-shared.sh` → `defaults-lgpl-shared.sh` →
`defaults-lgpl.sh`, which sets `FF_CONFIGURE="--enable-version3 --disable-debug"`
and `LICENSE_FILE="COPYING.LGPLv3"`; the build then copies that file into the
archive root as `LICENSE.txt`. `--enable-version3` is forced because the variant
unconditionally enables the Apache-2.0 OpenCORE AMR and VMAF libraries.

The in-source comment at `build-native-payload.sh:27-31` reasons correctly that
choosing the `lgpl` variant avoids the GPL-only x264/x265 components, but it
stops one step short of that conclusion: avoiding GPL does not land on LGPL 2.1,
it lands on LGPL 3.

The difference is not pedantic:

- LGPL-2.1-or-later can be absorbed into GPL-2.0-only code; LGPL-3.0 cannot. If
  anything else in the bundle were GPL-2.0-only, the compatibility analysis
  would change.
- LGPLv3 is a set of additional permissions over GPLv3, so GPLv3's patent grant
  (§11), its patent-retaliation and termination regime (§8), and the
  Installation Information requirement reachable through LGPLv3 §4(e) apply.
  Cadenza ships as a `.spk` installed on a consumer NAS, which is the User
  Product fact pattern those clauses were written for. None of this exists under
  LGPL 2.1.
- The text that must accompany distribution is `COPYING.LGPLv3` plus the GPLv3
  text it incorporates — not `COPYING.LGPLv2.1`.

The aggregate is more precisely
`LGPL-3.0-or-later AND Apache-2.0 AND (BSD/MIT/ISC permissive components)`.

### fpcalc 1.5.1 — LGPL-2.1-only, subprocess

Chromaprint's audio fingerprinter, downloaded from
`chromaprint-fpcalc-1.5.1-linux-x86_64.tar.gz` and shipped as a single
self-contained binary (no accompanying libraries are staged). Invoked only via
`subprocess.run()` at `backend/app/core/fingerprint.py:35-37`.

Upstream `LICENSE.md` at tag v1.5.1 states that the work as a whole is licensed
under LGPL 2.1, with **no "or any later version" grant** — so this is
LGPL-2.1-*only*, unlike the ffmpeg binaries above. Chromaprint's own code is
MIT; the LGPL attaches because the v1.5.1 release binaries incorporate parts of
FFmpeg 4.4.1. A fuller expression is `MIT AND LGPL-2.1-only`; the effective
licence of the distributed binary is LGPL-2.1-only. Sections 4 and 6 apply to
redistribution of the binary.

Note that the MIT-licensed Python wrapper (`pyacoustid`) and this LGPL binary are
distinct components with distinct licences.

### certifi 2026.11.20 — MPL-2.0, transitive

CA certificate bundle, pulled in by both `httpx` (`Requires-Dist: certifi`) and
`requests` (`certifi>=2023.5.7`). MPL-2.0 is file-level copyleft: modifications
to certifi's own files must be published under MPL, but it imposes nothing on
code that merely uses it. Cadenza does not modify it. Licence text at
`certifi-2026.11.20.dist-info/licenses/LICENSE`.

## Permissive components

### Imported by Cadenza's own code

| Package | Version | Licence | Used as |
| --- | --- | --- | --- |
| fastapi | 0.165.0 | MIT | imported (14 files under `backend/app`) |
| sqlalchemy | 2.1.9 | MIT | imported (19 files) |
| pydantic | 2.14.4 | MIT | imported (9 files) |
| rapidfuzz | 3.14.6 | MIT | imported (5 files) |
| httpx | 0.29.0 | BSD-3-Clause | imported (2 files); pinned with the `[http2]` extra |
| pydantic-settings | 2.16.3 | MIT | imported (1 file) |
| pyacoustid | 1.3.1 | MIT | imported at `backend/app/core/fingerprint.py:63` |
| tenacity | 9.2.1 | Apache-2.0 | imported (1 file) |
| PyJWT | 2.15.1 | MIT | imported as `jwt` (1 file); pinned with the `[crypto]` extra |
| APScheduler | 3.11.3 | MIT | imported (1 file) |
| pillow | 13.0.0 | MIT-CMU | imported as `PIL` (1 file). Publishes `manylinux_2_28` wheels only, which is why the package downloads that tag first |

### Direct pins loaded in-process, without a literal import

| Package | Version | Licence | Loaded by |
| --- | --- | --- | --- |
| uvicorn | 0.54.0 | BSD-3-Clause | the entry point itself — `python -m uvicorn app.main:app` (`packaging/synology/scripts/start-stop-status:92`); pinned bare, not `uvicorn[standard]` |
| websockets | 17.4 | BSD-3-Clause | uvicorn, to serve the `/jobs/stream` websocket declared at `backend/app/api/v1/jobs.py:83` |
| h11 | 0.16.0 | MIT | uvicorn, for HTTP/1.1 |
| aiosqlite | 0.22.1 | MIT | SQLAlchemy, via the `sqlite+aiosqlite:///` URL at `backend/app/config.py:139` |
| greenlet | 3.5.6 | MIT AND PSF-2.0 | SQLAlchemy's async bridge |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause (licensee's choice) | PyJWT, for ES256 Apple Music token signing |
| python-multipart | 0.0.34 | Apache-2.0 | starlette, for multipart form parsing |

### Transitive dependencies

Pinned in `backend/requirements.txt` under their own heading since 2.12.2, at
the versions below. Before that they were left to the resolver, and this table
recorded what one build had carried: by December 2026 fourteen of its rows
named a version other than the one shipping, and opentelemetry-api, which
FastAPI requires, had no row at all. `scripts/check-licences.py` now fails the
build when the package would carry a wheel that is not pinned, or that has no
row in this document at that version.

| Package | Version | Licence | Comes in via |
| --- | --- | --- | --- |
| starlette | 1.11.2 | BSD-3-Clause | fastapi |
| pydantic-core | 2.50.5 | MIT | pydantic |
| annotated-types | 0.8.0 | MIT | pydantic |
| annotated-doc | 0.0.7 | MIT | fastapi |
| opentelemetry-api | 1.46.2 | Apache-2.0 | fastapi. The API package alone: no SDK or exporter is installed, and Cadenza's own code never imports it |
| typing-inspection | 0.4.5 | MIT | fastapi, pydantic, pydantic-settings |
| typing-extensions | 4.16.0 | PSF-2.0 | fastapi |
| anyio | 4.16.0 | MIT | starlette, httpx |
| idna | 3.22 | BSD-3-Clause | httpx, anyio, requests |
| httpcore | 1.0.9 | BSD-3-Clause | httpx; pinned since h11 0.16 needs it |
| h2 | 4.4.1 | MIT | the `httpx[http2]` extra |
| hpack | 4.2.0 | MIT | h2 |
| hyperframe | 6.2.1 | MIT | h2 |
| click | 8.5.1 | BSD-3-Clause | uvicorn |
| cffi | 2.1.1 | MIT-0 | cryptography |
| pycparser | 3.12 | BSD-3-Clause | cffi |
| python-dotenv | 1.2.5 | BSD-3-Clause | pydantic-settings |
| tzlocal | 5.4.5 | MIT | APScheduler |
| audioread | 3.1.0 | MIT | pyacoustid |
| requests | 2.34.2 | Apache-2.0 | pyacoustid |
| charset-normalizer | 3.5.3 | MIT | requests |
| urllib3 | 2.8.1 | MIT | requests |

## Resolved but not shipped

One package appears when dependencies are resolved on a Windows host, because
of an environment marker. The payload is built for `manylinux_2_28_x86_64`, so
it is not present in anything Cadenza distributes. It is listed only so the
difference between a Windows `pip list` and this inventory is not mistaken for
an omission, and it is the one name `scripts/check-licences.py` holds to
neither a pin nor a row when run on Windows.

| Package | Version | Licence | Why it is absent |
| --- | --- | --- | --- |
| tzdata | 2026.6 | Apache-2.0 | tzlocal requires it under `platform_system == "Windows"` |

## Why linkage matters

Copyleft obligations turn on whether the licensed code and Cadenza's code form a
single work. The practical test used throughout this document is the process
boundary.

**Importing a module creates a combined work.** When `backend/app` executes
`import mutagen`, the interpreter loads mutagen's bytecode into the same process
and the same address space as Cadenza's own modules. They share a namespace, pass
objects to each other directly, and cannot be separated at runtime — Cadenza does
not function without it. Under the GPL's own reading, the result is a derivative
or combined work, and the GPL's terms extend to the whole of what is distributed.
That is what makes the mutagen question below a genuine question.

**Launching a program in a subprocess does not.** `ffmpeg`, `ffprobe` and
`fpcalc` are executed via `subprocess.run()`. Each runs as a separate operating
system process with its own memory; the only thing crossing the boundary is a
command line in and bytes out. This is arm's-length communication at a defined
interface, not linkage. Under the FSF's own reading of what constitutes a single
program, invoking a separate executable this way keeps the two works separate,
and the copyleft of the invoked program does not reach Cadenza's source.

What *does* survive the process boundary is the obligation attached to
**distributing** those binaries. Cadenza ships them inside the package, so the
LGPL's redistribution terms apply to the binaries themselves regardless of how
they are invoked. That is the subject of the next section.

Two further notes:

- Shipping a component without importing it (Unidecode) still counts as
  distribution. The obligation follows from putting the bytes in the package, not
  from calling into them.
- The `subprocess` reasoning applies to the executables. It says nothing about
  the wheels, all of which run in-process.

## The LGPL source-delivery obligation

LGPL-3.0 (ffmpeg, ffprobe) and LGPL-2.1 (fpcalc) both permit distributing the
binaries inside a larger, differently licensed work. In exchange, distribution
must be accompanied by:

1. a copy of the applicable licence text — `COPYING.LGPLv3` together with the
   GPLv3 text it incorporates for the ffmpeg binaries, and the LGPL 2.1 text for
   fpcalc;
2. the corresponding source for the LGPL-covered work, or a written offer to
   supply it;
3. for LGPLv3 specifically, the means to relink or replace the library (§4), and
   Installation Information where the product is a User Product (§4(e), via
   GPLv3 §6) — directly relevant here, since Cadenza is installed on a consumer
   NAS.

### Current status

Both deliverables the package can carry are in place, and CI checks each of
them:

- **Licence texts.** `build-native-payload.sh` copies the ffmpeg archive's
  `LICENSE.txt` — the LGPLv3 text — to `doc/licences/ffmpeg-LICENSE.txt`,
  fetches chromaprint's `LICENSE.md` to `doc/licences/fpcalc-LICENSE.md`, and
  writes `doc/licences/README.txt` saying which program is covered by which
  text. The package job in `.github/workflows/ci.yml` fails when any of the
  three is missing, or when the ffmpeg text is not an LGPL version 3 text.
- **Corresponding source.** The same script downloads the source archive for
  the exact ffmpeg commit the shipped binaries report (`ffmpeg-<commit>.tar.gz`,
  or the tagged tarball for a plain release build) and chromaprint's v1.5.1
  tarball (`chromaprint-1.5.1.tar.gz`), and stops the build if either cannot
  be obtained, so binaries without their source never reach the stage. The
  release job attaches both archives to the GitHub release next to the `.spk`.
  Since 2.10.11 it verifies that both are present before it publishes and
  fails otherwise, and a rerun of a failed build replaces the artifact of the
  failed attempt rather than adding a second one under the same name — the
  way 2.10.8 came to be published with the ffmpeg source and no chromaprint
  source (issue #71; that file was uploaded to the release by hand).

One point is stated here, not resolved. The ffmpeg build shipped is BtbN's
*shared* LGPL variant: `ffmpeg` and `ffprobe` load the libraries from the
package's `lib/` directory at run time, so a user can replace them there.
This document does not claim that this alone satisfies LGPLv3 §4(e) on a DSM
appliance.

## The open question: mutagen

**The repository is MIT. mutagen is GPL-2.0-or-later. Cadenza imports it into
the same interpreter.** Those three facts are each verified above and they are
in tension. This document does not claim the tension is resolved.

The argument that it is a problem: importing mutagen puts GPL code in Cadenza's
process, forming a combined work. The GPL requires that a combined work be
distributed under GPL terms. An MIT `LICENSE` file at the root of a package that
ships and imports GPL code does not, on that reading, describe what is actually
being distributed — the recipient's rights in the combination are governed by
the GPL, whatever the root file says.

Counter-arguments exist — over what counts as a derivative work for a
dynamically imported interpreted module, and over whether the choice is Cadenza's
to make as the copyright holder of its own code. They are not settled here, and
none of them has been tested against this particular arrangement.

The realistic options, none of which has been chosen:

| Option | Effect |
| --- | --- |
| Relicense Cadenza as GPL-2.0-or-later | Removes the conflict; changes the terms for every downstream user. |
| Replace mutagen with a permissively licensed tag library | Keeps MIT; requires reworking the tag read/write paths. |
| Move tag handling behind a process boundary | Applies the same reasoning used for ffmpeg; substantial architectural change. |
| Document the combination and accept GPL terms for the distributed whole | Keeps the code; means the released package is effectively GPL, and the root `LICENSE` must say so. |

Tracked at <https://github.com/AbdelmonemAwad/cadenza/issues/23>. Until that
issue is resolved, treat the licence of the *distributed package* as unsettled,
distinct from the licence of the *source repository*.

The Unidecode finding above is bundled into the same issue, but it is a
different kind of problem: it needs a one-line deletion, not a decision.

## How this inventory was produced

Every wheel entry was read from that wheel's own `dist-info/METADATA` in the
resolved payload, not from a summary tool. Python packaging is mid-migration
from the legacy free-text `License:` field to PEP 639 `License-Expression:`, so
the source of each identifier varies and is worth recording:

- **PEP 639 `License-Expression`** (an actual SPDX identifier, most reliable):
  fastapi, starlette, pydantic, pydantic-core, pydantic-settings, sqlalchemy,
  uvicorn, websockets, httpx, httpcore, h2, hpack, hyperframe, anyio, idna,
  mutagen, pyacoustid, audioread, pillow, PyJWT, cryptography, cffi,
  pycparser, tenacity, rapidfuzz, python-multipart, python-dotenv, click,
  greenlet, tzlocal, urllib3, opentelemetry-api, annotated-types,
  annotated-doc, typing-inspection, typing-extensions.
- **Legacy `License:` field carrying a valid SPDX string**: APScheduler,
  certifi, charset-normalizer, h11, requests, tzdata.
- **Classifier only, no licence field at all**: aiosqlite, which carries
  `Classifier: License :: OSI Approved :: MIT License` and nothing more.

The three native binaries were identified from their upstream build definitions
and licence files rather than from any packaged metadata, since they carry none:
BtbN's `variants/` scripts for ffmpeg and ffprobe, and chromaprint's `LICENSE.md`
at tag v1.5.1 for fpcalc.

The `used as` classification was established by searching `backend/app` for
import sites and by tracing `Requires-Dist` chains from the direct pins in
`backend/requirements.txt`. "Direct pin" and "imported" are separate axes: a
package can be pinned directly and never imported (uvicorn, websockets), and
the bucketing above keeps them apart.

Update this inventory whenever `backend/requirements.txt`, the FFmpeg pin or
`FPCALC_URL` changes. For the wheels the version column is checked on every
build: `scripts/check-licences.py` downloads what the package will carry and
compares each wheel with its pin and with its row here, and
`backend/tests/test_licence_inventory_guard.py` checks every pin against its
row without a download.
