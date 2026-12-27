import { useEffect, useState, type ReactNode } from 'react'
import { api, humanBytes } from '../api/client'
import { useI18n, type TranslationKey } from '../i18n'
import PathText from './PathText'

/** A job as `GET /jobs/{id}` returns it. A failure's reason is in `message`:
    the API has no `error` field, and the pages that read one showed the bare
    word "failed". */
export type JobDetail = {
  id: number; kind: string; state: string; dry_run: boolean
  processed: number; total: number; message: string | null
  result: Record<string, unknown> | null
}

export const isFinished = (job: JobDetail | null): boolean =>
  !!job && job.state !== 'running' && job.state !== 'pending'

/** Follows one job: fetched at once, on the finish event the app dispatches,
    and every five seconds while it runs -- so a page shows progress and then
    the result without the user leaving it. */
export function useJob(jobId: number | null): JobDetail | null {
  const [job, setJob] = useState<JobDetail | null>(null)

  useEffect(() => {
    setJob(null)
    if (jobId === null) return
    let alive = true
    let timer: ReturnType<typeof setInterval> | undefined
    const refresh = () => {
      api.get<JobDetail>(`/jobs/${jobId}`).then((j) => {
        if (!alive) return
        setJob(j)
        if (isFinished(j) && timer !== undefined) { clearInterval(timer); timer = undefined }
      }).catch(() => { /* the next tick or the finish event tries again */ })
    }
    const onDone = (e: Event) => {
      if ((e as CustomEvent<{ job_id?: number }>).detail?.job_id === jobId) refresh()
    }
    window.addEventListener('cadenza:job-finished', onDone)
    timer = setInterval(refresh, 5000)
    refresh()
    return () => {
      alive = false
      window.removeEventListener('cadenza:job-finished', onDone)
      if (timer !== undefined) clearInterval(timer)
    }
  }, [jobId])

  return job
}

const KIND_KEYS: Record<string, TranslationKey> = {
  scan: 'result.kindScan',
  fingerprint: 'result.kindFingerprint',
  dedup_analyze: 'result.kindDedupAnalyze',
  dedup_apply: 'result.kindDedupApply',
  enrich: 'result.kindEnrich',
  organize: 'result.kindOrganize',
  cleanup: 'result.kindCleanup',
  convert: 'result.kindConvert',
  quarantine_purge: 'result.kindPurge',
}

/** The translation key for a job kind, or null for one this build has no
    name for -- the caller then shows the internal name. */
export const kindKey = (kind: string): TranslationKey | null => KIND_KEYS[kind] ?? null

const SHOWN = 50

/** The kinds for which "preview" means "nothing was written". A scan, a
    fingerprint pass and an analysis write only to Cadenza's own index, and
    always do. */
const WRITES = new Set(['dedup_apply', 'enrich', 'organize', 'cleanup', 'convert',
  'quarantine_purge'])

const num = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) ? v : 0)
const text = (v: unknown): string | null => (typeof v === 'string' && v ? v : null)
const list = <T,>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : [])
const record = (v: unknown): Record<string, unknown> =>
  (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {})

type EnrichItem = {
  track_id: number; path: string; confidence: number; applied: boolean
  changed: Record<string, [unknown, unknown]> | null
  artwork: string | null; lyrics: string | null; error: string | null
  unmatched: boolean; reason: string | null; reason_code: string | null
  best_guess: Record<string, string | number> | null
}
type MoveRow = { track_id: number; from: string; to: string }
type NotPlanned = { track_id: number; path: string; reason: string | null }
type ConvertItem = { src: string; ok: boolean; error: string | null; skipped_reason: string | null }

