import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { api, date } from './api';
import type { Plan, ReelStyle } from './types';

const root = '/planner/reels';
const names = { youtube: 'YouTube Shorts', instagram: 'Instagram Reels', facebook: 'Facebook Reels', tiktok: 'TikTok' } as const;
type Platform = keyof typeof names;
const platforms = Object.keys(names) as Platform[];

type ReelOptions = {
  backgrounds: Record<string, string>; outfits: Record<string, string>; recording_modes: Record<string, string>;
  podcast_sets: Record<string, string>; characters: Record<string, { label: string; appearance?: string }>;
  character_outfits: Record<string, string[]>;
};
type ReelJob = {
  id: string; title?: string; stage: string; duration_seconds?: number; error?: string; waiting_for_response: boolean;
  settings: ReelStyle & { topic: string; level: string };
  files: string[]; recording_ready?: boolean; voice_review?: boolean; timing_advisory?: boolean;
};
type Copy = { title: string; description: string; tags: string[] };
type Delivery = { status: string; due: string; message?: string; remote_id?: string; url?: string };
type Posting = {
  draft: { revision: number; source: string; platforms: Record<Platform, Copy> };
  generation: string; generation_error?: string; publishing_enabled: boolean;
  limits: Record<string, number>; deliveries: Partial<Record<Platform, Delivery>>;
};

export const defaultReel: ReelStyle = {
  format: 'conversation', recording_mode: 'continuous', target_seconds: 105,
  background: 'reception', podcast_set: 'warm', left_character: 'emma', right_character: 'lucas',
  emma_outfit: 'teacher', lucas_outfit: 'casual',
  show_characters: true, show_desk: true, show_headphones: true, show_microphones: true,
};
export const reelDurations = (format: ReelStyle['format']) => format === 'podcast' ? [60, 90, 120, 180, 240, 300] : [90, 105, 120];
export function reelUrl(path: string) {
  const url = new URL(path, window.location.origin);
  url.port = '8093';
  return url.href;
}
function useOptions() {
  const [options, setOptions] = useState<ReelOptions>();
  const [error, setError] = useState('');
  useEffect(() => {
    const stop = new AbortController();
    api<ReelOptions>(root + '/options', undefined, 'GET', stop.signal)
      .then(setOptions).catch(e => { if (!stop.signal.aborted) setError(e.message); });
    return () => stop.abort();
  }, []);
  return { options, error };
}

