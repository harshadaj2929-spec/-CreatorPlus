import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { runToolkitTool, createDraft } from '../api/apiClient';
import { useToast } from '../context/ToastContext';
import PlatformBadge from '../components/PlatformBadge';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import Tabs from '../components/ui/Tabs';
import {
  Wrench,
  Recycle,
  Zap,
  MessageSquareQuote,
  Search,
  Play,
  Loader2,
  Copy,
  Check,
  Save,
  CalendarPlus,
  AlertTriangle,
  Sparkles,
} from 'lucide-react';

const TABS = [
  { id: 'repurpose', label: 'Repurpose Engine', icon: Recycle, badge: 'Pro' },
  { id: 'hooks', label: 'Viral Hooks', icon: Zap },
  { id: 'captions', label: 'Captions', icon: MessageSquareQuote },
  { id: 'seo', label: 'SEO & Titles', icon: Search },
];

const PLATFORMS = ['youtube', 'instagram', 'twitter', 'linkedin'];
const TONES = ['casual', 'professional', 'funny', 'inspirational', 'bold', 'educational'];

function MockBadge() {
  return (
    <span className="inline-flex items-center space-x-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-900/50">
      <AlertTriangle className="w-3 h-3" />
      <span>Mock fallback — add API keys for real AI</span>
    </span>
  );
}

function CopyBtn({ text, id, copied, setCopied }) {
  return (
    <button
      onClick={() => {
        navigator.clipboard.writeText(text);
        setCopied(id);
        setTimeout(() => setCopied(null), 1500);
      }}
      className="text-slate-400 hover:text-[#5B5BD6] transition p-1"
      title="Copy"
    >
      {copied === id ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
    </button>
  );
}

/** Save-to-drafts / add-to-calendar actions shared by every result card. */
function SaveActions({ title, platform, language = 'English', hook = null, tags = [], payload, compact = false }) {
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);

  const save = async (status = 'drafted', scheduledDate = null) => {
    setBusy(true);
    try {
      await createDraft({
        platform: platform || 'youtube',
        title: (title || 'Untitled').slice(0, 120),
        status,
        scheduled_date: scheduledDate,
        tags,
        language,
        hook,
        content_payload: payload,
      });
      addToast(status === 'scheduled' ? 'Added to Content Calendar' : 'Saved to Drafts!', 'success');
      navigate('/drafts');
    } catch (err) {
      addToast(`Save failed: ${err.message}`, 'error');
    } finally {
      setBusy(false);
    }
  };

  const addToCalendar = () => {
    const d = new Date();
    d.setDate(d.getDate() + 3);
    save('scheduled', d.toISOString().slice(0, 10));
  };

  if (compact) {
    return (
      <div className="flex items-center space-x-1">
        <button
          onClick={() => save('drafted')}
          disabled={busy}
          className="text-[10px] font-bold text-[#5B5BD6] hover:underline disabled:opacity-50"
        >
          Save
        </button>
        <span className="text-slate-300">·</span>
        <button
          onClick={addToCalendar}
          disabled={busy}
          className="text-[10px] font-bold text-[#14B8A6] hover:underline disabled:opacity-50"
        >
          Calendar
        </button>
      </div>
    );
  }

  return (
    <div className="flex items-center space-x-2">
      <Button size="sm" variant="teal" icon={Save} loading={busy} onClick={() => save('drafted')}>
        Save to Drafts
      </Button>
      <Button size="sm" variant="secondary" icon={CalendarPlus} loading={busy} onClick={addToCalendar}>
        Add to Calendar
      </Button>
    </div>
  );
}

function ResultShell({ title, icon: Icon, isMock, children, actions }) {
  return (
    <Card className="p-5 space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#1F2430] dark:text-white flex items-center space-x-2">
          {Icon && <Icon className="w-4 h-4 text-[#5B5BD6]" />}
          <span>{title}</span>
        </h3>
        <div className="flex items-center space-x-2">
          {isMock && <MockBadge />}
          {actions}
        </div>
      </div>
      {children}
    </Card>
  );
}

const inputCls =
  'w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]';
const labelCls =
  'block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5';