const REASON_KEYS: Record<string, { count: TranslationKey; help: TranslationKey; tag: TranslationKey }> = {
  untagged: { count: 'result.enUntagged', help: 'result.enUntaggedHelp', tag: 'result.reasonUntagged' },
  not_found: { count: 'result.enNotFound', help: 'result.enNotFoundHelp', tag: 'result.reasonNotFound' },
  low_confidence: { count: 'result.enLowConfidence', help: 'result.enLowConfidenceHelp', tag: 'result.reasonLow' },
}

/** The folder every path in a result shares. A table of files in one library
    repeats `/volume1/music/` on every row, and at the width of a column that
    prefix is what stays visible while the file name is cut off. */
function commonFolder(paths: string[]): string {
  if (paths.length < 2) return ''
  let prefix = paths[0]
  for (const path of paths) {
    while (prefix && !path.startsWith(prefix)) prefix = prefix.slice(0, -1)
  }
  const cut = prefix.lastIndexOf('/')
  return cut > 0 ? prefix.slice(0, cut + 1) : ''
}

function Path({ value, root }: { value: string; root: string }) {
  const shown = root && value.startsWith(root) ? value.slice(root.length) : value
  return (
    <td className="mono truncate" title={value} style={{ direction: 'ltr', maxWidth: 420 }}>
      <PathText value={shown} />
    </td>
  )
}

/** One job's outcome in words and tables. Every kind the runner knows is
    rendered; the stored JSON is one click away for anything this view does
    not show, and is all there is for a kind it does not know. */
