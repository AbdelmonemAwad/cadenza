import { useEffect, useState } from 'react'
import { api } from '../api/client'
import JobResult, { kindKey, type JobDetail } from '../components/JobResult'
import { useI18n, type TranslationKey } from '../i18n'

type Job = {
  id: number; kind: string; state: string; dry_run: boolean
  processed: number; total: number; message: string | null
  created_at: string; started_at: string | null; finished_at: string | null
}
type Task = {
  id: number; name: string; job_kind: string; cron: string
  params: Record<string, unknown>; enabled: boolean
  last_run: string | null; next_run: string | null
}

const STATE_TAG: Record<string, string> = {
  done: 'ok', failed: 'danger', running: 'blue', pending: '', cancelled: 'warn',
}
const STATE_KEYS: Record<string, TranslationKey> = {
  done: 'result.stateDone', failed: 'result.stateFailed', running: 'result.stateRunning',
  pending: 'result.statePending', cancelled: 'result.stateCancelled',
}

export default function Jobs() {
  const { t, d } = useI18n()
  const [jobs, setJobs] = useState<Job[]>([])
  const [tasks, setTasks] = useState<Task[]>([])
  const [kinds, setKinds] = useState<string[]>([])
  const [detail, setDetail] = useState<JobDetail | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [form, setForm] = useState({ name: '', job_kind: 'scan', cron: '0 3 * * *' })

  const load = () => {
    // Surfaced, not swallowed. `.catch(() => {})` left both tables empty and
    // indistinguishable from a NAS with nothing scheduled and nothing run.
    // Cleared on success, so one dropped poll does not leave the banner up.
    Promise.all([
      api.get<{ items: Job[] }>('/jobs?limit=30').then((r) => setJobs(r.items)),
      api.get<Task[]>('/jobs/schedule/tasks').then(setTasks),
    ]).then(() => setError(null)).catch((e) => setError((e as Error).message))
  }

  useEffect(() => {
    load()
    api.get<string[]>('/jobs/kinds').then(setKinds).catch((e) => setError((e as Error).message))
    const timer = setInterval(load, 8000)
    return () => clearInterval(timer)
  }, [])

  const save = async () => {
    if (!form.name.trim()) { setMessage(t('jobs.nameRequired')); return }
    try {
      await api.post('/jobs/schedule/tasks', { ...form, params: {}, enabled: true })
      setForm({ name: '', job_kind: 'scan', cron: '0 3 * * *' })
      setMessage(t('jobs.saved'))
      load()
    } catch (e) { setMessage((e as Error).message) }
  }

  // Every action below used to call the API and reload, with no catch. A
  // toggle, run or delete that failed changed nothing on screen and said
  // nothing, so the natural response was to press the button again.
  const toggle = async (task: Task) => {
    setMessage(null)
    try {
      await api.post('/jobs/schedule/tasks', { ...task, enabled: !task.enabled })
      load()
    } catch (e) { setMessage((e as Error).message) }
  }

  const runNow = async (task: Task) => {
    setMessage(null)
    try {
      const r = await api.post<{ job_id: number }>(`/jobs/schedule/tasks/${task.id}/run`)
      setMessage(t('jobs.runQueued', { id: r.job_id }))
      load()
    } catch (e) { setMessage((e as Error).message) }
  }

  const remove = async (task: Task) => {
    setMessage(null)
    try {
      await api.del(`/jobs/schedule/tasks/${task.id}`)
      setMessage(t('jobs.deleted'))
      load()
    } catch (e) { setMessage((e as Error).message) }
  }

  const cancel = async (job: Job) => {
    setMessage(null)
    try {
      await api.post(`/jobs/${job.id}/cancel`)
      load()
    } catch (e) { setMessage((e as Error).message) }
  }

  const viewResult = (job: Job) =>
    api.get<JobDetail>(`/jobs/${job.id}`).then(setDetail)
      .catch((e) => setMessage((e as Error).message))

  // A readable name for each kind; one this build has no name for keeps its
  // internal one rather than showing nothing.
  const kindName = (kind: string) => {
    const key = kindKey(kind)
    return key ? t(key) : kind
  }

  return (
    <>
      <div className="page-head">
        <h1>{t('jobs.title')}</h1>
        <p>{t('jobs.subtitle')}</p>
      </div>
      {error && <div className="banner danger">{t('jobs.loadFailed', { error })}</div>}
      {message && <div className="banner">{message}</div>}

      <div className="card" style={{ marginBottom: 16 }}>
        <h3>{t('jobs.scheduleTitle')}</h3>
        <div className="toolbar">
          <input type="text" placeholder={t('jobs.taskName')} value={form.name}
            style={{ maxWidth: 240 }}
            onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <select value={form.job_kind} style={{ width: 200 }}
            onChange={(e) => setForm({ ...form, job_kind: e.target.value })}>
            {kinds.map((k) => <option key={k} value={k}>{kindName(k)}</option>)}
          </select>
          <input type="text" className="mono" placeholder="0 3 * * *" value={form.cron}
            style={{ maxWidth: 160 }}
            onChange={(e) => setForm({ ...form, cron: e.target.value })} />
          <button className="btn primary" onClick={save}>{t('app.save')}</button>
          <span className="muted">{t('jobs.cronHint')}</span>
        </div>

        <table>
          <thead>
            <tr>
              <th>{t('jobs.colName')}</th>
              <th>{t('jobs.colKind')}</th>
              <th>{t('jobs.colSchedule')}</th>
              <th>{t('jobs.colLastRun')}</th>
              <th>{t('jobs.colNextRun')}</th>
              <th>{t('jobs.colStatus')}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {tasks.map((task) => (
              <tr key={task.id}>
                <td>{task.name}</td>
                <td title={task.job_kind}>{kindName(task.job_kind)}</td>
                <td className="mono">{task.cron}</td>
                <td className="muted">{d(task.last_run)}</td>
                <td className="muted">{d(task.next_run)}</td>
                <td>
                  <span className={`tag ${task.enabled ? 'ok' : ''}`}>
                    {task.enabled ? t('jobs.enabled') : t('jobs.disabled')}
                  </span>
                </td>
                <td style={{ whiteSpace: 'nowrap' }}>
                  <button className="btn sm" onClick={() => toggle(task)}>
                    {task.enabled ? t('jobs.disable') : t('jobs.enable')}
                  </button>{' '}
                  <button className="btn sm" onClick={() => runNow(task)}>
                    {t('jobs.runNow')}
                  </button>{' '}
                  <button className="btn sm danger" onClick={() => remove(task)}>
                    {t('jobs.delete')}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>{t('jobs.historyTitle')}</h3>
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>{t('jobs.colKind')}</th>
              <th>{t('jobs.colStatus')}</th>
              <th>{t('jobs.colProgress')}</th>
              <th>{t('jobs.colMode')}</th>
              <th>{t('jobs.colStarted')}</th>
              <th>{t('jobs.colMessage')}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.id}>
                <td className="mono">{job.id}</td>
                <td title={job.kind}>{kindName(job.kind)}</td>
                <td>
                  <span className={`tag ${STATE_TAG[job.state] ?? ''}`}>
                    {STATE_KEYS[job.state] ? t(STATE_KEYS[job.state]) : job.state}
                  </span>
                </td>
                <td>{job.total ? `${job.processed}/${job.total}` : '—'}</td>
                <td>
                  <span className={`tag ${job.dry_run ? '' : 'warn'}`}>
                    {job.dry_run ? t('jobs.modeDryRun') : t('jobs.modeExecute')}
                  </span>
                </td>
                {/* "Started" showed created_at -- when the job was queued.
                    Behind a long scan a job can wait an hour, and the column
                    then said it had been running that whole time. The queue
                    time is still there, on hover. */}
                <td className="muted" title={t('jobs.queuedAt', { when: d(job.created_at) })}>
                  {d(job.started_at)}
                </td>
                <td className="muted truncate" style={{ maxWidth: 240 }} title={job.message ?? ''}>
                  <bdi>{job.message ?? ''}</bdi>
                </td>
                <td style={{ whiteSpace: 'nowrap' }}>
                  <button className="btn sm" onClick={() => viewResult(job)}>
                    {t('jobs.viewResult')}
                  </button>
                  {/* Queued jobs are cancellable too -- the runner has always
                      accepted it -- but the button only appeared once a job was
                      running, so anything waiting behind a long scan could not
                      be dropped from here. */}
                  {(job.state === 'running' || job.state === 'pending') && (
                    <button className="btn sm danger" style={{ marginInlineStart: 4 }}
                      onClick={() => cancel(job)}>
                      {job.state === 'running' ? t('jobs.stopJob') : t('jobs.cancelJob')}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {detail !== null && (
        <div className="card" style={{ marginTop: 16 }}>
          <div style={{ display: 'flex' }}>
            <h3 style={{ margin: 0 }}>
              {t('jobs.resultTitle')} · {kindName(detail.kind)} #{detail.id}
            </h3>
            <div className="spacer" />
            <button className="btn sm" onClick={() => setDetail(null)}>{t('app.close')}</button>
          </div>
          {/* This was the stored JSON, printed: a few hundred lines for an
              enrichment, with the three numbers that matter somewhere inside.
              The JSON is still there, behind "Raw result". */}
          <div style={{ marginTop: 10 }}>
            <JobResult job={detail} />
          </div>
        </div>
      )}
    </>
  )
}
