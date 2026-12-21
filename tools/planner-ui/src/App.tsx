import { Children, cloneElement, isValidElement, useCallback, useEffect, useId, useRef, useState } from 'react';
import type { FormEvent, ReactNode } from 'react';
import { api, create, date, wall } from './api';
import { days, defaultPlan, planInput, scheduleInput, stages } from './types';
import type { Host, Job, Look, Looks, Plan, PlanInput, Policy, Schedule, ScheduleInput, Snapshot } from './types';
import { defaultReel, ReelLook, ReelsDesk, reelDurations } from './Reels';

const icons: Record<string, string> = {
  home: 'M3 10 12 3l9 7v10H3ZM9 20v-7h6v7',
  topics: 'M5 3h14v18H5ZM8 8h8M8 12h8M8 16h5',
  calendar: 'M4 5h16v16H4ZM4 10h16M8 3v4M16 3v4M8 14h3M14 14h2M8 17h3',
  play: 'm9 5 11 7-11 7ZM3 4v16', plus: 'M12 5v14M5 12h14',
  arrow: 'M5 12h14m-5-5 5 5-5 5', close: 'm6 6 12 12M6 18 18 6',
  copy: 'M8 8h12v13H8ZM4 16H3V3h12v1', clock: 'M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0',
  check: 'm5 12 4 4L19 6', edit: 'm4 16 12-12 4 4L8 20H4ZM13 7l4 4',
  refresh: 'M20 8a8 8 0 1 0 0 8M20 3v5h-5', download: 'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'
};
function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={icons[name] || icons.topics} /></svg>;
}
function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  const id = useId();
  let attached = false;
  function connect(nodes: ReactNode): ReactNode {
    return Children.map(nodes, node => {
      if (!isValidElement<{ id?: string; 'aria-describedby'?: string; children?: ReactNode }>(node) || attached) return node;
      if (['input', 'textarea', 'select'].includes(String(node.type)) || node.type === Select) {
        attached = true;
        return cloneElement(node, { id, 'aria-describedby': hint ? `${id}-hint` : undefined });
      }
      return node.props.children ? cloneElement(node, { children: connect(node.props.children) }) : node;
    });
  }
  return <div className="field"><label className="field-label" htmlFor={id}>{label}</label>{connect(children)}{hint && <small id={`${id}-hint`}>{hint}</small>}</div>;
}
function Select({ value, onChange, options, label, id, 'aria-describedby': describedBy }: {
  value: string; onChange: (v: string) => void; options: string[] | Record<string, string>; label?: string; id?: string; 'aria-describedby'?: string
}) {
  const pairs = Array.isArray(options) ? options.map(v => [v, v]) : Object.entries(options);
  return <select id={id} aria-label={label} aria-describedby={describedBy} value={value} onChange={e => onChange(e.target.value)}>{pairs.map(([key, text]) => <option key={key} value={key}>{text}</option>)}</select>;
}
function Modal({ title, onClose, children, wide = false }: { title: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const current = ref.current; current?.showModal(); return () => current?.close(); }, []);
  return <dialog ref={ref} className={wide ? 'modal wide' : 'modal'} onCancel={onClose} aria-labelledby="dialog-title">
    <header className="modal-head"><div><span className="eyebrow">SPEAK FRENCH EASY</span><h2 id="dialog-title">{title}</h2></div><button className="icon-button" onClick={onClose} aria-label="Close dialog"><Icon name="close" /></button></header>
    {children}
  </dialog>;
}
function Timezone({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return <Field label="Timezone" hint="All dates below use this timezone."><input required list="timezones" value={value} onChange={e => onChange(e.target.value)} /><datalist id="timezones">{['Africa/Casablanca', 'Europe/Paris', 'Europe/London', 'America/New_York', 'UTC'].map(t => <option key={t} value={t} />)}</datalist></Field>;
}
function MissedPolicy({ value, onChange }: { value: Policy; onChange: (v: Policy) => void }) {
  return <Field label="If the computer was off" hint="Catch up once creates one episode on return. Skip ignores occurrences over 60 seconds late.">
    <Select value={value} onChange={v => onChange(v as Policy)} options={{ catch_up_once: 'Catch up once', skip: 'Skip missed creation' }} />
  </Field>;
}

function LookEditor({ look, onChange }: { look: Look; onChange: (look: Look) => void }) {
  const host = (key: 'emma' | 'lucas', patch: Partial<Host>) => onChange({ ...look, [key]: { ...look[key], ...patch } });
  return <div className="look-controls">
    <div className="form-grid"><Field label="Environment"><Select value={look.background} onChange={v => onChange({ ...look, background: v })} options={['paris', 'cafe', 'library', 'modern', 'apartment', 'christmas', 'summer']} /></Field>
      <Field label="Lighting"><Select value={look.lighting} onChange={v => onChange({ ...look, lighting: v })} options={['sunset', 'day', 'night']} /></Field></div>
    <div className="host-grid">{(['emma', 'lucas'] as const).map(key => <fieldset key={key}><legend><span className={`host-dot ${key}`} />{key === 'emma' ? 'Emma' : 'Lucas'}</legend>
      <Field label="Clothing"><Select value={look[key].outfit} options={['blazer', 'knit', 'shirt', 'hoodie', 'polo']} onChange={v => host(key, { outfit: v })} /></Field>
      <Field label="Clothing color"><div className="color-field"><input aria-label={`${key} clothing color`} type="color" value={look[key].color} onChange={e => host(key, { color: e.target.value })} /><code>{look[key].color}</code></div></Field>
      <Field label="Hairstyle"><Select value={look[key].hair} options={key === 'emma' ? ['loose', 'ponytail', 'bun'] : ['curly', 'short', 'swept']} onChange={v => host(key, { hair: v })} /></Field>
      {(['headphones', 'glasses', key === 'emma' ? 'earrings' : 'watch'] as const).map(accessory => <label className="check-field" key={accessory}><input type="checkbox" checked={!!look[key][accessory]} onChange={e => host(key, { [accessory]: e.target.checked })} />{accessory}</label>)}
    </fieldset>)}</div>
  </div>;
}

function LookPreview({ look }: { look: Look }) {
  const [url, setUrl] = useState('');
  const [state, setState] = useState('Loading preview…');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let objectUrl = '';
    setState('Updating preview…');
    const timer = setTimeout(async () => {
      try {
        const response = await fetch('/preview', { method: 'POST', body: JSON.stringify(look), headers: { 'Content-Type': 'application/json' }, signal: controller.signal });
        if (!response.ok) throw new Error('Preview unavailable. Check that the editor service is running.');
        objectUrl = URL.createObjectURL(await response.blob());
        if (!controller.signal.aborted) { setUrl(objectUrl); setState(''); }
      } catch (e) { if (!controller.signal.aborted) setState((e as Error).message); }
    }, 450);
    return () => { clearTimeout(timer); controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [look, attempt]);
  return <div className="preview-card"><div className="preview-image">{url ? <img src={url} alt="Studio preview of Emma and Lucas in the selected environment and wardrobe" /> : <div className="preview-empty"><Icon name="play" size={36} /><p>Your episode’s visual world</p></div>}
    {state && <div className="preview-status" role="status">{state}</div>}</div><div className="preview-caption"><span>LOOK PREVIEW <small>· No recording or quota used</small></span><button type="button" className="icon-button" onClick={() => setAttempt(v => v + 1)} aria-label="Refresh look preview"><Icon name="refresh" size={16} /></button></div></div>;
}

type TopicEditorState = { plan?: Plan; duplicate?: boolean; bulk?: boolean; reel?: boolean };
function TopicEditor({ editor, looks, onClose, onSaved }: { editor: TopicEditorState; looks: Looks; onClose: () => void; onSaved: () => void }) {
  const [value, setValue] = useState<PlanInput>(() => {
    if (!editor.plan) return { ...defaultPlan, ...(editor.reel ? { level: 'A2', reel: defaultReel } : {}) };
    const input = planInput(editor.plan);
    if (editor.duplicate) return { ...input, topic: input.topic.slice(0, 150) + ' (copy)', state: 'draft', creation_local: null, publishing_local: null };
    return { ...input, state: ['draft', 'active', 'cancelled'].includes(input.state) ? input.state : 'draft' };
  });
  const [tab, setTab] = useState('details');
  const [bulk, setBulk] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  function change<K extends keyof PlanInput>(key: K, next: PlanInput[K]) { setValue(v => ({ ...v, [key]: next })); }
  const look = value.style_mode === 'custom' ? (value.visuals || looks.presets[looks.automatic]) :
    looks.presets[value.style_mode === 'preset' ? value.preset || looks.automatic : looks.automatic];
  async function save(event: FormEvent) {
    event.preventDefault();
    if (uploading) return;
    setBusy(true); setError('');
    try {
      if (editor.plan && !editor.duplicate) {
        await api(`/planner/plans/${editor.plan.id}`, { value, revision: editor.plan.revision }, 'PUT');
      } else {
        const topics = editor.bulk ? bulk.split('\n').map(v => v.trim()).filter(Boolean) : [value.topic];
        if (!topics.length || topics.length > 100) throw new Error('Enter between 1 and 100 topics, one per line.');
        await create('/planner/plans', { plans: topics.map((topic, i) => ({ ...value, topic, position: value.position + i })) });
      }
      onSaved();
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  return <Modal wide title={editor.bulk ? 'A little inspiration, in bulk' : editor.plan && !editor.duplicate ? 'Edit topic plan' : 'Plan your next conversation'} onClose={onClose}>
    <form onSubmit={save}>
      <div className="editor-tabs" role="tablist" aria-label="Topic settings">{[['details', '01', 'Topic & format'], ['look', '02', 'Visual style'], ['schedule', '03', 'Timing']].map(([key, number, title]) => <button type="button" role="tab" aria-selected={tab === key} key={key} onClick={() => setTab(key)}><span>{number}</span>{title}</button>)}</div>
      <div className="modal-body">
        {tab === 'details' && <>
          <Field label="Production type"><Select value={value.reel?.format || 'episode'} onChange={v => setValue(current => {
            if (v === 'episode') return { ...current, reel: null };
            const format = v as 'conversation' | 'podcast';
            const reel = current.reel || defaultReel;
            return { ...current, provider: 'gemini', level: current.level === 'B2' ? 'B1' : current.level,
              reel: reel.format === format ? reel : { ...reel, format,
                target_seconds: format === 'podcast' ? 180 : 105, left_character: 'emma', right_character: 'lucas',
                left_name: undefined, right_name: undefined } };
          })} options={{ episode: 'Long episode', conversation: 'Reel · Everyday conversation', podcast: 'Reel · Mini podcast' }} /></Field>
          <Field label={editor.bulk ? 'Topics · one per line' : 'What will they talk about?'}>{editor.bulk ? <textarea required rows={7} value={bulk} onChange={e => setBulk(e.target.value)} placeholder={'Ordering at a Parisian café\nFinding your way around town\nMaking plans for the weekend'} /> : <textarea required minLength={3} maxLength={160} rows={2} value={value.topic} onChange={e => change('topic', e.target.value)} placeholder="e.g. Ordering your first café crème" />}</Field>
          <div className="form-grid three"><Field label="French level"><Select value={value.level} onChange={v => change('level', v)} options={{ A1: 'A1 · Beginner', A2: 'A2 · Elementary', B1: 'B1 · Intermediate', ...(!value.reel ? { B2: 'B2 · Upper intermediate' } : {}) }} /></Field>
            {value.reel ? <><Field label="Target duration"><Select value={String(value.reel.target_seconds)} onChange={v => change('reel', { ...value.reel!, target_seconds: Number(v) })}
              options={Object.fromEntries(reelDurations(value.reel.format).map(seconds => [seconds, `${seconds} seconds`]))} /></Field>
              <Field label="Voice recording"><Select value={value.reel.recording_mode} onChange={v => change('reel', { ...value.reel!, recording_mode: v })}
                options={{ continuous: 'Continuous conversation', custom: 'Custom slow voices' }} /></Field></> : <>
            <Field label="Target duration"><div className="input-unit"><input required type="number" min={1} max={20} value={value.minutes} onChange={e => change('minutes', Number(e.target.value))} /><span>minutes</span></div></Field>
            <Field label="Speaking pace"><Select value={value.pace} onChange={v => change('pace', v)} options={{ natural: 'Natural', slow: 'Slower', extra_slow: 'Very relaxed' }} /></Field></>}</div>
          <div className="form-grid">{!value.reel && <><Field label="Production provider"><Select value={value.provider} onChange={v => change('provider', v)} options={{ gemini: 'Google Gemini · via n8n', local: 'Offline · Qwen + Piper' }} /></Field>
            <Field label="Episode format"><Select value={value.format} onChange={v => change('format', v)} options={{ podcast: 'Two-host podcast', lesson: 'Lesson with exercises' }} /></Field></>}
            <Field label="Collection" hint="Group topics, and optionally target a collection from a schedule."><input maxLength={60} value={value.group} onChange={e => change('group', e.target.value)} placeholder="e.g. Everyday French" /></Field>
            <Field label="Queue order" hint="Lower numbers are taken first; ties use the date added."><input required type="number" min={0} max={999900} value={value.position} onChange={e => change('position', Number(e.target.value))} /></Field></div>
        </>}
        {tab === 'look' && (value.reel ? <ReelLook value={value.reel} level={value.level} change={v => change('reel', v)} uploadState={setUploading} /> : <div className="style-layout"><div><Field label="Styling"><Select value={value.style_mode} onChange={v => setValue(current => ({ ...current, style_mode: v, preset: current.preset || looks.automatic, visuals: current.visuals || look }))} options={{ automatic: 'Automatic · rotate studio looks', preset: 'Choose a preset', custom: 'Custom environment & hosts' }} /></Field>
          {value.style_mode === 'preset' && <Field label="Look preset"><Select value={value.preset || looks.automatic} onChange={v => change('preset', v)} options={Object.keys(looks.presets)} /></Field>}
          {value.style_mode === 'automatic' && <div className="note"><strong>A fresh setting, automatically.</strong><p>The next look is currently “{looks.automatic}”. The final look is chosen when this topic enters production and saved for all retries.</p></div>}
          {value.style_mode === 'custom' && <LookEditor look={look} onChange={v => change('visuals', v)} />}</div><div><LookPreview look={look} /><p className="fine">Uses the current approved artwork and natural host animation. This preview shows the environment and wardrobe.</p></div></div>)}
        {tab === 'schedule' && <><div className="form-grid"><Field label="Plan status"><Select value={value.state} onChange={v => change('state', v)} options={{ draft: 'Draft · keep for later', active: 'Active · create when due', cancelled: 'Cancelled · do not create' }} /></Field><Timezone value={value.timezone} onChange={v => change('timezone', v)} /></div>
          <div className="form-grid"><Field label="Create video on" hint="Leave empty to let a reusable schedule take this topic."><input type="datetime-local" value={value.creation_local || ''} onChange={e => change('creation_local', e.target.value || null)} /></Field>
            <Field label="Intended publication" hint={value.reel ? 'Suggested time for the finished Reel. Approve publication from Reels once it is ready.' : 'For planning only.'}><input type="datetime-local" value={value.publishing_local || ''} onChange={e => change('publishing_local', e.target.value || null)} /></Field></div>
          <MissedPolicy value={value.missed_policy} onChange={v => change('missed_policy', v)} />
          <div className="note"><strong>{value.state === 'active' ? 'This plan can start production automatically.' : 'Drafts and cancelled topics stay out of production.'}</strong><p>Active topics use their own creation date, or wait for a reusable schedule. {value.provider === 'gemini' && 'Creating a Gemini episode can use your Google quota.'} Leave Docker running; the browser can close.</p></div>
        </>}
        {error && <p className="error" role="alert">{error}</p>}
      </div>
      <footer className="modal-footer"><span className={`badge ${value.state === 'active' ? 'teal' : ''}`}>{value.state === 'active' ? 'Active plan' : value.state === 'draft' ? 'Draft' : 'Cancelled'}</span><div><button type="button" className="button quiet" disabled={busy} onClick={onClose}>Cancel</button><button className="button primary" disabled={busy || uploading}>{busy ? 'Saving…' : editor.bulk ? 'Save topics' : 'Save plan'}<Icon name="check" size={17} /></button></div></footer>
    </form>
  </Modal>;
}

function ScheduleEditor({ schedule, onClose, onSaved }: { schedule?: Schedule; onClose: () => void; onSaved: () => void }) {
  const [value, setValue] = useState<ScheduleInput>(schedule ? scheduleInput(schedule) : {
    name: 'Weekly conversations', group: '', timezone: 'Africa/Casablanca', weekdays: [0, 2, 4], at: '09:00', enabled: false, missed_policy: 'catch_up_once'
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  function change<K extends keyof ScheduleInput>(key: K, v: ScheduleInput[K]) { setValue(current => ({ ...current, [key]: v })); }
  async function save(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      if (schedule) await api(`/planner/schedules/${schedule.id}`, { value, revision: schedule.revision }, 'PUT');
      else await create('/planner/schedules', { value });
      onSaved();
    } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  }
  return <Modal title={schedule ? 'Edit creation schedule' : 'Make room for a routine'} onClose={onClose}><form onSubmit={save}><div className="modal-body">
    <p className="muted">Each occurrence takes one active topic without its own creation date, in queue order.</p>
    <Field label="Schedule name"><input required maxLength={80} value={value.name} onChange={e => change('name', e.target.value)} /></Field>
    <Field label="Production type"><Select value={value.production || 'episode'} onChange={v => change('production', v as 'episode' | 'reel')}
      options={{ episode: 'Long episodes', reel: 'Reels' }} /></Field>
    <Field label="Take topics from collection" hint="Leave empty to take the next eligible topic from any collection."><input value={value.group} maxLength={60} onChange={e => change('group', e.target.value)} placeholder="All collections" /></Field>
    <fieldset className="day-field"><legend>Create on</legend><div className="days">{days.map((day, i) => <button key={day} type="button" aria-pressed={value.weekdays.includes(i)} onClick={() => change('weekdays', value.weekdays.includes(i) ? value.weekdays.filter(v => v !== i) : [...value.weekdays, i].sort())}>{day}</button>)}</div></fieldset>
    <div className="form-grid"><Field label="Creation time"><input required type="time" value={value.at} onChange={e => change('at', e.target.value)} /></Field><Timezone value={value.timezone} onChange={v => change('timezone', v)} /></div>
    <MissedPolicy value={value.missed_policy} onChange={v => change('missed_policy', v)} />
    <label className="switch-field"><input type="checkbox" checked={value.enabled} onChange={e => change('enabled', e.target.checked)} /><div><strong>Enable automatic creation</strong><small>Saved plans continue after the browser closes. Gemini topics may use quota.</small></div></label>
    <p className="fine">An empty queue consumes the occurrence. Catch up once takes at most one topic per schedule on return. Repeated clock times run once; nonexistent clock times are skipped. Pausing preserves the next date, so the missed-date policy applies on resume.</p>
    {error && <p className="error" role="alert">{error}</p>}
  </div><footer className="modal-footer"><span className={`badge ${value.enabled ? 'teal' : ''}`}>{value.enabled ? 'Enabled' : 'Paused'}</span><div><button type="button" className="button quiet" disabled={busy} onClick={onClose}>Cancel</button><button className="button primary" disabled={busy}>{busy ? 'Saving…' : 'Save schedule'}</button></div></footer></form></Modal>;
}

function JobCard({ job, plan, onPlay, onRetry }: { job: Job; plan?: Plan; onPlay: () => void; onRetry: () => void }) {
  const stage = job.error ? 'Needs attention' : job.stage === 'ready' ? 'Video finished' : `${stages[job.stage] || job.stage}${job.active ? '' : ' · waiting'}`;
  return <article className="job-card"><div className={`job-symbol ${job.error ? 'failed' : job.stage === 'ready' ? 'complete' : ''}`}><Icon name={job.error ? 'refresh' : job.stage === 'ready' ? 'check' : 'play'} size={23} /></div><div className="job-content"><div className="row-between"><span className="eyebrow">{job.level} · {job.provider === 'gemini' ? 'GEMINI' : 'OFFLINE'} {plan && '· PLANNED EPISODE'}</span><span className={`badge ${job.error ? 'coral' : 'teal'}`}>{stage}</span></div>
    <h3>{job.title || job.topic}</h3><p className="muted">{job.look_name || 'Saved look'} <span className="dot">·</span> {job.duration ? `${Math.round(job.duration / 60 * 10) / 10} min recorded` : `${job.minutes} min target`} <span className="dot">·</span> {date(job.created)}</p>
    {job.stage !== 'ready' && <div className="stage-track" aria-label={`Production stage: ${stages[job.stage] || job.stage}`}>{Object.keys(stages).filter(s => s !== 'ready').map((s, i, all) => <span key={s} title={stages[s]} className={i <= all.indexOf(job.stage) ? 'reached' : ''} />)}</div>}
    {job.step && !job.error && job.stage !== 'ready' && <p className="fine">{job.step}</p>}{job.error && <p className="error">{job.error}</p>}
    <div className="job-footer"><code>{job.id}{plan && ` · Plan ${plan.id.slice(0, 6)}`}</code><div className="actions">{job.error && <button className="button small" onClick={onRetry}><Icon name="refresh" size={15} />Retry stage</button>}
      {job.stage === 'ready' && <><span className="unpublished">YouTube: not published</span><button className="button small dark" onClick={onPlay}><Icon name="play" size={15} />Watch</button><a className="button small" href={`/media/${job.id}?download=true`}><Icon name="download" size={15} />MP4</a><a className="text-link" href={`/files/${job.id}/fr.srt`}>FR subtitles</a><a className="text-link" href={`/files/${job.id}/en.srt`}>EN subtitles</a><a className="text-link" href={`/files/${job.id}/script.json`}>Script</a></>}
    </div></div></div></article>;
}

export default function App() {
  const [tab, setTab] = useState(() => new URLSearchParams(location.search).get('tab') === 'reels' ? 'reels' : 'overview');
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [looks, setLooks] = useState<Looks | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [topicEditor, setTopicEditor] = useState<TopicEditorState | null>(null);
  const [scheduleEditor, setScheduleEditor] = useState<{ schedule?: Schedule } | null>(null);
  const [playing, setPlaying] = useState<Job | null>(null);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [collection, setCollection] = useState('');
  const [retrying, setRetrying] = useState<string | null>(null);
  const refresh = useCallback(async () => {
    try {
      const [data, queue, presets] = await Promise.all([api<Snapshot>('/planner'), api<Job[]>('/jobs'), api<Looks>('/looks')]);
      setSnapshot(data); setJobs(queue); setLooks(presets); setError('');
    } catch (e) { setError(`Could not refresh the planner. ${(e as Error).message}`); }
  }, []);
  useEffect(() => { void refresh(); const timer = setInterval(() => { void refresh(); }, 10000); return () => clearInterval(timer); }, [refresh]);
  useEffect(() => { if (!notice) return; const timer = setTimeout(() => setNotice(''), 6000); return () => clearTimeout(timer); }, [notice]);
  const plans = snapshot?.plans || [];
  const schedules = snapshot?.schedules || [];
  const active = jobs.filter(j => j.stage !== 'ready');
  const ready = jobs.filter(j => j.stage === 'ready');
  const pending = plans.filter(p => p.state === 'active');
  const sorted = [...plans].sort((a, b) => a.position - b.position || a.created.localeCompare(b.created));
  const visiblePlans = sorted.filter(p => (filter === 'all' || p.state === filter) && (!collection || p.group === collection) && p.topic.toLowerCase().includes(search.toLowerCase()));
  const scheduledDates = [
    ...schedules.filter(s => s.enabled).map(s => ({ key: s.id, title: s.name, when: s.next_local ? wall(s.next_local) : date(s.next_due, s.timezone), tz: s.timezone, due: s.next_due, detail: 'Next eligible topic', schedule: s })),
    ...pending.filter(p => p.creation_local).map(p => ({ key: p.id, title: p.topic, when: wall(p.creation_local), tz: p.timezone, due: p.creation_due || p.creation_local!, detail: 'Individual creation date', plan: p }))
  ];
  const saved = () => { setTopicEditor(null); setScheduleEditor(null); setNotice('Saved. The backend will take care of the timing.'); void refresh(); };
  async function retry(job: Job) {
    setRetrying(job.id);
    try { await api(`/jobs/${job.id}/retry`, {}); setNotice('Stage retry requested. The same episode and look will be reused.'); void refresh(); }
    catch (e) { setError((e as Error).message); } finally { setRetrying(null); }
  }
  const jobCard = (job: Job) => <JobCard key={job.id} job={job} plan={plans.find(p => p.episode_id === job.id)} onPlay={() => setPlaying(job)} onRetry={() => { if (!retrying) void retry(job); }} />;
  return <div className="app-shell"><aside className="sidebar"><a className="brand" href="/app/"><span className="brand-mark">sfe<span>✦</span></span><div>Speak French<span>Easy · Studio</span></div></a><div className="workspace-label">YOUR WORKSPACE</div>
    <nav>{[['overview', 'home', 'Overview'], ['topics', 'topics', 'Topic plans'], ['schedules', 'calendar', 'Creation schedules'], ['library', 'play', 'Episode library'], ['reels', 'play', 'Reels']].map(([key, icon, title]) => <button key={key} className={tab === key ? 'selected' : ''} onClick={() => setTab(key)} aria-current={tab === key ? 'page' : undefined}><Icon name={icon} /><span>{title}</span>{key === 'topics' && <small>{plans.length}</small>}</button>)}</nav>
    <div className="sidebar-bottom"><div className="little-orbit">E<span>&</span>L</div><p>A little French.<br /><strong>A little more often.</strong></p><div className="local-status"><span className="live-dot" />Local production workspace</div><a href="http://localhost:5678/workflow/FrenchTopicsAuto1" target="_blank" rel="noreferrer">Open n8n worker ↗</a></div>
  </aside><div className="main-shell"><header className="topbar"><div><span className="breadcrumb">Workspace <span>/</span></span> {({ overview: 'Overview', topics: 'Topic plans', schedules: 'Creation schedules', library: 'Episode library', reels: 'Reels' } as Record<string, string>)[tab]}</div><div className="topbar-right"><span><Icon name="clock" size={15} />Africa/Casablanca</span><span className="avatar">S</span></div></header>
    <main><div className="page-heading"><div><span className="eyebrow">THE NEXT CONVERSATION STARTS HERE</span><h1>{({ overview: 'Bonjour, let’s make a plan.', topics: 'Good stories start with a topic.', schedules: 'Find your creation rhythm.', library: 'Your conversations, brought to life.', reels: 'Reels and publishing' } as Record<string, string>)[tab]}</h1><p className="muted">{tab === 'schedules' ? 'Set a creation routine. Keep intended publishing dates in your topic plans.' : tab === 'library' ? 'Follow production and review finished videos before publishing.' : tab === 'reels' ? 'Plan vertical videos and prepare them for posting.' : 'From a spark of an idea to a finished French conversation.'}</p></div><button className="button primary" disabled={!looks} onClick={() => tab === 'schedules' ? setScheduleEditor({}) : setTopicEditor({ reel: tab === 'reels' })}><Icon name="plus" size={18} />{tab === 'schedules' ? 'New schedule' : tab === 'reels' ? 'Plan a Reel' : 'New topic'}</button></div>
    {error && <div className="error alert" role="alert">{error}<button className="text-link" onClick={() => { void refresh(); }}>Refresh</button></div>}{notice && <div role="status" className="success alert"><Icon name="check" size={18} />{notice}</div>}
    {!snapshot && !error && <div className="empty">Loading your workspace…</div>}
    {snapshot && <>
      {(!snapshot.scheduler_enabled || snapshot.error) && <div className="error alert" role="alert">{snapshot.error || 'Automatic scheduling is disabled on the backend. Enable PLANNER_SCHEDULER_ENABLED to run scheduled plans.'}</div>}
      {tab === 'overview' && <><section className="hero"><div className="hero-copy"><span className="hero-kicker"><span />A SMALL PLAN. A STEADY HABIT.</span><h2>More conversations.<br /><em>Less keeping track.</em></h2><p>Plan the topics. Set the scene. Let Emma and Lucas turn your ideas into everyday French.</p><button className="button dark" onClick={() => { setTab('topics'); setTopicEditor({}); }}>Plan a conversation<Icon name="arrow" size={18} /></button></div><div className="hero-art" aria-hidden="true"><div className="orb one" /><div className="orb two" /><div className="floating-word bonjour">Bonjour !<span>Let’s talk French.</span></div><div className="art-card"><div className="art-top"><span>UP NEXT</span><span>✦</span></div><h3>Un café,<br />s’il vous plaît.</h3><div className="art-wave">▂ ▅ ▃ ▇ ▄ ▂ ▆ ▃ ▅ ▇ ▃ ▂ ▅</div><div className="art-hosts"><span>E</span><span>L</span><p>Emma & Lucas<br /><small>A conversation worth having.</small></p></div></div><div className="floating-word oui">Oui, avec plaisir. <span>Everyday French, made easy.</span></div></div></section>
        <div className="stats">{[[pending.length, 'Active topic plans', 'topics', 'coral'], [schedules.filter(s => s.enabled).length, 'Enabled schedules', 'calendar', 'gold'], [active.length, 'In production / stopped', 'play', 'teal'], [ready.length, 'Finished videos', 'check', 'navy']].map(([number, label, icon, tone]) => <button className="stat" key={label} onClick={() => setTab(icon === 'topics' ? 'topics' : icon === 'calendar' ? 'schedules' : 'library')}><span className={`stat-icon ${tone}`}><Icon name={String(icon)} /></span><div><strong>{number}</strong><span>{label}</span></div></button>)}</div>
        <div className="overview-columns"><section className="panel"><div className="section-head"><div><span className="eyebrow">ON THE HORIZON</span><h2>Upcoming creation</h2></div><button className="text-link" onClick={() => setTab('schedules')}>All schedules <Icon name="arrow" size={15} /></button></div>
          {scheduledDates.length ? scheduledDates.sort((a, b) => a.due.localeCompare(b.due)).slice(0, 5).map(item => <button key={item.key} className="upcoming-item" onClick={() => { if ('schedule' in item) setScheduleEditor({ schedule: item.schedule }); else setTopicEditor({ plan: item.plan }); }}><span className="calendar-tile"><Icon name="calendar" /></span><div><strong>{item.title}</strong><small>{item.detail} · {item.tz}</small></div><time>{item.when}</time></button>) : <Empty title="Give your ideas a time to shine" text="Add an active topic with a creation date, or enable a reusable schedule." action="Set up a schedule" onClick={() => setScheduleEditor({})} />}
        </section><section className="panel queue-preview"><div className="section-head"><div><span className="eyebrow">YOUR IDEA NOTEBOOK</span><h2>Next in the queue</h2></div><button className="icon-button" onClick={() => setTab('topics')} aria-label="View topic plans"><Icon name="arrow" /></button></div>
          {pending.filter(p => !p.creation_local).slice().sort((a, b) => a.position - b.position).slice(0, 4).map((p, i) => <button className="queue-item" key={p.id} onClick={() => setTopicEditor({ plan: p })}><span>{String(i + 1).padStart(2, '0')}</span><div><strong>{p.topic}</strong><small>{p.level} · {p.reel ? p.reel.target_seconds + 's Reel' : p.minutes + ' min'} · {p.group || 'General'}</small></div><Icon name="arrow" size={16} /></button>)}
          {!pending.some(p => !p.creation_local) && <Empty title="A blank page, full of possibilities" text="Active topics without a date are available to your reusable schedules." action="Add a topic" onClick={() => setTopicEditor({})} />}
        </section></div>
        <section className="production-section"><div className="section-head"><div><span className="eyebrow">FROM IDEA TO EPISODE</span><h2>Production desk</h2></div><button className="text-link" onClick={() => setTab('library')}>Open library <Icon name="arrow" size={15} /></button></div>{jobs.length ? [...active, ...ready].slice(0, 3).map(jobCard) : <div className="panel"><Empty title="Your first episode is still an idea" text="When an active plan is due, it appears here with its real production stages." /></div>}</section>
      </>}
      {tab === 'topics' && <><div className="toolbar"><input className="search" aria-label="Search topics" placeholder="Search your topics…" value={search} onChange={e => setSearch(e.target.value)} /><Select label="Filter plan status" value={filter} onChange={setFilter} options={{ all: 'All statuses', draft: 'Drafts', active: 'Active plans', submitting: 'Handing to producer', submitted: 'In production / finished', missed: 'Missed', cancelled: 'Cancelled' }} /><Select label="Filter collection" value={collection} onChange={setCollection} options={{ '': 'All collections', ...Object.fromEntries([...new Set(plans.map(p => p.group).filter(Boolean))].map(v => [v, v])) }} /><button className="button" onClick={() => setTopicEditor({ bulk: true })}><Icon name="plus" size={17} />Bulk add</button></div>
        <p className="fine">Queue order runs from low to high. Only active topics enter production. Drafts are safe to explore.</p>
        <div className="topic-list">{visiblePlans.map(p => { const job = jobs.find(j => j.id === p.episode_id); const locked = ['submitting', 'submitted'].includes(p.state); return <article className="topic-card" key={p.id}><div className="topic-order">{String(p.position).padStart(2, '0')}</div><div className="topic-main"><div className="row-between"><span className="eyebrow">{p.group || 'GENERAL'} · {p.level} · {p.reel ? p.reel.target_seconds + 's REEL' : p.minutes + ' MIN'}</span><span className={`badge ${p.state === 'active' || p.state === 'submitted' ? 'teal' : p.state === 'missed' ? 'coral' : ''}`}>{job ? job.error ? 'Needs attention' : stages[job.stage] || job.stage : p.state}</span></div><h3>{p.topic}</h3><div className="topic-meta"><span>{p.provider === 'gemini' ? 'Gemini' : 'Offline'} · {p.pace.replace('_', ' ')}</span><span>{p.reel ? 'Reel styling' : p.style_mode === 'automatic' ? 'Automatic look' : p.style_mode === 'preset' ? p.preset : 'Custom look'}</span><span><Icon name="calendar" size={14} />{p.creation_local ? wall(p.creation_local) : 'Next reusable schedule'} · {p.timezone}</span></div>
          {p.publishing_local && <p className="fine">Intended publication: {wall(p.publishing_local)} · {p.timezone}</p>}
          {p.episode_id && <button className="text-link episode-link" onClick={() => { if (p.reel) setTab('reels'); else { setTab('library'); setSearch(p.episode_id || ''); } }}>Episode {p.episode_id} <Icon name="arrow" size={14} /></button>}{p.handoff_error && <p className="error">{p.handoff_error}</p>}
        </div><div className="topic-actions">{!locked && <button className="icon-button" onClick={() => setTopicEditor({ plan: p })} aria-label={`Edit ${p.topic}`}><Icon name="edit" size={18} /></button>}<button className="icon-button" onClick={() => setTopicEditor({ plan: p, duplicate: true })} aria-label={`Duplicate ${p.topic}`}><Icon name="copy" size={18} /></button></div></article>; })}</div>
        {!visiblePlans.length && <div className="panel"><Empty title={plans.length ? 'No matching topics' : 'Your next great conversation starts here'} text="Add a topic, choose its style, then give it a date or a place in the queue." action="Add a topic" onClick={() => setTopicEditor({})} /></div>}
      </>}
      {tab === 'schedules' && <><div className="note schedule-note"><Icon name="clock" size={23} /><div><strong>Creation runs on the backend, even after you close this page.</strong><p>Keep Docker and the n8n worker running. A schedule creates one eligible topic at a time. Each schedule takes either long episodes or Reels.</p></div></div><div className="schedule-grid">{schedules.map(s => <article className="panel schedule-card" key={s.id}><div className="row-between"><span className="stat-icon gold"><Icon name="calendar" /></span><span className={`badge ${s.enabled ? 'teal' : ''}`}>{s.enabled ? 'Enabled' : 'Paused'}</span></div><h2>{s.name}</h2><p className="muted">{s.group || 'All collections'} · {s.production === 'reel' ? 'Reels' : 'Long episodes'}</p><div className="schedule-days">{days.map((d, i) => <span key={d} className={s.weekdays.includes(i) ? 'on' : ''}>{d}</span>)}</div><strong className="schedule-time">{s.at}<small>{s.timezone}</small></strong><dl><div><dt>Next creation{!s.enabled && ' (paused)'}</dt><dd>{s.next_local ? wall(s.next_local) : date(s.next_due, s.timezone)}</dd></div><div><dt>After downtime</dt><dd>{s.missed_policy === 'skip' ? 'Skip missed dates' : 'Catch up once'}</dd></div>{s.last_run && <div><dt>Last occurrence</dt><dd>{date(s.last_run, s.timezone)} · {/^(ep|reel)-/.test(s.last_outcome || '') ? `Queued ${s.last_outcome}` : s.last_outcome === 'empty' ? 'No eligible topic' : 'Skipped'}</dd></div>}</dl><button className="button full" onClick={() => setScheduleEditor({ schedule: s })}><Icon name="edit" size={16} />Edit schedule</button></article>)}</div>
        {!schedules.length && <div className="panel"><Empty title="A routine that works for you" text="Choose weekdays, a time and a collection. The next active topic will be created automatically." action="Create a schedule" onClick={() => setScheduleEditor({})} /></div>}
      </>}
      {tab === 'library' && <><div className="toolbar"><input className="search" aria-label="Search episodes" placeholder="Find an episode…" value={search} onChange={e => setSearch(e.target.value)} /><span className="fine">{ready.length} finished · {active.length} in production or stopped</span></div><div className="note"><strong>Finished here. Published later.</strong><p>A finished video has passed technical checks and is ready for your review. This library contains long episodes. Short-form publishing is available under Reels.</p></div><div className="library-list">{jobs.filter(j => `${j.id} ${j.topic} ${j.title || ''}`.toLowerCase().includes(search.toLowerCase())).map(jobCard)}</div>{!jobs.length && <div className="panel"><Empty title="A home for every episode" text="Your existing and scheduled episodes will appear here as production progresses." /></div>}</>}
      {tab === 'reels' && <ReelsDesk plans={plans} />}
      <footer className="page-footer"><span>Speak French Easy <span className="dot">·</span> One conversation at a time.</span><span><span className={`live-dot ${snapshot.scheduler_enabled && !snapshot.error ? '' : 'off'}`} />{snapshot.scheduler_enabled ? `Scheduler checked ${snapshot.last_tick ? date(snapshot.last_tick) : 'starting…'}` : 'Scheduler paused'} <span className="dot">·</span> Refreshes every 10s</span></footer>
    </>}
    </main></div>
    {topicEditor && looks && <TopicEditor editor={topicEditor} looks={looks} onClose={() => setTopicEditor(null)} onSaved={saved} />}
    {scheduleEditor && <ScheduleEditor schedule={scheduleEditor.schedule} onClose={() => setScheduleEditor(null)} onSaved={saved} />}
    {playing && <Modal wide title={playing.title || playing.topic} onClose={() => setPlaying(null)}><div className="modal-body"><video controls autoPlay playsInline src={`/media/${playing.id}`} /><div className="row-between"><span className="badge teal">Video finished</span><span className="unpublished">YouTube: not published</span></div><p className="muted">Review the conversation, subtitles and educational accuracy before publication.</p><a className="button dark" href={`/media/${playing.id}?download=true`}><Icon name="download" size={17} />Download MP4</a></div></Modal>}
  </div>;
}

function Empty({ title, text, action, onClick }: { title: string; text: string; action?: string; onClick?: () => void }) {
  return <div className="empty"><span className="empty-spark">✦</span><h3>{title}</h3><p>{text}</p>{action && <button className="text-link" onClick={onClick}>{action}<Icon name="arrow" size={16} /></button>}</div>;
}