export default function JobResult({ job }: { job: JobDetail }) {
  const { t, n } = useI18n()
  const r = record(job.result)
  const root = commonFolder([
    ...list<{ path?: unknown }>(r.items).map((i) => i.path),
    ...list<{ from?: unknown; to?: unknown }>(r.preview).flatMap((m) => [m.from, m.to]),
    ...list<{ path?: unknown }>(r.not_planned).map((m) => m.path),
  ].filter((v): v is string => typeof v === 'string'))
  const dry = r.dry_run === undefined ? job.dry_run : r.dry_run === true
  const parts = (items: (string | false | null | undefined)[]): ReactNode =>
    items.filter(Boolean).map((item, i) => (
      <span key={i}>{i > 0 && ' · '}{i === 0 ? <strong>{item}</strong> : item}</span>
    ))
  const count = (key: TranslationKey, value: unknown) => t(key, { count: n(num(value)) })
  const errors = (items: string[]) => items.length > 0 && (
    <>
      <div className="group-label">{t('result.errorsTitle')}</div>
      <ul className="mono" style={{ fontSize: 12, direction: 'ltr', margin: '4px 0 0' }}>
        {items.slice(0, SHOWN).map((e, i) => <li key={i}>{e}</li>)}
      </ul>
    </>
  )
  const truncated = (total: number) => total > SHOWN && (
    <p className="muted" style={{ fontSize: 12, margin: '6px 0 0' }}>
      {t('result.first', { count: n(SHOWN) })}
    </p>
  )

  if (!isFinished(job)) {
    return (
      <p className="muted" style={{ margin: 0 }}>
        {job.state === 'pending'
          ? t('result.queued', { id: job.id })
          : job.total
            ? t('result.running', { id: job.id, done: n(job.processed), total: n(job.total) })
            : t('result.runningNoTotal', { id: job.id })}
      </p>
    )
  }

  let body: ReactNode = null
  const hasResult = Object.keys(r).length > 0

  if (job.kind === 'scan') {
    body = (
      <>
        <p style={{ margin: '0 0 6px' }}>
          {parts([
            count('result.scanFound', r.found),
            count('result.scanAdded', r.added),
            count('result.scanUpdated', r.updated),
            count('result.scanUnchanged', r.unchanged),
            num(r.missing) > 0 && count('result.scanMissing', r.missing),
            num(r.corrupt) > 0 && count('result.scanCorrupt', r.corrupt),
            num(r.errors) > 0 && count('result.failedCount', r.errors),
          ])}
        </p>
        {num(r.analysis_job_id) > 0 && (
          <p className="muted" style={{ margin: 0 }}>
            {t('result.scanFollowUp', { id: num(r.analysis_job_id) })}
          </p>
        )}
      </>
    )
  } else if (job.kind === 'fingerprint') {
    body = (
      <p style={{ margin: 0 }}>
        {parts([
          count('result.fpCandidates', r.candidates),
          count('result.fpComputed', r.computed),
          num(r.failed) > 0 && count('result.failedCount', r.failed),
        ])}
      </p>
    )
  } else if (job.kind === 'dedup_analyze') {
    const engine = record(r.engine)
    body = (
      <p style={{ margin: 0 }}>
        {parts([
          count('result.daGroups', r.groups),
          count('result.daFiles', r.duplicate_files),
          t('result.daReclaim', { size: humanBytes(num(r.reclaimable_bytes)) }),
          num(engine.scanned) > 0 && count('result.daScanned', engine.scanned),
        ])}
      </p>
    )
  } else if (job.kind === 'dedup_apply') {
    body = (
      <>
        <p style={{ margin: '0 0 6px' }}>
          {parts([
            count(dry ? 'result.dqWould' : 'result.dqMoved', r.quarantined),
            t(dry ? 'result.dqWouldFree' : 'result.dqFreed', { size: humanBytes(num(r.freed_bytes)) }),
            num(r.failed) > 0 && count('result.failedCount', r.failed),
          ])}
        </p>
        {!dry && num(r.quarantined) > 0 && (
          <p className="muted" style={{ margin: 0 }}>{t('result.dqRestore')}</p>
        )}
        {errors(list<string>(r.errors))}
      </>
    )
  } else if (job.kind === 'enrich') {
    const items = list<EnrichItem>(r.items)
    const changed = items.filter((i) => i.changed && Object.keys(i.changed).length > 0)
    const unmatched = items.filter((i) => i.unmatched)
    const failed = items.filter((i) => i.error)
    const reasons = record(r.unmatched_reasons)
    body = (
      <>
        <p style={{ margin: '0 0 8px' }}>
          {parts([
            count(dry ? 'result.enWould' : 'result.enApplied', r.applied),
            num(r.unmatched) > 0 && count('result.enUnmatched', r.unmatched),
            num(r.skipped) > 0 && count('result.enSkipped', r.skipped),
            num(r.failed) > 0 && count('result.failedCount', r.failed),
          ])}
        </p>
        {r.hint_code === 'acoustid_key'
          ? <div className="banner">{t('result.hintAcoustid')}</div>
          : text(r.hint) && <div className="banner">{text(r.hint)}</div>}

        {Object.keys(reasons).length > 0 && (
          <>
            <div className="group-label">{t('result.enWhyTitle')}</div>
            <ul style={{ margin: '4px 0 10px', paddingInlineStart: 20 }}>
              {Object.entries(reasons).map(([code, value]) => {
                const keys = REASON_KEYS[code]
                return keys ? (
                  <li key={code} style={{ marginBottom: 4 }}>
                    <strong>{count(keys.count, value)}.</strong>{' '}
                    <span className="muted">{t(keys.help)}</span>
                  </li>
                ) : <li key={code}>{code}: {n(num(value))}</li>
              })}
            </ul>
          </>
        )}

        {changed.length > 0 && (
          <>
            <div className="group-label">
              {dry ? t('result.enChangesWould') : t('result.enChangesDone')}
            </div>
            <table>
              <thead>
                <tr>
                  <th>{t('result.colTrack')}</th>
                  <th>{t('result.colChanges')}</th>
                  <th>{t('result.colConfidence')}</th>
                </tr>
              </thead>
              <tbody>
                {changed.slice(0, SHOWN).map((item) => (
                  <tr key={item.track_id}>
                    <Path value={item.path} root={root} />
                    <td>
                      {Object.entries(item.changed ?? {}).map(([name, pair]) => (
                        <span key={name} className="tag" style={{ marginInlineEnd: 4, marginBottom: 2 }}
                          title={`${String(pair[0] ?? '—')} → ${String(pair[1])}`}>
                          <span className="mono">{name}</span>: {String(pair[1])}
                        </span>
                      ))}
                      {item.artwork && (
                        <span className="tag blue" style={{ marginInlineEnd: 4 }}>
                          {t('result.artwork', { size: item.artwork })}
                        </span>
                      )}
                      {item.lyrics && (
                        <span className="tag blue">
                          {item.lyrics === 'synced' ? t('result.lyricsSynced') : t('result.lyricsPlain')}
                        </span>
                      )}
                    </td>
                    <td className="muted">{Math.round(num(item.confidence) * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {truncated(changed.length)}
          </>
        )}

        {unmatched.length > 0 && (
          <>
            <div className="group-label" style={{ marginTop: 12 }}>{t('result.enUnmatchedTitle')}</div>
            <table>
              <thead>
                <tr>
                  <th>{t('result.colTrack')}</th>
                  <th>{t('result.colWhy')}</th>
                  <th>{t('result.colBestGuess')}</th>
                </tr>
              </thead>
              <tbody>
                {unmatched.slice(0, SHOWN).map((item) => {
                  const keys = item.reason_code ? REASON_KEYS[item.reason_code] : undefined
                  const guess = item.best_guess
                  return (
                    <tr key={item.track_id}>
                      <Path value={item.path} root={root} />
                      <td className="muted" title={item.reason ?? ''}>
                        {keys ? t(keys.tag) : (item.reason ?? '—')}
                      </td>
                      <td>
                        {guess
                          ? `${[guess.artist, guess.title].filter(Boolean).join(' – ')}`
                            + `${guess.album ? ` (${guess.album}${guess.year ? `, ${guess.year}` : ''})` : ''}`
                            + ` · ${Math.round(num(item.confidence) * 100)}%`
                          : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
            {truncated(unmatched.length)}
          </>
        )}
        {errors(failed.map((i) => `${i.path}: ${i.error}`))}
      </>
    )
  } else if (job.kind === 'organize') {
    const preview = list<MoveRow>(r.preview)
    const notPlanned = list<NotPlanned>(r.not_planned)
    body = (
      <>
        <p style={{ margin: '0 0 8px' }}>
          {parts([
            count(dry ? 'organize.planned' : 'organize.moved', r.moved),
            count('organize.unchanged', r.unchanged),
            notPlanned.length > 0 && count('organize.notPlanned', notPlanned.length),
            !dry && num(r.failed) > 0 && count('organize.failed', r.failed),
          ])}
        </p>
        {preview.length > 0 && (
          <>
            <table>
              <thead>
                <tr><th>{t('organize.colFrom')}</th><th>{t('organize.colTo')}</th></tr>
              </thead>
              <tbody>
                {preview.slice(0, SHOWN).map((row) => (
                  <tr key={row.track_id}>
                    <Path value={row.from} root={root} /><Path value={row.to} root={root} />
                  </tr>
                ))}
              </tbody>
            </table>
            {truncated(preview.length)}
          </>
        )}
        {notPlanned.length > 0 && (
          <table style={{ marginTop: 10 }}>
            <thead>
              <tr><th>{t('result.colTrack')}</th><th>{t('organize.colReason')}</th></tr>
            </thead>
            <tbody>
              {notPlanned.slice(0, SHOWN).map((row) => (
                <tr key={row.track_id}>
                  <Path value={row.path} root={root} /><td className="muted">{row.reason ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {errors(list<string>(r.errors))}
      </>
    )
  } else if (job.kind === 'convert') {
    const failures = list<ConvertItem>(r.items).filter((i) => !i.ok && !i.skipped_reason)
    body = (
      <>
        <p style={{ margin: '0 0 6px' }}>
          {parts([
            count(dry ? 'convert.wouldConvert' : 'convert.resultConverted', r.converted),
            num(r.failed) > 0 && count('convert.resultFailed', r.failed),
            num(r.skipped) > 0 && count('convert.resultSkipped', r.skipped),
          ])}
        </p>
        {!dry && num(r.converted) > 0 && (
          <p className="muted" style={{ margin: 0 }}>
            {r.originals_kept === false
              ? t('convert.replacedNote', {
                size: humanBytes(num(r.saved_bytes)), count: n(num(r.sources_quarantined)),
              })
              : t('convert.keptNote', {
                count: n(num(r.converted)), size: humanBytes(num(r.written_bytes)),
              })}
          </p>
        )}
        {errors(failures.map((i) => `${i.src}: ${i.error ?? ''}`))}
      </>
    )
  } else if (job.kind === 'cleanup') {
    const byCategory = record(r.by_category)
    body = (
      <>
        <p style={{ margin: '0 0 6px' }}>
          {parts([
            dry
              ? count('result.clWould', r.found)
              : count('result.clRemoved', num(r.removed) + num(r.rows_removed)),
            !dry && num(r.quarantined) > 0 && count('result.clQuarantined', r.quarantined),
            num(r.failed) > 0 && count('result.failedCount', r.failed),
          ])}
        </p>
        {Object.keys(byCategory).length > 0 && (
          <p className="muted" style={{ margin: 0 }}>
            {Object.entries(byCategory).map(([name, value], i) => (
              <span key={name}>
                {i > 0 && ' · '}{name.replace(/_/g, ' ')}{' '}
                {n(num(typeof value === 'object' ? record(value).count : value))}
              </span>
            ))}
          </p>
        )}
        {text(r.note) && <p className="muted" style={{ margin: 0 }}>{text(r.note)}</p>}
        {errors(list<string>(r.errors))}
      </>
    )
  } else if (job.kind === 'quarantine_purge') {
    body = (
      <p style={{ margin: 0 }}>
        {parts([
          count('result.puItems', r.items),
          humanBytes(num(r.bytes)),
        ])}
      </p>
    )
  }

  return (
    <>
      {job.state === 'failed' && (
        <div className="banner danger">
          {t('result.failed', { error: job.message ?? job.state })}
        </div>
      )}
      {job.state === 'cancelled' && <div className="banner warn">{t('result.cancelled')}</div>}
      {job.state === 'done' && r.stopped === true && (
        <div className="banner warn">{t('result.stopped')}</div>
      )}
      {job.state !== 'failed' && dry && hasResult && WRITES.has(job.kind) && (
        <p className="muted" style={{ fontSize: 12.5, margin: '0 0 6px' }}>{t('result.previewNote')}</p>
      )}
      {/* A job that failed before it produced anything has an empty result;
          rendering its counts would say "0 tracks updated" under the error. */}
      {hasResult && body}
      {hasResult && body !== null && root && (
        <p className="muted" style={{ fontSize: 12, margin: '8px 0 0' }}>
          {t('result.pathsUnder')}{' '}
          <span className="mono"><PathText value={root} /></span>
        </p>
      )}
      {job.state !== 'failed' && !hasResult && (
        <p className="muted" style={{ margin: 0 }}>{t('result.noResult')}</p>
      )}
      {hasResult && (
        // Open by default for a kind this view has no words for: the stored
        // result is then the whole answer, not an appendix.
        <details style={{ marginTop: body === null ? 0 : 12 }} open={body === null}>
          <summary className="muted" style={{ cursor: 'pointer', fontSize: 12.5 }}>
            {t('result.showRaw')}
          </summary>
          <pre className="mono" style={{ maxHeight: 420, overflow: 'auto', direction: 'ltr' }}>
            {JSON.stringify(job.result, null, 2)}
          </pre>
        </details>
      )}
    </>
  )
}