function Dropdown({ label, value, options, change }: {
  label: string; value: string; options: Record<string, string>; change: (v: string) => void;
}) {
  return <label className="field"><span className="field-label">{label}</span><select value={value} onChange={e => change(e.target.value)}>
    {Object.entries(options).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
  </select></label>;
}

export function ReelLook({ value, level, change, uploadState }: {
  value: ReelStyle; level: string; change: (v: ReelStyle) => void; uploadState: (busy: boolean) => void;
}) {
  const { options, error } = useOptions();
  const [uploadError, setUploadError] = useState('');
  const [uploading, setUploading] = useState(false);
  const [preview, setPreview] = useState('');
  const [previewError, setPreviewError] = useState('');
  useEffect(() => {
    const stop = new AbortController();
    const timer = setTimeout(() => {
      setPreviewError('');
      api<{ url: string }>(root + '/preview', { ...value, level, topic: 'An everyday French conversation' }, 'POST', stop.signal)
        .then(result => { if (!stop.signal.aborted) setPreview(reelUrl(result.url + '?export')); })
        .catch(e => { if (!stop.signal.aborted) setPreviewError(e.message); });
    }, 350);
    return () => { clearTimeout(timer); stop.abort(); };
  }, [value, level]);

  async function upload(file: File) {
    setUploading(true); uploadState(true); setUploadError('');
    try {
      const response = await fetch(root + '/backgrounds', { method: 'POST', body: file });
      const body = await response.json();
      if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Image upload failed');
      change({ ...value, background_image: body.id });
    } catch (e) { setUploadError((e as Error).message); }
    finally { setUploading(false); uploadState(false); }
  }

  if (!options) return <p role="status">{error || 'Loading Reels styling…'}</p>;
  const podcast = value.format === 'podcast';
  return <div className="style-layout reel-look"><div>
    <fieldset disabled={uploading} className="reel-fields">
      <Dropdown label={podcast ? 'Podcast artwork' : 'Conversation setting'} value={podcast ? value.podcast_set : value.background}
        options={podcast ? options.podcast_sets : options.backgrounds}
        change={v => change({ ...value, [podcast ? 'podcast_set' : 'background']: v })} />
      {(['left', 'right'] as const).map(side => {
        const identity = side === 'left' ? 'left_character' : 'right_character';
        const outfit = side === 'left' ? 'emma_outfit' : 'lucas_outfit';
        const speaker = side === 'left' ? 'left_name' : 'right_name';
        const label = side === 'left' ? 'Left' : 'Right';
        return <div className="form-grid" key={side}>
          {!podcast && <Dropdown label={label + ' character'} value={value[identity]} options={Object.fromEntries(
            Object.entries(options.characters).map(([id, person]) => [id, person.label + (person.appearance ? ' · ' + person.appearance : '')])
          )} change={v => {
            const outfits = options.character_outfits[v];
            change({ ...value, [identity]: v, [speaker]: options.characters[v].label,
              [outfit]: outfits.includes(value[outfit]) ? value[outfit] : 'casual' });
          }} />}
          <Dropdown label={label + ' outfit'} value={value[outfit]} options={Object.fromEntries(
            (options.character_outfits[value[identity]] || []).map(id => [id, options.outfits[id]])
          )} change={v => change({ ...value, [outfit]: v })} />
          <label className="field"><span className="field-label">{label} speaker name</span>
            <input maxLength={32} value={value[speaker] ?? ''} placeholder={options.characters[value[identity]]?.label}
              onChange={e => change({ ...value, [speaker]: e.target.value || undefined })} />
          </label>
        </div>;
      })}
      <label className="field"><span className="field-label">Upload background</span>
        <input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => { if (e.target.files?.[0]) void upload(e.target.files[0]); }} />
      </label>
      {value.background_image && <button className="text-link" type="button" onClick={() => change({ ...value, background_image: null })}>Use setting background</button>}
      {uploadError && <p className="error" role="alert">{uploadError}</p>}
      {([['show_characters', 'Show characters'], ['show_desk', podcast ? 'Show table' : 'Show desk'],
        ...(podcast ? [['show_headphones', 'Show headphones'], ['show_microphones', 'Show microphones']] : [])
      ] as [keyof ReelStyle, string][]).map(([key, label]) => <label className="check-field" key={key}>
        <input type="checkbox" checked={!!value[key]} onChange={e => change({ ...value, [key]: e.target.checked })} />{label}
      </label>)}
    </fieldset>
  </div><div>
    {preview ? <iframe className="reel-preview" title="Reel look preview" src={preview} sandbox="allow-scripts allow-same-origin" />
      : <p className="muted">Loading scene preview…</p>}
    {previewError && <p className="error" role="alert">{previewError}</p>}
  </div></div>;
}

