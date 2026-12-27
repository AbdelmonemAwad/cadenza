# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project adheres to [Semantic Versioning](https://semver.org/).

## [2.13.0] - 2026-12-27

### Added

- **Every job says what it did, where you started it.** The Jobs page printed
  a result as raw JSON — a few hundred lines for an enrichment — and Library
  and Duplicates said "queued" and nothing more. A shared result view now
  renders every kind of job in words and tables: what a scan found, what an
  enrichment wrote to which track and from which value, what moved, what was
  converted, what went to quarantine, what failed and why. Library follows
  the enrichment it queued and Duplicates the quarantine job, the way
  Organize and Convert already did; the Jobs page shows the same view for any
  job, with readable names for job kinds and states, and the stored JSON one
  click away. (#116)
- **Enrichment says why a track was not identified.** 235 of 481 tracks once
  came back with the same sentence, "no confident match (0.00 < 0.55)". They
  are three situations with three remedies, and the result now counts them
  apart: the file has no title tag and an unknown fingerprint, so nothing
  could be asked by name; it was asked for and nothing was found; or
  candidates came back below the threshold — and for those the best guess is
  kept with its confidence, so the threshold can be judged instead of
  guessed. (#116)

### Fixed

- **Arabic paths read in the right order.** A path with Arabic folders was
  laid out right to left as one piece, so `عمرو دياب/2003 - أكتر واحد/03 -
  Song.mp3` showed its year and track number moved between folders — in the
  plan of a move, in the activity log, everywhere a path is printed. Each
  part of a path is now isolated and the path always reads from its root.
  Sizes such as "2.0 KB" no longer flip to "KB 2.0" inside Arabic text, and a
  file name in the Jobs table keeps its order.
- The Library page no longer scrolls sideways: two fields of the enrichment
  panel were wider than their column.
- Organize and Convert show the reason a job failed, not the word "failed".

## [2.12.2] - 2026-12-27

### Security

- **Vite 6.4.6 and react-router 7.18.8.** Vite 6.4.5's development server,
  when exposed on the network, permitted remote code execution; react-router
  below 7.18.5 had an unauthenticated denial of service through unbounded
  route matching and a prototype pollution in its vendored deserialiser. Two
  transitive development dependencies that `npm audit` flagged move as well:
  nanoid 3.3.20 and semver 6.3.2. The audit of the lock file is clean.
- One advisory stays open because no fix exists yet: Pillow's `ImageMath`
  integer division (CVE-2026-137940), in every release up to the newest,
  13.0.0. Cadenza imports `PIL.Image` in one file and never `ImageMath`, so
  the affected code is not reachable from it.

### Changed

- **The backend group for December.** FastAPI 0.156.8 → 0.165.0, websockets
  17.4, pydantic 2.14.4, pydantic-settings 2.16.3, SQLAlchemy 2.1.9, httpx
  0.29.0, python-multipart 0.0.34; pytest 9.2.0, pytest-asyncio 1.5.0 and
  ruff 0.17.6 for the suite. Five Dependabot pull requests proposed these
  and could not merge as they stood; the set passes the whole suite and the
  licence check. The image publish job moves to docker/login-action v4.
  (#112)

### Fixed

- **The package builds again.** Every package build had been failing at its
  first external download: the script fetched "the 9.0 branch" from the
  floating `latest` release of BtbN's FFmpeg builds, which carries only the
  branches upstream still maintains, and 9.0 had dropped out — the way 7.1
  did in September. One exact archive is pinned now, FFmpeg n9.1 at commit
  `b19b76de55` from the month-end release of 30 November 2026, and checked
  against its sha256 on every build. Month-end releases are kept for two
  years, so the pin holds until November 2028, and every build of a commit
  carries the same FFmpeg. (#115)
- **Everything the package carries is pinned, and the inventory is checked
  against it.** The twenty-two libraries that the pinned ones bring with them
  were left to the resolver, so they changed with the day of the build:
  `docs/THIRD-PARTY.md` listed starlette 1.9.0 while 1.11.2 shipped, fourteen
  rows in all named another version, and opentelemetry-api — which FastAPI
  requires — had shipped for two releases without a row. Dependabot raises
  alerts only for what a manifest names, so an advisory against any of them
  would never have appeared. They are pinned in `backend/requirements.txt`
  now, the inventory is brought to what ships, and the licence check fails
  the build when the package would carry a wheel that is not pinned or that
  the inventory does not list at that version. (#114)

## [2.12.1] - 2026-10-24

### Changed

- **The backend libraries move to their current releases.** FastAPI
  0.115 → 0.156 (on Starlette 1.9), uvicorn 0.34 → 0.54, websockets
  14 → 17, pydantic 2.10 → 2.14, SQLAlchemy 2.0.36 → 2.1.5, aiosqlite,
  greenlet, mutagen 1.48.1, tenacity, PyJWT 2.15.1, cryptography 50.0.2,
  APScheduler 3.11.3, python-multipart 0.0.32, rapidfuzz 3.14.6; pytest
  9.1.1 and ruff 0.17.1 for the suite. Dependabot's grouped pull request
  proposed them and could not merge, like every bot pull request; the set
  passes the whole suite, including the end-to-end API tests, with Pillow
  kept at 13.0.0. The licence inventory follows the pins, with two new
  transitive rows (annotated-doc, typing-inspection). (#103)

## [2.12.0] - 2026-10-24

### Security

- **Pillow 13.0.0, cryptography 50.0.0, h11 0.16.0, python-multipart 0.0.31.**
  The Security tab listed 180 open alerts — 14 critical — nearly all of
  them these four packages in the two requirements files. Pillow decodes
  artwork fetched from the providers and artwork embedded in files that came
  from anywhere, and 38 of its advisories, among them a heap overflow in the
  JPEG decoder, are fixed only in 13. Pillow 13 publishes `manylinux_2_28`
  wheels only, which is what had held it back; the package already refuses
  to install below DSM 7.2, whose glibc (2.36) is newer than the 2.28 those
  wheels need, so the package build and the licence check now download
  `manylinux_2_28` wheels first and `manylinux_2_17` where that is all a
  project publishes. The start script checks that the libraries load before
  launching and, when they do not, writes the glibc it found and the version
  needed to the package log. (#100)

### Changed

- `httpcore` is pinned (1.0.9) because h11 0.16 needs it; pytest 9.0.3 and
  pytest-asyncio 1.4.0 for the test suite; the GitHub Actions in CI move to
  their current majors.
- README says DSM 7.2 or newer, as the package and the install guide already
  did. Dependabot no longer proposes a major of the frontend toolchain on
  its own; the Pillow exception is gone.

## [2.11.5] - 2026-10-24

### Changed

- **Dependencies.** PyJWT 2.10.1 → 2.15.0, Pillow 11.1.0 → 12.1.1, Vite
  6.0.5 → 6.4.5, react-router-dom 6.28 → 7.18.4, source-map-js 1.2.1 → 1.2.2.
  Dependabot's five pull requests could not merge: the bot cannot bump
  `VERSION`, so the package job refused each of them, and Pillow 13 — which
  it proposed — publishes `manylinux_2_28` wheels only, where the package is
  built for `manylinux_2_17`. Updates now arrive grouped, one pull request
  per ecosystem a month, Pillow 13 and later are ignored until the wheel
  platform is raised deliberately, and the contributing guide says how an
  update ships. (#95)

## [2.11.4] - 2026-09-15

### Fixed

- **Quarantining duplicates ends on the number it moved.** A job that
  quarantined all 838 members of the flagged groups, freed 9.7 GB and failed
  on none showed as `done 820/838`: progress was written every twenty files
  and never for the last ones. The loop now reports the final count — and a
  stopped run its actual one — the way analysis ends on 100/100 and
  conversion now reports each file. (#84)

## [2.11.3] - 2026-09-15

### Fixed

- **Conversion reports each file as it finishes, can be stopped, and shows
  its result.** A conversion of 1,610 FLAC files ran four hours and read
  `0/1610` on the Jobs page from the first minute to the last and after,
  the Stop button could not stop it, and the Convert page never mentioned
  the job again — it was taken, twice, for a run that had done nothing,
  while every file had been written. The transcoder now reports per file
  and stops between files; a stopped run says how many files it did not
  attempt, apart from failures; the result carries what was written and
  whether the originals were kept; and the Convert page follows the job it
  queued and reports it — "N files added beside the originals, X GB" when
  kept, "X GB freed, N originals moved to quarantine" when replaced — with
  the rescan a media server needs. (#81)
- **Organizing recovers the numbers an earlier run replaced with `00`.** The
  organize run made with 2.11.0 renamed 591 files to `00 - Title` where the
  track-number tag was missing, and the number their old names carried went
  with the old names. Each move wrote an audit row with its source, so the
  organizer now consults the audit log for a track whose tags and current
  filename carry no number: `00 - Can’t C Me.flac` plans as
  `15 - Can’t C Me.flac` again, and a name the library never had a number
  for stays `Title`. (#82)

## [2.11.2] - 2026-09-15

### Fixed

- **Organizing no longer writes a placeholder where a tag is missing.** The
  first organize preview on a real library planned `15 - Can’t C Me.flac` as
  `00 - Can’t C Me.flac` — the number was in the filename and not in the
  tags, and `{track:02d}` rendered its default — and every year-less album as
  a `0000 - Album` folder. A placeholder the track has no value for now leaves
  the name together with the separator beside it (`Title`, `Album`,
  `Album` for `{album} ({year})`), and a missing track-number tag is read from
  the start of the current filename, so `15 - …` keeps its 15 and `1-05 …`
  its 05; a four-digit number is a year and is not taken. (#79)

## [2.11.1] - 2026-09-14

### Fixed

- **A lookup no longer drops the provider that lost a race for the session.**
  Every lookup fans out to the six providers at once, and each read and wrote
  its cache rows through the caller's session — one session, used from six
  coroutines. SQLAlchemy refuses that, and the log carried "This session is
  provisioning a new connection; concurrent operations are not permitted" on
  almost every track (298 times in one preview run): the provider that lost
  the race was dropped from that track's result with a warning. The cache now
  reads and writes through short sessions of its own.
- **Enrichment no longer holds the database's write lock across its network
  calls.** A cache write through the caller's session opened the job's write
  transaction at the first miss of a track and kept it open until the track
  was committed — every network call in between. The progress row and any
  write from the interface waited out `busy_timeout` and failed with
  "database is locked". A cache row is now committed in milliseconds, and the
  job's transaction stays closed until it has tags to record.

## [2.11.0] - 2026-09-14

### Added

- **An Organize page.** Renaming files and arranging them into the template
  folders was a job with no page: reachable only through the API, with its
  templates editable in Settings for a feature nobody could run. The page
  shows the three templates, takes an optional folder scope, previews the
  plan — from → to, what could not be planned and why, what is already in
  place — and organizes after a confirmation that names the number of moves.
  It says that a media server reading the same share shows the new layout
  after a rescan. (#74)
- **Enrichment can be applied to the library, not only previewed.** The
  Library page's one button queued a preview and nothing else, so every
  enrichment ever run on a real library was a dry run: after eight releases
  the library still had 1,066 tracks with incomplete tags and 322 without
  artwork, and nothing had changed on disk. The page now carries an
  enrichment panel — incomplete-only scope with its count, limit, overwrite,
  artwork, lyrics, minimum confidence — with Preview and Enrich, the latter
  confirming the number of files first. (#74)

### Changed

- **Convert opens on something it can convert.** On a library with no legacy
  formats the default selection was empty, so the start button sat disabled
  with no explanation and the page read as "conversion does not work". It now
  opens on the engine's suggested conversions when the legacy set is empty,
  an empty selection reads as such, both buttons are off until something is
  selected, and a line says to pick a format or the suggestions. (#75)
- The dashboard's preview button says that a preview writes nothing and links
  to the pages that apply.
- README (en/ar) and the operations guide describe preview → apply, what each
  real run writes, and the rescan a media server needs afterwards.

## [2.10.11] - 2026-09-14

### Fixed

- **A rerun can no longer publish a release with a stale source archive.**
  Release 2.10.8 went out with the `.spk` and the ffmpeg source and no
  chromaprint source: the package job had failed once on a `504` from GitHub
  after uploading a partial `third-party-source` artifact, the rerun added
  a second, complete artifact of the same name, and the release job
  downloaded the first. The artifacts are now uploaded with `overwrite`, the
  source artifact is uploaded only when the build succeeded, and the release
  job checks that both the ffmpeg and the chromaprint archive are present
  before it publishes, and fails otherwise. No corresponding source, no
  release — the rule the package build already applied to the binaries.

## [2.10.10] - 2026-09-14

### Fixed

- **Enrichment no longer calls a track it could not identify a failure.** The
  first run to complete on a real library reported `applied 66 · failed 234`,
  and every one of the 234 was "confidence too low; nothing was changed" —
  no provider had a confident match, which is an outcome, not an error. The
  result now counts `applied`, `unmatched`, `skipped` and `failed`
  separately, `failed` is reserved for something that actually went wrong,
  each unmatched item carries its reason, and when most tracks went
  unmatched with no AcoustID key configured the result says that a free
  AcoustID key identifies a recording from its audio.
- **Settings shows Apple Music as on when its catalogue answers.** The
  providers list tested only for a MusicKit key, so it showed Apple as off
  while the key-free catalogue introduced in 2.10.8 was matching the library.

## [2.10.9] - 2026-09-14

### Changed

- **The package build rides out a short outage at GitHub.** Twice in one day
  a `504` from GitHub itself — once on the ffmpeg archive, once on the
  chromaprint source that ships for the LGPL — failed the build, and the
  second one blocked a release until someone pressed rerun. The download
  retried three times two seconds apart, six seconds in all. It now lets
  curl's own backoff run for up to three minutes on the errors curl already
  treats as transient, and still fails at once on a real `404`, which is how
  the build says BtbN rotated the ffmpeg branch.

## [2.10.8] - 2026-09-14

### Added

- **Apple's catalogue without a MusicKit key.** A MusicKit key needs an Apple
  Developer Program membership, and without one the whole Apple integration
  said "not configured". Only your own library needs the key. The catalogue
  — matching, artwork at full size, track and disc numbers, release dates,
  genres and the "open in Apple Music" link — is answered by Apple's key-free
  search with the same catalogue ids, at about twenty lookups a minute, which
  the provider's limiter respects. It is on by default on a fresh install and
  can be switched off in Settings → Apple Music; with a key configured
  nothing changes. What the key-free catalogue cannot give is the ISRC and
  your playlists, and the Apple Music page now says exactly that instead of
  calling everything incomplete: the catalogue card shows which catalogue
  answers, the account card says the Developer Program is needed for linking
  and links to it, and "Match library" works either way.

## [2.10.7] - 2026-09-14

### Fixed

- **Enrichment runs past the fifth track.** It could not before, on any real
  install: the providers cache every response through the job's own session,
  so from the first lookup that session held SQLite's only write lock — for
  the whole run, across every rate-limited network call — and the first
  progress report, written through a second session after five tracks,
  waited out the 30-second `busy_timeout`, raised `database is locked`, and
  took the job with it. Seen on the DS1821+ at 47 seconds in, and the same
  four failures on 2026-07-28 were almost certainly this. The job now commits
  after every track, which releases the lock between tracks and also means a
  track's writes survive even if the run is stopped or fails later.
- **A progress report can no longer kill a job.** The write that says how far
  a job has got is bookkeeping; if it cannot get the lock it is logged and
  dropped, the live feed still gets the event, and the job goes on. The other
  long handlers were checked: conversion and fingerprinting already keep their
  sessions short, and duplicate application reports outside its per-group
  session.

## [2.10.6] - 2026-09-13

### Added

- **Every integration explains itself where it is set up.** The Apple Music
  card in Settings says what MusicKit needs and why — a Developer Program
  membership, the Team ID from the membership page, a Key ID and `.p8` file
  from a MusicKit key you create under Keys — and links to each page. The
  three provider keys say what each source contributes and link to where the
  key is issued. This is the "integration setup guidance" the roadmap had
  planned.
- **Linking Apple Music is explained before the button is pressed.** The
  window that opens is Apple's own: Cadenza never sees the Apple ID password,
  two-factor is handled by Apple, and what comes back is a token for the
  library that can be revoked from the Apple account at any time. An
  email-and-password form is not something Apple allows a third-party
  application to offer, and the page says so instead of leaving the user to
  wonder why there is none.

### Fixed

- **Linking says which step failed.** A rejected developer token, a sign-in
  window closed without a token, a pop-up blocked by the browser and a token
  the server would not store each have their own message. Before, a
  cancelled sign-in produced an empty banner. When the page is served over
  plain HTTP — which on the NAS it usually is — a failure at Apple's window
  also says that HTTPS through DSM's reverse proxy is the thing to try, and
  the install guide has the steps.
- The "not configured" notice on the Apple Music page no longer tells you to
  copy the `.p8` file into a folder on the NAS by hand; the key has been
  uploaded from Settings since 2.4.0.

## [2.10.5] - 2026-09-13

### Fixed

- **Duplicate analysis ends with the progress it finished at.** A run on a
  real library finished `done` with the Jobs page showing `20000/4`, and kept
  showing it. The engine reported on two scales — stage numbers out of four,
  then acoustic block counts out of twenty thousand — and the handler
  scheduled each report as its own coroutine from the worker thread and
  awaited none of them. Two were in flight at once; each had loaded the row,
  each changed the attribute it cared about, and SQLAlchemy wrote only what
  changed: one landed `processed`, the other `total`, and nothing wrote the
  pair again.

  Three changes. Progress is written as a pair in one statement, so no two
  reports can each land half of it. Reports made from the engine's thread go
  through one queue drained in order on the loop — a report that arrives
  while an earlier one is being written replaces the ones waiting behind it,
  so the hot loop never queues hundreds of stale updates — and the handler
  writes `100/100 done` after the last of them. And the engine reports on one
  scale, out of 100, with the stage and the block count in the message where
  a number needs no unit guessed.

## [2.10.4] - 2026-09-13

### Fixed

- **A library the service account cannot read no longer kills the package.**
  On the Synology package the quarantine lives inside the library, and the
  quarantine folder was created at import time — so when the `cadenza`
  account had not yet been given access to the music share, `mkdir` raised,
  the process died three seconds after DSM started it, Package Center showed
  `start_failed` with no reason, and the one-line explanation the start script
  had already written sat in a log nobody opens. That is exactly what kept a
  DVA3221 from ever starting: 47 days of `start_failed` for one missing
  permission, on a machine the package was built for.

  Three changes. The quarantine folder is created by the first move into it,
  where a failure belongs to that job and is reported there. Nothing creates
  directories at import any more — the last import-time side effect, after
  the job queue and the engine's loop binding were moved out for the same
  reason — so a permission problem is a state, not a crash. And that state is
  shown where the user looks: the dashboard says which folder cannot be read
  and lists the Control Panel steps, `/settings/health` reports `readable`
  for the library (a share the account may not enter still "existed", because
  it still answered `stat`), and the application log carries the same line.

  Found on the DVA3221 and fixed there first by granting the permission;
  with it granted, 2.10.3 scanned its 3,801-file library at about ten files
  a second on the Atom C3538, with the same fourteen unreadable files the
  DS1821+ reports.

## [2.10.3] - 2026-09-13

The last seven from the feature audit. Four are places where the interface
showed something other than what the application knew; three are things it
never showed at all.

### Fixed

- **A scan with an unusable `ffprobe` fails, and says which binary and why.**
  A missing or non-executable `ffprobe` was answered per file with a result
  whose `corrupt` flag was False, and the scanner reads that flag alone — so
  every file was indexed as healthy with no codec, no duration and no
  bitrate, the scan reported success, and the only trace of the real problem
  was a string on a dataclass that nothing displayed. A NAS whose bundled
  `ffprobe` had gone — a package upgrade that failed halfway, a wrong
  `CADENZA_FFPROBE_BIN` — got a library that looked fine and held none of
  what a scan exists to find out. `ffprobe -version` is now run once before
  the walk; if it cannot be, the job fails with the configured path and the
  reason. If the binary disappears mid-scan, everything indexed so far is
  kept and the job fails rather than finishing over files it could not look
  at.
- **The duplicates header adds up the same set it counts.** It showed the
  server-wide number of groups next to a saving the browser had summed over
  the hundred groups on the page, so "340 groups · 2.1 GB" was the count of
  all of them beside the saving of the first hundred. The endpoint now
  returns the reclaimable total over every group the filter matches, and the
  page shows that.
- **"Started" on the Jobs page is when the job started.** It showed when the
  job was queued. Behind a long scan a job can wait an hour, and the column
  then said it had been running the whole time. The queue time is still
  there, on hover.
- **Schedule actions say so when they fail.** Enable, disable, run now and
  delete called the API and reloaded, with no catch: a failure changed
  nothing on screen and said nothing, so the natural response was to press
  the button again. Each now reports its error, "Run now" reports the job it
  queued, and a task whose kind no longer exists answers 400 with the reason
  instead of a 500. The page's own loading errors are shown too, rather than
  swallowed into two empty tables.
- **"Matched tracks" refreshes after a match run.** The figure comes from
  `/apple/status` and was not re-read afterwards, so the card kept the count
  from page load while the table beneath it listed the matches that had just
  been written.
- **Linking an Apple Music account waits for MusicKit to be ready.** After
  appending the MusicKit JS script the page waited a fixed 400 ms and then
  called it. On a slow link the guess lost, `window.MusicKit` was undefined,
  and linking failed with a message that did not mention the cause. It now
  waits for MusicKit's own `musickitloaded` event, gives up after twenty
  seconds with a message that says what did not happen, and does not append
  the script twice if the button is pressed while the first load is in
  flight.

### Added

- **Imported playlists are readable.** "Import and match" wrote its result to
  the database — which local tracks matched, and which entries of the
  playlist the library does not have, each with its Apple Music link — and
  nothing read it back; a one-line count was all that reached the user. The
  Apple Music page now lists every imported playlist with both figures, and
  opens the entries it could not find so they can be played or added on Apple
  Music. The import also records the playlist's real name rather than its
  identifier.

### Changed

- **The package ships FFmpeg 9.0.** The build downloads BtbN's `latest`
  release, which carries only the release branches upstream still maintains
  and drops the rest without notice. The 7.1 build the script pinned vanished
  between July and September, and every package build since failed at the
  download with a 404 — on `main` as much as anywhere. The pin now names the
  9.0 branch, the version the test suite was run against on the development
  machine through all twelve presets, and when the download fails the build
  lists what BtbN offers that day, so the next rotation is a one-line change
  rather than a 404 to decode. Verified by CI's build and boot check, and on
  a DS1821+ running DSM 7.2: the package upgraded in place and a scan passed
  the `ffprobe` preflight, so the 9.0 build's shared libraries load there.

## [2.10.2] - 2026-07-28

### Fixed

- **A scan can no longer index your quarantine as library.** On the Synology
  package the quarantine lives *inside* the library — `start-stop-status` sets
  `CADENZA_QUARANTINE_ROOT="${CADENZA_MUSIC_ROOT}/.cadenza-quarantine"` — and
  the only thing keeping it out of a scan was the leading dot plus
  `skip_hidden`, which is a checkbox on the Settings page.

  Turning that off is a reasonable thing to do, and it started this by itself,
  with no attacker and no mistake beyond ticking a box:

  1. the scan indexes every quarantined file as an active track
  2. exact-file matching groups them with their originals by SHA-256, at
     confidence 1.0
  3. applying that plan quarantines the "loser" — possibly the copy that is
     already in quarantine — to a **new** stamped destination
  4. the original quarantine record now points at nothing
  5. the tidy-up pass reports it as a stale record and deletes the row, which
     was the only thing remembering where the file came from

  The file survives and nothing can say where it belongs. The exclusion is now
  in the walk itself, follows the setting rather than a folder name, and does
  not depend on the folder being hidden — so a quarantine at
  `<library>/_removed` is just as safe.

- **Tidying up no longer walks into the quarantine or the data folder.** Both
  can sit inside the library — the install wizard accepts any path for the data
  folder — and both are full of exactly the shapes it looks for. It would have
  quarantined Cadenza's own logs (`.log` counts as a sidecar, and that folder
  holds no audio) and the artwork cache's `cover.jpg`, and offered to remove the
  records of files you had already quarantined.

## [2.10.1] - 2026-07-28

### Fixed

- **Discogs can reject a release again.** The relevance penalty compared the
  searched title against `md.title` — which falls back to the searched title
  when no tracklist entry matched. It compared the input with itself, scored
  1.0, and could never reject anything, so a release that published its
  tracklist and did not contain your track scored exactly as well as one that
  did. A release whose tracklist demonstrably lacks the track is now penalised
  as the evidence it is.
- **A failed request no longer replaces the dashboard permanently.** One
  dropped poll — a restart, a lost packet — turned the page into a red banner
  until the browser was reloaded, even though the next poll twenty seconds
  later succeeded. The error is a banner above the page now, the page keeps
  rendering what it last had, and a successful poll clears it.
- **The Activity log says when it could not load.** `.catch(() => {})` left an
  empty table that was indistinguishable from a library with no activity in it,
  so a failing request looked like a working page with nothing to show.

## [2.10.0] - 2026-07-28

### Added

- **A Tidy up page**, for what a long-lived library leaves behind: empty
  folders where an album used to be, a `.lrc` whose audio was deleted,
  Synology's `@eaDir` caches, half-written files from an interrupted
  conversion, index entries for files that are gone, and quarantine records
  whose file has vanished.

  Six categories, each opt-in and each explained in place. Nothing is ticked
  when the page opens and the run button stays disabled until you have looked
  at the list — the categories do very different things, and "select all and
  go" is not offered as the easy path.

  **It never touches an audio file.** The check runs when the list is drawn up
  *and* again at the moment of the change, because those are separate requests
  and a file can appear between them — a conversion finishing, a copy landing
  over SMB. A `.flac` carrying a `.part-` marker in its name is still refused:
  the marker is a heuristic, the extension is not.

  Anything that is not obviously worthless goes to **quarantine**, not to
  `/dev/null` — a stray `.lrc` may be lyrics you wrote yourself. Empty folders
  are removed outright, with `rmdir` rather than `rmtree`, so if anything has
  appeared since the scan the removal fails and leaves it alone. A `@eaDir`
  that somehow contains audio is left alone entirely; that is a surprise worth
  stopping for rather than resolving in favour of tidiness.

## [2.9.0] - 2026-07-28

### Added

- **A Statistics page.** The dashboard answers "what does my library look like
  right now"; nothing answered "what has Cadenza actually been doing". All of
  it was already in the database and nothing read it. Over a window you choose
  — 7, 30, 90 or 365 days — it shows the library totals, activity per day with
  quiet days filled in rather than compressed away, coverage bars for lossless,
  artwork and lyrics, jobs broken down by kind and state, and how much space is
  in quarantine or reclaimable.

  The chart is drawn by hand. The frontend has three dependencies and none of
  them is a charting library, and pulling one in to draw thirty bars would be
  larger than the rest of the bundle.

- **The application log, readable from the interface.** `cadenza.log` is
  written to the data folder and there was no way to see it without SSH or File
  Station and a text editor — so in practice nobody looked, and the one place
  the application explains itself went unread. It is now on the Statistics
  page, filterable by level and by substring.

  The endpoint takes **no path parameter**, deliberately: a log viewer that
  accepts a filename is an arbitrary file read wearing a hat, and this one
  would be an attractive target because the log is expected to contain paths.
  The only file it can ever open is the one the application is writing,
  resolved from settings. Provider API keys are already removed before a line
  is written — which matters, because two of those APIs require the key in the
  query string and any HTTP error quotes the full URL.

  It reads the tail rather than the file: the log rotates at 8 MB with five
  rotations behind it, and loading all of that to show the last screenful would
  be pointless on a NAS whose memory is shared with everything else on it.

## [2.8.0] - 2026-07-28

Values derived from other values, where the other value changed and the derived
one did not.

### Fixed

- **The year written to your files matches the year Cadenza shows.** `year` and
  `date` are voted independently, with different trust maps — Discogs is
  trusted most for the pressing year and less for the full date, deliberately —
  so they can be decided from different sources. Both are then written to the
  same ID3 frame, `date or year`, so the file got one and the database and the
  report showed the other: 1973 in Cadenza, 1972 in every player. A date that
  disagrees with the voted year is dropped, and the conflict is recorded.
- **Quality scores update when the tags do.** The score is 20% tag
  completeness, and enrichment updated the completeness without recomputing the
  score — so the dashboard's quality figure and every quality-sorted view kept
  showing the library as it was before enrichment ran, until a full rescan.
  There is now one definition of the formula rather than a copy on the scanner
  that enrichment could not reach.
- **Tracks are only marked as having artwork when artwork was written.** The
  cover is fetched whenever a provider has one, but stored only if
  `embed_artwork` or `write_cover_file` is on. The row was marked on the fetch,
  so with both settings off every enriched track claimed a cover it did not
  have and the "missing artwork" count fell to zero while nothing changed on
  disk.
- **`succeeded` and `failed` on a job are real numbers.** Both columns were
  returned by the API and rendered in the result panel, and nothing ever wrote
  them — so every job that had ever run reported 0 and 0 however much it had
  done.
- **Organise reports progress and can be stopped.** The only progress call was
  before the loop started, so the Jobs page showed 0/N for the whole run and
  kept showing it afterwards — indistinguishable from a job that has hung on a
  library where the run takes a quarter of an hour. Stopping it now stops it,
  rather than reporting the job cancelled while it carried on.
- **Organise reports what it could not do.** The result filtered on
  `if p.changed`, which excludes exactly the rows that carry a reason — every
  template error and every "no free target name" was dropped from the summary
  the user reads, so the run looked like it had simply skipped them.
- **The quarantine page can reach past the two-hundredth file.** It asked for
  200 items, discarded the total the endpoint returns, and never sent an
  offset — so anything beyond that could not be seen, and therefore could not
  be restored, from the interface at all.

## [2.7.0] - 2026-07-28

Numbers the application showed that were not true. None of these failed —
they reported a figure, and the figure was wrong, which is worse because there
is nothing to notice.

### Fixed

- **Duplicate detection was throwing away most of the matches it looked for.**
  The metadata layer blocked on a fixed five-second bucket and then compared
  with a seven-second tolerance, so a pair that fell either side of a boundary
  was never looked at. Measured over 10,000 random track lengths:

  | difference between two copies | found before | found now |
  |---|---|---|
  | 0.5 s | 90.5% | 100% |
  | 1 s | 79.6% | 100% |
  | 2 s | 58.7% | 100% |
  | 3 s | 40.4% | 100% |
  | 5 s | 0% | 100% |

  Every one of those is inside the tolerance the engine then applies. Most real
  duplicates differ by a second or two of encoder padding. The bucket is now
  the tolerance itself and each track is indexed in the adjacent slot too —
  which is what the acoustic layer already did.
- **An ignored duplicate group stays ignored.** Ignoring one only set
  `resolved` on the group, and re-analysis deletes the unresolved groups and
  rebuilds every cluster from every active track — so the group came straight
  back, every time, with no way to make it stop. Ignored groups are now
  recognised by their membership, because a metadata cluster's signature embeds
  a blocking key and a union-find root and changes between runs.
- **The library list shows your library.** It included quarantined, missing and
  corrupt rows in both the list and the count, so the dashboard and the library
  page disagreed and a file you had already quarantined kept appearing among
  your music. Asking for a status explicitly still returns it.
- **Search no longer stops at 5000.** It fetched up to 5000 matching row ids
  and passed them to `IN (...)`, so a search matching more than that silently
  lost the rest — and reported the capped number as the total, with no
  indication anything had been dropped.
- **"Incomplete albums" counts the tracks you have.** The same condition that
  supplied the expected total also restricted what was counted as present, so
  an album where eight of twelve files carried a track-total tag was reported
  as missing four tracks when all twelve were there. Ripping software routinely
  tags only some tracks, so this misreported complete albums across a large
  part of a typical library.
- **"(manually overridden)" is added when you actually override something.**
  The page sends the whole group on every edit, and the note was appended
  unconditionally — so one dropdown change stamped every member, and each
  further edit stamped them again, burying the engine's own explanation of why
  it chose that copy under repetitions of a note that was not true of most of
  them.
- **Skipped duplicate blocks are reported.** A block too large to compare
  pairwise is still skipped, but it now says so in the log instead of the count
  quietly going missing.

## [2.6.0] - 2026-07-28

The next batch from the feature audit — the ones where the interface and the
application disagreed about what had happened.

### Fixed

- **The Library page reloads when the scan it started finishes.** It owns the
  Scan button and was the one page not listening for `cadenza:job-finished`, so
  on a fresh install you watched the job run to completion and the table stayed
  empty and the header stayed at "0 tracks". Nothing reloaded until you pressed
  Search or navigated away and back, which made a successful scan look like it
  had done nothing.
- **Every timestamp is now in your timezone.** Cadenza serialises UTC without
  an offset, and ECMA-262 says a date-time string with no offset is *local*
  time — so every "Started", "Moved at", "Purge after" and audit entry was read
  as if the NAS clock were the browser's and then displayed as local, shifting
  it by your UTC offset. On a UTC+4 machine everything read four hours late,
  which is plausible enough that nobody caught it.
- **A settings change reaches the job runner without a restart.** The runner
  captured the settings object once, at import, and `save_settings` replaces it
  — so the runner kept the values the process booted with. The visible half was
  a scheduled purge staying in preview mode after preview was turned off; the
  dangerous half is the other direction, where turning preview back **on** left
  scheduled enrich, organize and convert jobs executing for real.
- **Jobs left "running" by a restart are closed out.** The queue is rebuilt
  empty on every start and nothing looked at what was already in the database,
  so a job interrupted by an update or a reboot stayed "running" for ever. The
  Stop button could not clear it either: `cancel` only rewrites a pending row.
- **You can change your password.** The form, its endpoint and its whole
  translation block have existed since the first release, and nothing ever
  rendered it — a repo-wide search for the component found exactly one hit, its
  own definition. It is in Settings now.
- **The sign-in screen stopped pointing at a file that does not exist.** It
  told every user to find a generated password in `initial-password.txt`.
  Cadenza has not generated a password since 2.1.0 and never writes that file.
- **Clearing a provider API key clears it.** The change handler skipped the
  update when the box became empty, so Save wrote back whatever was last in it
  — the whole key if it was cleared in one go, a one-character prefix if it was
  backspaced.
- **Settings number fields offer the ranges the API accepts.** The text
  similarity field said 0–100 with no limits while the API accepts 50–100, and
  one out-of-range value fails the whole save, losing every other edit.

### Documentation

- **`docs/ROADMAP.md`** — what is done, what is in progress with the audit
  findings listed by area, what is planned, and what is deliberately not.
- The architecture document described a Docker-wrapped package that was
  replaced in 2.1.x. It now describes what actually ships, including why root
  is not an option, where the data lives and why that is recorded rather than
  re-derived, and the measured scan profile.
- The install guide claimed Package Center still requires Container Manager for
  the native package. `install_dep_packages` has been empty since 2.1.0.
- Both READMEs and the operations guide described a generated first-run
  password. That model was removed in 2.1.0; every reference now describes
  choosing your own credentials, and the password-recovery path is documented.
- `CONTRIBUTING.md` states the branch rule, the version-bump rule, and what to
  do when you change a database model.

## [2.5.0] - 2026-07-28

Five defects found by an audit of every feature area, each one confirmed by an
independent pass before it was touched. All five damaged something the user had
already done, and all five reported success while doing it.

### Fixed

- **Organising a tidy library no longer churns it.** A file already sitting at
  its rendered target counted as an occupant of its own target, so every
  correctly-placed track was renamed to `… (2)`; a third run renamed them back.
  `skipped` reported zero, every rename wrote an audit row, and every external
  playlist, Plex reference and SMB shortcut pointing at the old name broke.
- **A title containing a full stop keeps it.** `Path.with_suffix` replaces
  everything from the last dot, so `02 - Mr. Brightside.flac` was written as
  `02 - Mr.flac`, `05 - P.Y.T. (Pretty Young Thing)` as `05 - P.Y.T.flac`, and
  `03 - Vol. 2 Intro` as `03 - Vol.flac`. The tags were intact; the filename
  was destroyed, and two such titles in one album then collided.
- **A partial group restore no longer strands files.** `restore_group` ran
  inside the caller's single transaction, so the first failure answered 400 and
  the commit never happened — but `restore` moves the file before it touches
  the database. The earlier files were back in the library with rows still
  saying `restored = false`, still counting toward the dashboard totals, and
  pressing Restore again answered "quarantined file is missing" for ever,
  because the file it was looking for had already been moved. Each item now
  commits as it succeeds and the failures are returned rather than raised: a
  partial restore is a real outcome and the user needs to see which ones.
- **A rescan no longer erases your Apple matches.** `row.apple_id =
  tags.apple_id` was an unconditional overwrite, and `tags.apple_id` is read
  from the MP4-only `cnID` atom that nothing ever writes back — so the value
  Cadenza had just paid an API call to find was never in the file to be read
  again. Enrichment rewrites tags, which changes mtime, which is exactly what
  makes the scanner re-process a file. The MusicBrainz ids were losing the same
  way.
- **Scoping an organize run to one folder stays in that folder.** The prefix
  carried no separator, so `path: "/music/Rock"` also reorganised
  `/music/Rockabilly` and `/music/Rocksteady`, moving files outside the folder
  the user chose and pruning their directories.

## [2.4.1] - 2026-07-28

### Added

- **An end-to-end walk of the whole application**, run against a database that
  has been used rather than an empty one. The unit tests cover engines in
  isolation and the smoke test checks a handful of routes; neither would notice
  a page reading a field the API stopped returning, a filter that is accepted
  and ignored, or a feature that only fails once there is data — which is the
  state every real user is in. It seeds a small library and then lists, filters,
  drills in, submits and cancels a job, saves settings, quarantines, restores
  and signs out. Twenty-two read endpoints must answer 200.

### Fixed

- **Asking to purge with permanent deletion off now says so.** The refusal was
  real but it happened inside the job: the endpoint returned a job id and a
  200, so the interface said the purge had started and then nothing happened.
  It is answered at the endpoint now, with the setting to change, while the
  block inside `QuarantineManager.purge` stays exactly where it was. A dry run
  is still always accepted — it writes nothing and is how you preview what
  would go.

## [2.4.0] - 2026-07-28

### Fixed

- **Converting no longer throws your metadata away.** Measured on a DS1821+
  across all twelve presets, before and after:

  | preset | cover before | cover after |
  |---|---|---|
  | `opus_160`, `opus_96` | lost | kept |
  | `ogg_q6` | lost | kept |
  | `wav` | title, artist, album and cover all lost | all kept |

  Three separate causes. `write_tags` did not know what an Opus file is, so
  converting to the preset Cadenza itself recommends as the most efficient
  raised `writing tags is not supported for .opus` — logged once, and the
  conversion still reported success. The cover was embedded only for FLAC, so
  Ogg Vorbis lost it too, silently, because the tags themselves were written.
  And the reader dispatched on the tag class's *name*: WAV and AIFF keep ID3 in
  a container chunk, which mutagen represents as `_WaveID3`, so a correctly
  tagged WAV read back empty.

  Everything in an Ogg container carries Vorbis comments, Opus included; covers
  now go in the `metadata_block_picture` comment that Ogg players expect; and
  the reader dispatches with `isinstance`.

### Added

- **Upload a credential file from Settings, or browse to one already on the
  NAS.** The Apple Music signing key had to be copied onto the NAS by hand into
  a folder the user had to find for themselves. Cadenza now takes the file
  directly, stores it in its own data folder at `0600` through the same writer
  as every other secret, and never reads it back out. Files picked on the NAS
  are copied rather than referenced, so nothing breaks later when the original
  is moved.
- **A folder browser**, deliberately narrow: directories only, rooted in the
  library, the data folder and the DSM volumes, with system paths denied
  outright. File names appear only when the caller names a known credential,
  and then only that credential's extensions — "the `.p8` files in this folder"
  is what the user is already looking for; "everything in this folder" is their
  documents. Folders the service account cannot enter are shown disabled rather
  than hidden, because that is the one thing the user has to go and fix.

## [2.3.1] - 2026-07-28

### Fixed

- **An unreadable `etc/cadenza.env` no longer makes the package unmanageable.**
  `.` is a POSIX special built-in: when it fails, the shell exits immediately
  with a non-zero status, and there is no `|| true` to hang that failure on. So
  one of these files ending up owned by `root` — which is what happens the
  moment anyone edits it over SSH with `sudo` — made `start-stop-status` exit 1
  on *every* invocation. DSM calls `prestop` before an upgrade, got 1, and
  abandoned the upgrade. Observed on a DS1821+; the reason appeared only in
  `/var/log/packages/Cadenza.log`:

  ```
  Begin start-stop-status prestop
  .../etc/cadenza.env: Permission denied
  End start-stop-status prestop ret=[1]
  ```

  Readability is now tested before the built-in is reached, so the package
  starts on its defaults and writes the problem — and the exact `chown` that
  fixes it — to the service log.
- **The Apple Music signing key can be found on the Synology package.**
  `apple_private_key_path` defaulted to the literal `/config/AuthKey.p8`, which
  is the container's layout. On the package the data folder is somewhere else
  entirely, so the key was never found and Apple Music could not be configured
  at all. It now resolves to this install's own data folder unless a deployment
  pins a path explicitly.

## [2.3.0] - 2026-07-28

### Changed

- **A library is browsable in about two minutes instead of forty.** Measured on
  a DS1821+ over 3801 real files, a scan spent its time like this:

  | stage | per file | share |
  |---|---|---|
  | ffprobe | 64 ms | 2.5% |
  | read tags | 19 ms | 0.7% |
  | sha256 | 79 ms | 3.1% |
  | **audio_md5** | **1705 ms** | **67.0%** |
  | **fingerprint** | 678 ms | 26.6% |

  94% went on two figures that nothing needs in order to browse, search, sort by
  quality or organise: `audio_md5` decodes the whole file to PCM and the
  fingerprint decodes two minutes of it again, and both exist only so duplicate
  detection can group by them. They now run as their own job afterwards — one
  you can watch, stop, and start again to continue, because it selects the
  tracks still missing a value.

### Fixed

- **Stopping a scan now stops it.** The button, the endpoint and the cancel flag
  all existed, but `handle_scan` never looked at the flag — so the longest job
  in the application, and the one most worth stopping, ignored the request
  entirely. The scan checks between batches, which keeps everything already
  indexed and stops within seconds.
- **A stopped job is recorded as stopped**, not as `done`. It returned normally
  with partial numbers and was written down as a success, so a scan halted at
  200 of 3801 files reported those 200 as the whole library.
- **Stopping a scan does not empty your library.** A halted scan has
  legitimately not visited most of the files, and the sweep that marks unseen
  tracks `MISSING` would have marked nearly all of them — the user asks a long
  job to stop and watches the library appear to delete itself. The sweep now
  runs only after a pass that finished.
- **Queued jobs can be stopped from the interface.** The runner has always
  accepted cancelling a pending job; the button only appeared once one was
  running, so anything waiting behind a long scan could not be dropped.
- **`/volume1/music` no longer matches `/volume1/musicbox`.** Existing rows were
  selected with a bare prefix match, so scanning one folder loaded a
  similarly-named sibling's tracks and then marked every one of them `MISSING`,
  because that pass never visits them.

## [2.2.0] - 2026-07-28

### Fixed

- **Updating never starts you from scratch.** The directory holding the
  database, your account and your API keys used to be re-derived on every single
  start, from a path the install wizard recorded. That is a data-loss trap, and
  it was armed on a real DS1821+: the wizard had written
  `/volume1/docker/cadenza`, the service account could not reach it, so Cadenza
  quietly used its own folder instead and put everything there. Nothing said so.
  The moment that folder became writable — the user creates it, or ticks the
  service account on the share — the next restart would have switched to it,
  found it empty, and shown the create-your-account screen as though every scan
  and every setting had been lost. The directory is now decided once and
  remembered, in `etc/data-dir.conf` and again in `var/`, and it is read back
  before anything else. Six scenarios are exercised against DSM's own shell.
- **Cadenza refuses to start rather than pretend your data is gone.** If the
  remembered directory cannot be reached — volume not mounted, permission
  withdrawn — starting anyway would offer a fresh account over an empty database
  while the real one sat intact a directory away, and a user who accepts that
  offer starts writing into the wrong place. It now stops and says exactly what
  is unreachable and what to check.
- **A failed upgrade stage no longer loses the account.** `preupgrade` gives up
  quietly if it cannot create its staging directory and `postupgrade` only
  checks that the directory exists, not that anything landed in it. The record
  of where the data lives is therefore kept a second time under `var/`, which
  DSM preserves on its own with no staging involved.
- **The install wizard stopped misdescribing itself.** Its data-folder default
  was `/volume1/docker/cadenza`, left from when the package wrapped Docker, and
  it could not be left blank — so the zero-configuration path that `postinst`
  was written around was unreachable. It also claimed the installer would grant
  the service account access to the folder, which an unsigned DSM package cannot
  do. The default is now empty (the package's own folder, always writable,
  preserved across updates), and both permission steps are stated plainly. The
  dead `wizard_run_user` field, which nothing has read since the Docker version,
  is gone.
- **`settings.json` can no longer override locked settings.** The API refuses to
  write `config_dir`, `music_root` and the tool paths; the same file is read
  straight back into the settings object at startup, so until now a value that
  the API rejected took effect anyway if it reached the file by any other route.
  `config_dir` is the one that matters: it decides where the database lives.

### Added

- **Schema migrations.** `create_all` adds missing tables and looks at nothing
  else, so a new column on an existing model reached every fresh install and no
  database that already held a library — and CI could never see it, because CI
  always starts empty. The only person who found out was someone who already had
  data. There is now a `schema_version`, an ordered migration table, and a
  guard test that builds a database at the frozen baseline schema, migrates it,
  and requires the result to match what the models produce. Adding a column
  without a migration now fails in CI, by name.
- **A backup before every migration**, taken with `VACUUM INTO` rather than a
  file copy: the database runs in WAL mode, so copying only the `.db` would
  produce a backup missing everything committed since the last checkpoint, and
  it would look perfectly valid.

## [2.1.3] - 2026-07-28

### Fixed

- **DSM can start the package.** It could not before — not on demand, and not at
  boot. DSM 7 calls `start-stop-status prestart` before `start` and treats a
  non-zero exit as a failed precheck; the script handled six verbs and answered
  everything else from a catch-all that printed a usage line and exited 1. So
  every start attempt ended at `prestart ret=[1]`, Package Center reported
  `Failed to pass precheck`, and `start` was never reached. The package had only
  ever been started by hand over SSH, which works and leaves a healthy-looking
  service answering `/health`, so nothing exercised the path DSM actually uses.
  The lifecycle verbs are now no-ops and the catch-all exits 0: an unrecognised
  verb costs nothing if ignored, while refusing it stops the package running at
  all.

## [2.1.2] - 2026-07-28

### Fixed

- **Uninstalling now stops the service.** `preuninst` was a no-op left over from
  the Docker-era package, and its comment still claimed the package did not run
  a service — untrue from the moment Cadenza started running natively. Removing
  the package from Package Center deleted `/var/packages/Cadenza` while uvicorn
  kept running from the deleted files: still bound to the port, still answering
  `/health` with the version that had just been uninstalled, while Package
  Center reported it gone. A reinstall would then have found its own port held
  by its own predecessor and died at startup with `Address already in use`.
  Found on a DS1821+, where an uninstalled 2.0.3 was still serving requests.
- **Stopping no longer depends on the PID file alone.** That file lives on the
  volume, disappears if the data directory is cleared, and says nothing about a
  process that outlived the script which recorded it. `stop` now also finds
  anything still running out of the package's own `target/` directory — read
  from `/proc`, because DSM's `ps` and BusyBox's `ps` disagree about which flags
  print a full command line — and gives it SIGTERM before SIGKILL.

## [2.1.0] - 2026-07-28

### Changed

- **You create the account.** Cadenza no longer generates a password, writes it
  to `initial-password.txt` on the config volume, or forces a change at first
  sign-in. A fresh install has no account at all: the first person to open the
  interface chooses the username and the password. `POST /auth/setup` works
  exactly once and answers `409` afterwards, so nobody can re-claim an install,
  and it is rate limited like sign-in because it is reachable without a session
  until it is used. Sign-in takes the username too, and still hashes the
  password when the username is wrong so the timing does not reveal which was
  incorrect.

### Removed

- The forced password-change screen and its scoped session subject.
- Any credential written to disk that the user did not choose.

## [2.0.3] - 2026-07-28

### Fixed

- **The package required Docker.** `INFO` declared
  `install_dep_packages="ContainerManager>=20.10"`, left from when it wrapped
  the container, and DSM enforces that at install time — so a NAS without
  Container Manager refused to install Cadenza. The package now declares no
  dependencies at all.
- `postinst` no longer generates a `docker-compose.yml`, and the build no longer
  ships one inside the package. `docker-compose.yml` stays in the repository for
  anyone who prefers a container; that is a choice, not a dependency.
- Removed the `synoacltool` call and the root request in `conf/privilege`. DSM
  refuses an unsigned package that asks for root — measured on a DS1821+, error
  4557 at upload — so the one permission that cannot be automated is now stated
  once and points at Control Panel rather than a shell.

## [2.0.0] - 2026-07-27

### Added

- **The package runs the application.** It bundles CPython 3.12, every Python
  dependency as a wheel, and static `ffmpeg`, `ffprobe` and `fpcalc`. It needs
  no Docker, no Python from Package Center and no root, and runs as an
  unprivileged service account. DSM's own `python3` is 3.8; this codebase
  requires 3.11 or newer, which is why the interpreter travels with the package.
- The API serves the built frontend when `www_dir` is set, since the native
  package has no nginx. Unset in the container, so that path is unchanged.
- Sign-in throttling, per address and globally, and a licence check that fails
  the build when a new copyleft dependency appears.

### Fixed

- **Audio conversion had never worked.** The temporary file was named
  `track.flac.part`; no preset passes `-f`, so ffmpeg picks its muxer from the
  extension and `.part` is not one. Every conversion failed for every preset.
  Nothing caught it because the tests never invoked ffmpeg.
- **The desktop icon had never existed.** `INFO` declares `dsmuidir="ui"`, which
  DSM resolves against `target/`, but `ui/` was only copied into the outer
  archive. CI checked the outer archive and passed.
- Six paths that could delete a file with no way back, including conversion
  deleting sources outside quarantine and `POST /quarantine/purge?force=true`
  bypassing `hard_delete_allowed`.
- Path containment and a positive allowlist for settings writable over the API,
  closing a remote code execution primitive (`ffmpeg_bin` was argv[0] of every
  subprocess) and an arbitrary file read.
- Credential files are written `0600` from the moment they exist, and provider
  keys are redacted from the log.

### Removed

- `Unidecode` — GPL-2.0-or-later, a direct pin, imported nowhere, and shipped in
  both the image and the package.

## [1.0.0] - 2026-07-27

Initial release.

### Added

- **Duplicate detection** across four layers: exact file (SHA-256), exact audio
  stream (MD5 of decoded samples), acoustic fingerprint (Chromaprint/AcoustID),
  and normalised fuzzy text matching.
- **Decision engine** scoring every copy across eight weighted criteria, with a
  per-criterion breakdown surfaced in the UI and manual override support.
  Clusters whose top two scores are within 0.03 are flagged ambiguous and never
  auto-actioned.
- **Quarantine** replacing deletion entirely, mirroring the original directory
  tree, with one-click restore and a configurable retention period. Permanent
  purge is disabled by default.
- **Metadata aggregation** from MusicBrainz, AcoustID, Apple Music, Discogs,
  Last.fm and LRCLIB, merged by per-field weighted vote with conflict reporting.
- **Audio conversion** with twelve FFmpeg presets across lossless and lossy
  targets, carrying tags and cover art to the output.
- **Library organisation** with configurable path templates, safe filename
  sanitising, sidecar handling and empty-directory pruning.
- **Tag support** for ID3v1/v2, Vorbis comments, MP4/iTunes atoms and ASF/WMA,
  including embedded artwork and synced lyrics (SYLT and .lrc).
- **Web UI** in English and Arabic with full right-to-left support and a runtime
  language switch.
- **Scheduling** of background jobs via cron expressions, plus a live progress
  feed over WebSocket.
- **Audit log** recording every file mutation with source, destination and
  reversibility.
- **Synology packaging** as a Docker-wrapped `.spk` for DSM 7 on x86_64, with
  an installation wizard, upgrade state preservation, and a `cadenza` CLI.

### Notes

- Arabic text normalisation folds diacritics, tatweel, hamza forms, alef
  maqsura and ta marbuta, so spelling variants of the same title match.
- Fingerprint similarity is a Hamming bit-agreement ratio with a ~0.50 baseline
  for unrelated audio. The default threshold of 0.90 accounts for this; values
  below ~0.85 will produce false matches.
