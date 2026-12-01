import { useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, Sparkles, Plus, Trash2, Check } from 'lucide-react';
import { runToolkitTool, createDraft } from '../api/apiClient';
import Button from '../components/ui/Button';
import { useToast } from '../context/ToastContext';

const field =
  'w-full px-3 py-2 rounded-lg border border-[#E5E2DA] dark:border-[#232B3E] bg-white dark:bg-[#171D2B] text-sm text-[#1F2430] dark:text-white outline-none focus:border-[#5B5BD6]';
const Input = (p) => <input {...p} className={field} />;
const Select = ({ children, ...p }) => <select {...p} className={field}>{children}</select>;
const Badge = ({ children }) => (
  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">{children}</span>
);

const PLATFORMS = ['instagram', 'youtube', 'linkedin', 'x'];
const GOALS = ['grow followers', 'promote product', 'educate', 'entertain'];
const TONES = ['casual', 'professional', 'funny', 'inspirational', 'bold', 'educational'];
const CTYPE_COLORS = {
  Reel: 'bg-pink-50 text-pink-700 border-pink-200',
  post: 'bg-blue-50 text-blue-700 border-blue-200',
  thread: 'bg-slate-100 text-slate-700 border-slate-200',
  video: 'bg-red-50 text-red-700 border-red-200',
  carousel: 'bg-emerald-50 text-emerald-700 border-emerald-200',
};