export default function Toolkit() {
  const { addToast } = useToast();
  const [tab, setTab] = useState('repurpose');

  // Shared form state
  const [text, setText] = useState('');
  const [topic, setTopic] = useState('');
  const [platform, setPlatform] = useState('instagram');
  const [tone, setTone] = useState('casual');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [meta, setMeta] = useState(null);
  const [copied, setCopied] = useState(null);

  const run = async () => {
    setError(null);
    setResult(null);

    const payload =
      tab === 'repurpose'
        ? { text: text.trim() }
        : { topic: topic.trim(), platform, tone };

    if (tab === 'repurpose' && text.trim().length < 50) {
      setError('Please provide at least 50 characters of content to repurpose.');
      return;
    }
    if (tab !== 'repurpose' && topic.trim().length < 3) {
      setError('Please enter a topic (at least 3 characters).');
      return;
    }

    setLoading(true);
    try {
      const res = await runToolkitTool(tab, payload);
      setResult(res.result);
      setMeta({ provider: res.provider, is_mock: res.is_mock });
      addToast('Generated successfully', 'success');
    } catch (err) {
      setError(err.message || 'Generation failed');
      addToast(`Generation failed: ${err.message}`, 'error');
    } finally {
      setLoading(false);
    }
  };

  const renderForm = () => (
    <Card className="p-6 space-y-4">
      {tab === 'repurpose' ? (
        <div>
          <label className={labelCls}>Source Content (script, blog post, or text)</label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={8}
            placeholder="Paste your YouTube script, blog post or any long-form content here…"
            className={`${inputCls} resize-none`}
          />
          <p className="text-[10px] text-[#858D9D] mt-1">{text.trim().length} characters (min 50)</p>
        </div>
      ) : (
        <>
          <div>
            <label className={labelCls}>Topic / Idea</label>
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. 5 morning habits of top creators…"
              className={inputCls}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={labelCls}>Platform</label>
              <select value={platform} onChange={(e) => setPlatform(e.target.value)} className={inputCls}>
                {PLATFORMS.map((p) => (
                  <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>
                ))}
              </select>
            </div>
            {tab !== 'seo' && (
              <div>
                <label className={labelCls}>Tone</label>
                <select value={tone} onChange={(e) => setTone(e.target.value)} className={inputCls}>
                  {TONES.map((t) => (
                    <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
                  ))}
                </select>
              </div>
            )}
          </div>
        </>
      )}

      {error && (
        <div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900/50 text-xs text-red-600 dark:text-red-400">
          {error}
        </div>
      )}

      <Button variant="primary" size="lg" className="w-full" icon={loading ? Loader2 : Play} loading={loading} onClick={run}>
        {loading ? 'Generating…' : 'Generate'}
      </Button>
    </Card>
  );

  const renderResults = () => {
    if (!result) {
      return (
        <Card className="p-10 text-center">
          <Wrench className="w-10 h-10 text-[#C9C4B8] dark:text-[#3A4358] mx-auto mb-3" />
          <p className="text-sm font-semibold text-[#5B6475] dark:text-[#94A3B8]">
            Results will appear here
          </p>
          <p className="text-xs text-[#858D9D] mt-1">
            Powered by your configured LLM provider (Groq → Gemini → mock).
          </p>
        </Card>
      );
    }

    return (
      <div className="space-y-5">
        {meta?.is_mock && (
          <div className="flex items-center space-x-2">
            <MockBadge />
            <span className="text-[11px] text-[#858D9D]">provider: {meta.provider}</span>
          </div>
        )}

        {/* REPURPOSE */}
        {tab === 'repurpose' && (
          <>
            {result.instagram_reels?.map((r, i) => (
              <ResultShell
                key={`reel-${i}`}
                title={`Instagram Reel ${i + 1}: ${r.title}`}
                icon={Recycle}
                isMock={meta?.is_mock}
              >
                <pre className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap font-sans leading-relaxed p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] max-h-48 overflow-y-auto">
                  {r.script}
                </pre>
                <p className="text-xs text-[#5B6475] dark:text-[#94A3B8]">{r.caption}</p>
                <div className="flex flex-wrap gap-1">
                  {r.hashtags?.map((h, j) => (
                    <span key={j} className="text-[11px] text-[#E1306C] font-medium">{h}</span>
                  ))}
                </div>
                <div className="flex justify-end">
                  <SaveActions
                    title={r.title}
                    platform="instagram"
                    hook={r.script?.slice(0, 140)}
                    tags={r.hashtags?.map((h) => h.replace('#', '')) || []}
                    payload={r}
                  />
                </div>
              </ResultShell>
            ))}

            {result.linkedin_posts?.map((p, i) => (
              <ResultShell key={`li-${i}`} title={`LinkedIn Post ${i + 1}: ${p.angle}`} icon={Recycle} isMock={meta?.is_mock}>
                <pre className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap font-sans leading-relaxed p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                  {p.post}
                </pre>
                <div className="flex justify-end">
                  <SaveActions title={p.angle} platform="linkedin" hook={p.post?.slice(0, 140)} payload={p} />
                </div>
              </ResultShell>
            ))}

            <ResultShell title="X / Twitter Posts (5)" icon={Recycle} isMock={meta?.is_mock}>
              <div className="space-y-2">
                {result.x_posts?.map((t, i) => (
                  <div key={i} className="flex items-start justify-between gap-2 p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                    <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] flex-1">{t}</p>
                    <CopyBtn text={t} id={`x-${i}`} copied={copied} setCopied={setCopied} />
                  </div>
                ))}
              </div>
            </ResultShell>

            <ResultShell title="Hooks (5)" icon={Zap} isMock={meta?.is_mock}>
              <div className="space-y-1.5">
                {result.hooks?.map((h, i) => (
                  <div key={i} className="flex items-center justify-between gap-2 text-xs font-medium text-[#1F2430] dark:text-slate-200 py-1.5 px-3 rounded-lg bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                    <span className="flex-1">{h}</span>
                    <CopyBtn text={h} id={`hook-${i}`} copied={copied} setCopied={setCopied} />
                  </div>
                ))}
              </div>
            </ResultShell>

            {result.captions && (
              <ResultShell title="Platform Captions" icon={MessageSquareQuote} isMock={meta?.is_mock}>
                <div className="space-y-3">
                  {Object.entries(result.captions).map(([plat, cap]) => (
                    <div key={plat} className="p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                      <div className="flex items-center justify-between mb-1.5">
                        <PlatformBadge platform={plat} size="sm" />
                        <CopyBtn text={cap} id={`cap-${plat}`} copied={copied} setCopied={setCopied} />
                      </div>
                      <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap">{cap}</p>
                    </div>
                  ))}
                </div>
              </ResultShell>
            )}

            {result.thumbnail_text_ideas?.length > 0 && (
              <ResultShell title="Thumbnail Text Ideas" icon={Sparkles} isMock={meta?.is_mock}>
                <div className="flex flex-wrap gap-2">
                  {result.thumbnail_text_ideas.map((t, i) => (
                    <span key={i} className="text-xs font-bold px-3 py-1.5 rounded-xl bg-brand-50 dark:bg-brand-950/50 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800">
                      {t}
                    </span>
                  ))}
                </div>
              </ResultShell>
            )}

            <Card variant="tintedTeal" className="p-4 flex items-center justify-between flex-wrap gap-3">
              <span className="text-xs font-semibold text-[#0D9488] dark:text-teal-300">
                Save the whole repurposed pack?
              </span>
              <SaveAllRepurpose result={result} />
            </Card>
          </>
        )}

        {/* HOOKS */}
        {tab === 'hooks' && result.hooks && (
          <ResultShell title={`10 Hooks — ${topic}`} icon={Zap} isMock={meta?.is_mock}>
            <div className="space-y-1.5">
              {result.hooks.map((h, i) => (
                <div key={i} className="flex items-center justify-between gap-2 p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                  <p className="text-xs font-medium text-[#1F2430] dark:text-slate-200 flex-1">{h}</p>
                  <div className="flex items-center space-x-1">
                    <CopyBtn text={h} id={`hk-${i}`} copied={copied} setCopied={setCopied} />
                    <SaveActions compact title={h.slice(0, 60)} platform={platform} hook={h} payload={{ hook: h, topic }} />
                  </div>
                </div>
              ))}
            </div>
          </ResultShell>
        )}

        {/* CAPTIONS */}
        {tab === 'captions' && result.captions && (
          <>
            {result.captions.map((cap, i) => (
              <ResultShell key={i} title={`Caption Variant ${i + 1}`} icon={MessageSquareQuote} isMock={meta?.is_mock}>
                <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap leading-relaxed">{cap}</p>
                <div className="flex items-center justify-between">
                  <CopyBtn text={`${cap}\n\n${(result.hashtags || []).join(' ')}`} id={`capv-${i}`} copied={copied} setCopied={setCopied} />
                  <SaveActions title={topic} platform={platform} hook={cap?.slice(0, 140)} tags={result.hashtags || []} payload={{ caption: cap, hashtags: result.hashtags, cta: result.cta, topic }} />
                </div>
              </ResultShell>
            ))}
            <ResultShell title="Hashtags & CTA" icon={MessageSquareQuote} isMock={meta?.is_mock}>
              <div className="flex flex-wrap gap-1.5">
                {result.hashtags?.map((h, i) => (
                  <span key={i} className="text-[11px] text-[#5B5BD6] dark:text-brand-300 font-medium">{h}</span>
                ))}
              </div>
              {result.cta && (
                <p className="text-xs font-semibold text-[#1F2430] dark:text-white mt-2">CTA: {result.cta}</p>
              )}
            </ResultShell>
          </>
        )}

        {/* SEO */}
        {tab === 'seo' && result.titles && (
          <>
            <ResultShell title={`5 SEO Titles — ${topic}`} icon={Search} isMock={meta?.is_mock}>
              <div className="space-y-1.5">
                {result.titles.map((t, i) => (
                  <div key={i} className="flex items-center justify-between gap-2 p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                    <p className="text-xs font-medium text-[#1F2430] dark:text-slate-200 flex-1">
                      <span className="text-[#858D9D] mr-1.5">{i + 1}.</span>{t}
                    </p>
                    <div className="flex items-center space-x-1">
                      <CopyBtn text={t} id={`seo-${i}`} copied={copied} setCopied={setCopied} />
                      <SaveActions compact title={t} platform={platform} hook={t} payload={{ title: t, topic }} />
                    </div>
                  </div>
                ))}
              </div>
            </ResultShell>
            <ResultShell title="Meta Description" icon={Search} isMock={meta?.is_mock}>
              <p className="text-xs text-[#5B6475] dark:text-[#94A3B8]">{result.description}</p>
            </ResultShell>
            <ResultShell title="Tags & Keywords" icon={Search} isMock={meta?.is_mock}>
              <div className="space-y-2">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1">Keywords</div>
                  <div className="flex flex-wrap gap-1.5">
                    {result.keywords?.map((k, i) => (
                      <span key={i} className="text-[11px] px-2.5 py-1 rounded-full bg-brand-50 dark:bg-brand-950/50 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800 font-medium">{k}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1">Tags</div>
                  <div className="text-[11px] text-[#858D9D] font-mono">{result.tags?.join(', ')}</div>
                </div>
              </div>
            </ResultShell>
          </>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#1F2430] dark:text-white flex items-center space-x-2.5">
          <span>Creator Toolkit</span>
          <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-700 border border-brand-200 dark:bg-brand-950/50 dark:text-brand-300 dark:border-brand-900/50">
            AI Tools
          </span>
        </h1>
        <p className="text-sm text-[#5B6475] dark:text-[#94A3B8] mt-1">
          Repurpose, hook, caption and optimise your content — every result can be saved to Drafts or the Calendar.
        </p>
      </div>

      <Tabs tabs={TABS} activeTab={tab} onChange={setTab} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-4">{renderForm()}</div>
        <div className="lg:col-span-8">
          <AnimatePresence mode="wait">
            <motion.div
              key={tab + (result ? JSON.stringify(result).length : 'empty')}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2 }}
            >
              {renderResults()}
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

/** Save every repurposed item as its own draft. */
function SaveAllRepurpose({ result }) {
  const { addToast } = useToast();
  const [busy, setBusy] = useState(false);

  const saveAll = async () => {
    setBusy(true);
    let saved = 0;
    const items = [];
    result.instagram_reels?.forEach((r) =>
      items.push({ platform: 'instagram', title: r.title, hook: r.script?.slice(0, 140), tags: r.hashtags?.map((h) => h.replace('#', '')) || [], payload: r })
    );
    result.linkedin_posts?.forEach((p) =>
      items.push({ platform: 'linkedin', title: p.angle, hook: p.post?.slice(0, 140), tags: [], payload: p })
    );
    (result.x_posts || []).forEach((t, i) =>
      items.push({ platform: 'twitter', title: `X post ${i + 1}`, hook: t?.slice(0, 140), tags: [], payload: { post: t } })
    );
    try {
      for (const item of items) {
        // eslint-disable-next-line no-await-in-loop
        await createDraft({
          platform: item.platform,
          title: item.title.slice(0, 120),
          status: 'drafted',
          tags: item.tags,
          language: 'English',
          hook: item.hook,
          content_payload: item.payload,
        });
        saved++;
      }
      addToast(`Saved ${saved} items to Drafts!`, 'success');
    } catch (err) {
      addToast(`Saved ${saved}/${items.length} — ${err.message}`, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Button size="sm" variant="primary" icon={Save} loading={busy} onClick={saveAll}>
      Save All to Drafts
    </Button>
  );
}