function PostingEditor({ job, plan }: { job: ReelJob; plan?: Plan }) {
  const [view, setView] = useState<Posting>();
  const [platform, setPlatform] = useState<Platform>('youtube');
  const [form, setForm] = useState<Record<Platform, {title: string; description: string; tags: string}>>();
  const [dirty, setDirty] = useState(false);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [when, setWhen] = useState(plan?.publishing_local || '');
  const [timezone, setTimezone] = useState(plan?.timezone || 'Africa/Casablanca');
  const [visibility, setVisibility] = useState('private');
  const [audience, setAudience] = useState('');
  const [confirm, setConfirm] = useState(false);
  const path = `${root}/${job.id}`;
  useEffect(() => setConfirm(false), [revision]);
  function accept(next: Posting) {
    setView(next);
    setForm(Object.fromEntries(platforms.map(key => {
      const copy = next.draft.platforms[key];
      return [key, { ...copy, tags: copy.tags.join(', ') }];
    })) as NonNullable<typeof form>);
    setRevision(next.draft.revision);
    setDirty(false);
  }
  useEffect(() => {
    const stop = new AbortController();
    async function load() {
      try {
        const next = await api<Posting>(path + '/posting', undefined, 'GET', stop.signal);
        if (stop.signal.aborted) return;
        if (!dirty) accept(next); else setView(next);
      } catch (e) { if (!stop.signal.aborted) setError((e as Error).message); }
    }
    void load();
    const timer = setInterval(load, 6000);
    return () => { stop.abort(); clearInterval(timer); };
  }, [path, dirty, busy]);

  async function act(action: () => Promise<Posting>, message: string) {
    setBusy(true); setError(''); setNotice('');
    try { accept(await action()); setNotice(message); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  async function copy(text: string) {
    try { await navigator.clipboard.writeText(text); setNotice('Copied'); }
    catch { setError('Clipboard unavailable. Select and copy the text directly.'); }
  }
  if (!view || !form) return <p role="status">{error || 'Loading posting details…'}</p>;
  const value = form[platform];
  function edit(key: keyof typeof value, v: string) {
    setForm(previous => previous && ({ ...previous, [platform]: { ...previous[platform], [key]: v } }));
    setDirty(true); setConfirm(false); setNotice('');
  }
  function save(e: FormEvent) {
    e.preventDefault();
    const copy = Object.fromEntries(platforms.map(key => [key, { ...form![key],
      tags: form![key].tags.split(',').map(tag => tag.trim()).filter(Boolean) }]));
    void act(() => api(path + '/posting', { revision, platforms: copy }, 'PUT'), 'Posting details saved');
  }
  const delivery = view.deliveries[platform];
  const canQueue = !delivery || ['failed','cancelled'].includes(delivery.status);
  const tooLong = (job.duration_seconds || 0) > (view.limits[platform] || Infinity);
  const tags = value.tags.split(',').map(tag => tag.trim().replace(/^#+/, '')).filter(Boolean);
  const hashtags = (platform === 'instagram' ? tags.slice(0, 5) : tags)
    .map(tag => tag.replace(/[^\p{L}\p{N}_]/gu, '')).filter(Boolean).map(tag => '#' + tag);
  const caption = [value.description, hashtags.join(' ')].filter(Boolean).join('\n\n');
  return <div className="reel-posting">
    <div className="row-between"><h3>Posting details</h3><span className="badge">{view.generation === 'queued' ? 'Gemini draft queued' :
      view.draft.source === 'gemini' ? 'Gemini draft' : view.draft.source === 'edited' ? 'Edited' : 'Channel template'}</span></div>
    <div className="reel-platforms" aria-label="Posting platform">{platforms.map(key => <button type="button" key={key}
      className={key === platform ? 'button primary' : 'button quiet'} aria-pressed={key === platform}
      onClick={() => { setPlatform(key); setConfirm(false); }}>{names[key]}</button>)}</div>
    <form onSubmit={save}>
      <label className="field"><span className="field-label">Title</span><input required maxLength={100} value={value.title} onChange={e => edit('title', e.target.value)} /></label>
      <label className="field"><span className="field-label">Description</span><textarea required rows={3} maxLength={1500} value={value.description} onChange={e => edit('description', e.target.value)} /></label>
      <label className="field"><span className="field-label">Tags</span><input value={value.tags} onChange={e => edit('tags', e.target.value)} placeholder="Separate tags with commas" /></label>
      <div className="reel-platforms">
        <button className="button primary" disabled={!dirty || busy || view.generation === 'queued'}>Save posting details</button>
        <button type="button" className="button quiet" onClick={() => void copy(value.title)}>Copy title</button>
        <button type="button" className="button quiet" onClick={() => void copy(caption)}>Copy caption</button>
        <button type="button" className="button quiet" onClick={() => void copy(tags.join(', '))}>Copy tags</button>
        <button type="button" className="button quiet" disabled={dirty || busy || view.generation === 'queued'}
          onClick={() => void act(() => api(path + '/posting/generate', {}), 'Gemini draft requested')}>Draft with Gemini</button>
      </div>
    </form>
    {view.generation_error && <p className="muted">{view.generation_error}</p>}
    <div className="reel-delivery">
      {platform === 'tiktok' ? <p className="muted">Download the Reel and copy the caption to post in TikTok.</p> : <>
        {delivery && <p><strong>{delivery.status.replaceAll('_',' ')}</strong> · {date(delivery.due, timezone)}
          {delivery.url && <> · <a href={delivery.url} target="_blank" rel="noreferrer">Open post</a></>}
          {delivery.remote_id && !delivery.url && <> · ID {delivery.remote_id}</>}
          {delivery.message && <><br />{delivery.message}</>}
          {delivery.status === 'queued' && <>{' '}<button type="button" className="text-link" disabled={busy}
            onClick={() => void act(() => api(`${path}/publications/${platform}/cancel`, {}), 'Publication cancelled')}>Cancel publication</button></>}</p>}
        {!view.publishing_enabled && <p className="muted">Automatic publishing needs a configured n8n worker. Manual copy and download are available.</p>}
        {tooLong && <p className="muted">The finished video exceeds the {view.limits[platform]}s limit for this upload route. Use a shorter cut or post manually.</p>}
        {view.publishing_enabled && canQueue && !tooLong && <form onSubmit={e => {
          e.preventDefault();
          if (!confirm || dirty || busy) return;
          void act(() => api(path + '/publications', { platform, revision, publish_local: when || null, timezone,
            visibility: platform === 'youtube' ? visibility : 'public', made_for_kids: platform === 'youtube' ? audience === 'kids' : null
          }), 'Publication queued');
          setConfirm(false);
        }}>
          <div className="form-grid">
            <label className="field"><span className="field-label">Publish at · optional</span>
              <input type="datetime-local" value={when} onChange={e => { setWhen(e.target.value); setConfirm(false); }} /></label>
            <label className="field"><span className="field-label">Timezone</span>
              <input value={timezone} required onChange={e => { setTimezone(e.target.value); setConfirm(false); }} /></label>
            {platform === 'youtube' && <>
              <Dropdown label="YouTube visibility" value={visibility} options={{private:'Private',unlisted:'Unlisted',public:'Public'}}
                change={v => { setVisibility(v); setConfirm(false); }} />
              <Dropdown label="YouTube audience" value={audience} options={{'':'Choose audience', general:'Not made for kids', kids:'Made for kids'}}
                change={v => { setAudience(v); setConfirm(false); }} />
            </>}
          </div>
          <label className="check-field"><input type="checkbox" checked={confirm} onChange={e => setConfirm(e.target.checked)} />
            Approve this video and saved posting details for {names[platform]}</label>
          <button className="button primary" disabled={!confirm || dirty || busy || (platform === 'youtube' && !audience)}>
            {when ? 'Schedule publication' : 'Queue publication'}
          </button>
        </form>}
      </>}
    </div>
    {notice && <p role="status">{notice}</p>}
    {error && <p className="error" role="alert">{error}</p>}
  </div>;
}

export function ReelsDesk({ plans }: { plans: Plan[] }) {
  const [jobs, setJobs] = useState<ReelJob[]>([]);
  const [selected, setSelected] = useState(() => new URLSearchParams(location.search).get('reel') || '');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const stop = new AbortController();
    async function load() {
      try {
        const queue = await api<ReelJob[]>(root, undefined, 'GET', stop.signal);
        if (!stop.signal.aborted) { setJobs(queue); setError(''); }
      } catch (e) { if (!stop.signal.aborted) setError((e as Error).message); }
      finally { if (!stop.signal.aborted) setLoading(false); }
    }
    void load();
    const timer = setInterval(load, 10000);
    return () => { stop.abort(); clearInterval(timer); };
  }, []);
  const job = jobs.find(item => item.id === selected);
  return <>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="library-list">{jobs.map(item => <article key={item.id} className="job-card">
      <div className="job-main"><h3>{item.title || item.settings.topic}</h3><p className="muted">
        {item.settings.format === 'podcast' ? 'Mini podcast' : 'Everyday conversation'} · {item.settings.level}
        {item.duration_seconds ? ` · ${item.duration_seconds}s` : ''} · {item.error ? 'Needs attention' : item.stage === 'ready' ? 'Video ready' : item.stage}
      </p></div>
      {item.stage === 'ready' ? <button type="button" className="button" onClick={() => setSelected(item.id)}>Posting details</button>
        : <a className="button" href={reelUrl('/#jobs')}>Open Reels studio</a>}
    </article>)}</div>
    {!jobs.length && !error && <p className="muted">{loading ? 'Loading Reels…' : 'Finished Reels will appear here with their posting details.'}</p>}
    {job?.stage === 'ready' && <dialog ref={element => { if (element && !element.open) element.showModal(); }} className="modal wide"
      onCancel={() => setSelected('')} aria-labelledby="reel-posting-title">
      <header className="modal-head"><h2 id="reel-posting-title">{job.title || job.settings.topic}</h2>
        <button className="button quiet" type="button" onClick={() => setSelected('')}>Close</button></header>
      <div className="modal-body">
        <div className="reel-platforms">
          <a className="button" href={reelUrl(`/jobs/${job.id}/files/video.mp4?download=true`)}>Download MP4</a>
          {job.files.includes('thumbnail.jpg') && <a className="button quiet" href={reelUrl(`/jobs/${job.id}/files/thumbnail.jpg?download=true`)}>Download cover</a>}
          {job.files.includes('review.html') && <a className="button quiet" href={reelUrl(`/jobs/${job.id}/files/review.html`)} target="_blank" rel="noreferrer">Review video</a>}
        </div>
        <PostingEditor key={job.id} job={job} plan={plans.find(plan => plan.episode_id === job.id)} />
      </div>
    </dialog>}
  </>;
}