export default function Planner() {
  const { addToast } = useToast();
  const [form, setForm] = useState({
    topic: '', audience: 'general audience', goal: 'grow followers',
    platforms: ['instagram', 'youtube'], posts_per_week: 4, weeks: 2,
    tone: 'casual', start_date: '',
  });
  const [items, setItems] = useState([]);
  const [meta, setMeta] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [added, setAdded] = useState(false);

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const togglePlat = (p) =>
    set('platforms', form.platforms.includes(p)
      ? form.platforms.filter((x) => x !== p)
      : [...form.platforms, p]);

  const generate = async () => {
    setLoading(true); setError(''); setAdded(false);
    try {
      const res = await runToolkitTool('planner', {
        topic: form.topic, audience: form.audience, goal: form.goal,
        platforms: form.platforms, posts_per_week: form.posts_per_week,
        weeks: form.weeks, tone: form.tone, start_date: form.start_date || undefined,
      });
      setItems(res.result.items || []);
      setMeta({ provider: res.provider, is_mock: res.is_mock });
    } catch (e) {
      setError(e.message || 'Generation failed. Please try again.');
    } finally { setLoading(false); }
  };

  const patch = (i, k, v) =>
    setItems((arr) => arr.map((it, idx) => (idx === i ? { ...it, [k]: v } : it)));
  const remove = (i) => setItems((arr) => arr.filter((_, idx) => idx !== i));

  const toDraft = (it) => ({
    platform: it.platform === 'x' ? 'twitter' : it.platform,
    title: it.title,
    status: 'scheduled',
    scheduled_date: it.date,
    tags: (it.hashtags || []).map((h) => h.replace('#', '')),
    language: 'English',
    hook: it.hook,
    content_payload: { idea: it.idea, caption: it.caption, content_type: it.content_type, planner: true },
  });

  const addOne = async (it) => {
    await createDraft(toDraft(it));
    addToast(`"${it.title}" added to calendar`, 'success');
  };

  const addAll = async (status) => {
    const drafts = items.map(toDraft);
    if (status === 'idea') drafts.forEach((d) => { d.status = 'idea'; });
    for (const d of drafts) await createDraft(d);
    setAdded(true);
    addToast(`${drafts.length} items saved`, 'success');
  };

  // group by ISO week
  const weeks = {};
  items.forEach((it) => {
    const wk = it.date ? it.date.slice(0, 7) : 'unscheduled';
    (weeks[wk] = weeks[wk] || []).push(it);
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#1F2430] dark:text-white flex items-center gap-2.5">
          <Sparkles className="w-7 h-7 text-[#5B5BD6]" /> AI Content Planner
          {meta?.is_mock && <Badge color="amber">Mock fallback</Badge>}
        </h1>
        <p className="text-sm text-[#5B6475] dark:text-[#94A3B8] mt-1">
          Generate a ready-to-schedule content calendar for your niche.
        </p>
      </div>

      {/* Form */}
      <div className="card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="sm:col-span-2">
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Niche / Topic</label>
          <Input value={form.topic} onChange={(e) => set('topic', e.target.value)} placeholder="e.g. AI tools for creators" />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Target audience</label>
          <Input value={form.audience} onChange={(e) => set('audience', e.target.value)} />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Goal</label>
          <Select value={form.goal} onChange={(e) => set('goal', e.target.value)}>
            {GOALS.map((g) => <option key={g} value={g}>{g}</option>)}
          </Select>
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Tone</label>
          <Select value={form.tone} onChange={(e) => set('tone', e.target.value)}>
            {TONES.map((t) => <option key={t} value={t}>{t}</option>)}
          </Select>
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Posts / week (3–7)</label>
          <Input type="number" min={3} max={7} value={form.posts_per_week} onChange={(e) => set('posts_per_week', Number(e.target.value))} />
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Duration</label>
          <Select value={form.weeks} onChange={(e) => set('weeks', Number(e.target.value))}>
            <option value={2}>2 weeks</option><option value={4}>4 weeks</option>
          </Select>
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Start date (optional)</label>
          <Input type="date" value={form.start_date} onChange={(e) => set('start_date', e.target.value)} />
        </div>
        <div className="sm:col-span-2 lg:col-span-3">
          <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">Platforms</label>
          <div className="flex flex-wrap gap-2">
            {PLATFORMS.map((p) => (
              <button key={p} type="button" onClick={() => togglePlat(p)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${form.platforms.includes(p) ? 'bg-[#5B5BD6] text-white border-[#5B5BD6]' : 'bg-white dark:bg-[#171D2B] text-[#5B6475] border-[#E5E2DA] dark:border-[#232B3E]'}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
        <div className="sm:col-span-2 lg:col-span-3 flex items-center gap-3">
          <Button onClick={generate} disabled={loading || form.topic.trim().length < 3 || !form.platforms.length} icon={Sparkles}>
            {loading ? 'Planning…' : 'Generate Plan'}
          </Button>
          {items.length > 0 && (
            <>
              <Button variant="secondary" onClick={() => addAll('scheduled')} icon={CalendarDays}>Add all to Calendar</Button>
              <Button variant="secondary" onClick={() => addAll('idea')}>Save all as Drafts</Button>
            </>
          )}
        </div>
      </div>

      {added && (
        <div className="card p-4 border-emerald-200 bg-emerald-50 dark:bg-emerald-950/30 text-sm text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <Check className="w-4 h-4" /> Plan saved —{' '}
          <Link to="/drafts" className="font-bold underline">open Calendar &amp; Drafts</Link>
        </div>
      )}

      {/* States */}
      {loading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[0, 1, 2, 3].map((i) => <div key={i} className="card p-4 h-36 animate-pulse bg-[#FAF9F6] dark:bg-[#131825]" />)}
        </div>
      )}
      {!loading && error && (
        <div className="card p-6 text-center">
          <p className="text-sm text-red-600 mb-3">{error}</p>
          <Button variant="secondary" onClick={generate}>Retry</Button>
        </div>
      )}
      {!loading && !error && items.length === 0 && (
        <div className="card p-10 text-center text-sm text-[#858D9D]">
          Fill in the form and hit <b>Generate Plan</b> — your week-by-week content calendar appears here.
        </div>
      )}

      {/* Results grouped by month/week */}
      {!loading && Object.keys(weeks).sort().map((wk) => (
        <div key={wk}>
          <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#858D9D] mb-2">{wk}</h3>
          <div className="space-y-3">
            {weeks[wk].map((it, i) => (
              <div key={i} className="card p-4">
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <span className="text-[11px] font-bold text-[#5B6475] dark:text-[#94A3B8]">{it.date}</span>
                  <Badge color="blue" className="capitalize">{it.platform}</Badge>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${CTYPE_COLORS[it.content_type] || 'bg-slate-100 text-slate-600 border-slate-200'}`}>{it.content_type}</span>
                  <div className="ml-auto flex items-center gap-1.5">
                    <Button size="sm" variant="secondary" icon={CalendarDays} onClick={() => addOne(it)}>Add to Calendar</Button>
                    <button onClick={() => remove(i)} className="p-1.5 text-[#858D9D] hover:text-red-500" title="Remove"><Trash2 className="w-4 h-4" /></button>
                  </div>
                </div>
                <input value={it.title} onChange={(e) => patch(i, 'title', e.target.value)}
                  className="w-full text-sm font-bold text-[#1F2430] dark:text-white bg-transparent border-b border-transparent focus:border-[#5B5BD6] outline-none mb-1" />
                <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] mb-1"><b>Idea:</b> {it.idea}</p>
                <input value={it.hook} onChange={(e) => patch(i, 'hook', e.target.value)} placeholder="Hook"
                  className="w-full text-xs text-[#5B6475] dark:text-[#94A3B8] bg-transparent border-b border-transparent focus:border-[#5B5BD6] outline-none mb-1" />
                <textarea value={it.caption} onChange={(e) => patch(i, 'caption', e.target.value)} rows={2}
                  className="w-full text-xs text-[#5B6475] dark:text-[#94A3B8] bg-transparent outline-none resize-none mb-1" />
                <div className="flex flex-wrap gap-1">
                  {(it.hashtags || []).map((h, j) => <span key={j} className="text-[10px] text-[#5B5BD6]">{h}</span>)}
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
