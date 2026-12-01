import React, { useState } from 'react';
import { useSearchParams, useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useAgentStream } from '../hooks/useAgentStream';
import { createDraft } from '../api/apiClient';
import { useToast } from '../context/ToastContext';
const IMAGES_ENABLED = import.meta.env.VITE_ENABLE_IMAGES === 'true';
import { downloadImage, mediaUrl, slugify } from '../utils/download';
import PlatformBadge from '../components/PlatformBadge';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import {
  Sparkles,
  Search,
  Compass,
  PenTool,
  BadgeCheck,
  TrendingUp,
  Image as ImageIcon,
  RefreshCcw,
  Rocket,
  Play,
  Square,
  Save,
  Calendar as CalendarIcon,
  Download,
  FileJson,
  Languages,
  Gauge,
  CheckCircle2,
  XCircle,
  Loader2,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

const AGENT_ORDER = [
  { id: 'research', label: 'Research', icon: Search, desc: 'Real trend data (Tavily, YouTube, HN)' },
  { id: 'strategy', label: 'Strategy', icon: Compass, desc: 'Angles, hooks & 7-day calendar' },
  { id: 'writer', label: 'Writer', icon: PenTool, desc: 'Scripts, captions & threads' },
  { id: 'critic', label: 'Critic', icon: BadgeCheck, desc: 'Quality scoring & revision loop' },
  { id: 'seo', label: 'SEO', icon: TrendingUp, desc: 'Keywords, tags & meta' },
  { id: 'visual', label: 'Visual', icon: ImageIcon, desc: 'Image prompts → real images' },
  { id: 'repurpose', label: 'Repurpose', icon: RefreshCcw, desc: 'All-platform formats' },
  { id: 'publish', label: 'Publish Prep', icon: Rocket, desc: 'Checklist & schedule' },
];

const PLATFORMS = ['youtube', 'instagram', 'twitter', 'linkedin'];
const LANGUAGES = ['English', 'Hindi', 'Marathi'];
const STYLES = ['bold', 'minimal', 'cinematic', 'cartoon'];

function AgentChip({ agent, state, isCurrent }) {
  const Icon = agent.icon;
  const status = state?.status || 'pending';
  const done = status === 'done';
  const running = status === 'running' || status === 'revising' || isCurrent;
  const errored = status === 'error';

  return (
    <div
      className={`flex items-center space-x-2.5 px-3 py-2 rounded-xl border transition-all ${
        done
          ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-900/50'
          : running
          ? 'bg-brand-50 dark:bg-brand-950/40 border-[#5B5BD6] shadow-soft'
          : errored
          ? 'bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-900/50'
          : 'bg-[#FAF9F6] dark:bg-[#131825] border-[#E8E6DF] dark:border-[#232B3E] opacity-60'
      }`}
    >
      <div
        className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${
          done
            ? 'bg-emerald-100 dark:bg-emerald-900/50 text-emerald-600 dark:text-emerald-400'
            : running
            ? 'bg-[#5B5BD6] text-white'
            : errored
            ? 'bg-red-100 dark:bg-red-900/50 text-red-500'
            : 'bg-slate-200 dark:bg-slate-800 text-slate-400'
        }`}
      >
        {running ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Icon className="w-3.5 h-3.5" />}
      </div>
      <div className="min-w-0">
        <div className="text-xs font-bold text-[#1F2430] dark:text-white flex items-center space-x-1">
          <span>{agent.label}</span>
          {done && <CheckCircle2 className="w-3 h-3 text-emerald-500" />}
          {errored && <XCircle className="w-3 h-3 text-red-500" />}
        </div>
        <div className="text-[10px] text-[#858D9D] truncate">{agent.desc}</div>
      </div>
    </div>
  );
}

function Collapsible({ title, icon: Icon, children, defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <Card className="overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-5 py-3.5 text-left"
      >
        <span className="text-xs font-bold uppercase tracking-wider text-[#1F2430] dark:text-white flex items-center space-x-2">
          {Icon && <Icon className="w-4 h-4 text-[#5B5BD6]" />}
          <span>{title}</span>
        </span>
        {open ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <div className="px-5 pb-5">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
  );
}

export default function AgentStudio() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const { startRun, cancelRun, agentStates, currentAgent, isRunning, runComplete, runError } =
    useAgentStream();

  const [niche, setNiche] = useState(searchParams.get('topic') || '');
  const [platform, setPlatform] = useState(
    searchParams.get('platform') || 'youtube'
  );
  const [language, setLanguage] = useState('English');
  const [stylePreset, setStylePreset] = useState('bold');
  const [threshold, setThreshold] = useState(65);
  const [brief, setBrief] = useState('');
  const [activeRepurpose, setActiveRepurpose] = useState('youtube');
  const [imgDownloading, setImgDownloading] = useState(null);
  const [savingDraft, setSavingDraft] = useState(false);

  const results = runComplete?.results || {};

  const handleRun = () => {
    if (!niche.trim()) {
      addToast('Enter a niche or topic first', 'error');
      return;
    }
    startRun({
      niche: niche.trim(),
      platform,
      language,
      brief: brief.trim(),
      style_preset: stylePreset,
      threshold,
    });
  };

  const saveToDrafts = async (status = 'drafted', scheduledDate = null) => {
    if (!runComplete || savingDraft) return;
    setSavingDraft(true);
    try {
      const title =
        writer.titles?.[0] ||
        writer.hook?.slice(0, 60) ||
        niche ||
        'Untitled draft';
      await createDraft({
        platform,
        title,
        status,
        scheduled_date: scheduledDate,
        tags: writer.hashtags?.length
          ? writer.hashtags.slice(0, 5)
          : [niche.toLowerCase().replace(/\s+/g, '')],
        language,
        hook: writer.hook || null,
        content_payload: results,
      });
      addToast(
        status === 'scheduled'
          ? `Added to Content Calendar for ${scheduledDate}`
          : 'Saved to Drafts!',
        'success'
      );
      navigate('/drafts');
    } catch (err) {
      addToast(`Save failed: ${err.message}`, 'error');
    } finally {
      setSavingDraft(false);
    }
  };

  const addToCalendar = () => {
    const d = new Date();
    d.setDate(d.getDate() + 3);
    saveToDrafts('scheduled', d.toISOString().slice(0, 10));
  };

  const exportPack = () => {
    const blob = new Blob([JSON.stringify(runComplete, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `creatorpulse-pack-${slugify(niche, 'content')}.json`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Content pack exported as JSON', 'success');
  };

  const handleImageDownload = async (url, label) => {
    setImgDownloading(label);
    await downloadImage(url, `${slugify(niche, 'creator')}-${label}.png`);
    setImgDownloading(null);
  };

  const writer = results.writer || {};
  const critic = results.critic || {};
  const visual = results.visual || {};
  const repurpose = results.repurpose || {};
  const seo = results.seo || {};
  const publish = results.publish || {};
  const research = results.research || {};

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#1F2430] dark:text-white flex items-center space-x-2.5">
            <span>AI Studio</span>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-700 border border-brand-200 dark:bg-brand-950/50 dark:text-brand-300 dark:border-brand-900/50">
              Agentic Pipeline
            </span>
          </h1>
          <p className="text-sm text-[#5B6475] dark:text-[#94A3B8] mt-1">
            Eight specialised agents research, strategise, write, review, optimise
            and prepare your content — streaming live.
          </p>
        </div>
        {runComplete && (
          <div className="flex items-center space-x-2">
            <Button
              variant="teal"
              size="sm"
              icon={Save}
              loading={savingDraft}
              onClick={() => saveToDrafts('drafted')}
            >
              Save to Drafts
            </Button>
            <Button
              variant="secondary"
              size="sm"
              icon={CalendarIcon}
              loading={savingDraft}
              onClick={addToCalendar}
            >
              Add to Calendar
            </Button>
            <Button variant="secondary" size="sm" icon={FileJson} onClick={exportPack}>
              Export Pack
            </Button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Brief form */}
        <Card className="lg:col-span-4 p-6 space-y-5">
          <h2 className="text-base font-bold text-[#1F2430] dark:text-white flex items-center space-x-2">
            <Sparkles className="w-4 h-4 text-[#5B5BD6]" />
            <span>Content Brief</span>
          </h2>

          <div className="space-y-4">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Niche / Topic
              </label>
              <input
                type="text"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                placeholder="e.g. AI tools for creators, personal finance…"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-2">
                Primary Platform
              </label>
              <div className="grid grid-cols-2 gap-2">
                {PLATFORMS.map((p) => (
                  <button
                    type="button"
                    key={p}
                    onClick={() => setPlatform(p)}
                    className={`py-2.5 px-2 rounded-xl text-xs font-semibold transition border ${
                      platform === p
                        ? 'bg-white dark:bg-[#1E2638] text-[#5B5BD6] dark:text-brand-300 border-[#5B5BD6] shadow-soft'
                        : 'bg-[#FAF9F6] dark:bg-[#131825] border-[#E8E6DF] dark:border-[#232B3E] text-[#5B6475] dark:text-[#94A3B8] hover:border-slate-300'
                    }`}
                  >
                    <PlatformBadge platform={p} size="sm" showName={true} />
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5 flex items-center space-x-1">
                <Languages className="w-3.5 h-3.5 text-[#5B5BD6]" />
                <span>Language</span>
              </label>
              <div className="grid grid-cols-3 gap-2">
                {LANGUAGES.map((l) => (
                  <button
                    type="button"
                    key={l}
                    onClick={() => setLanguage(l)}
                    className={`py-2 text-xs rounded-xl font-semibold transition border ${
                      language === l
                        ? 'bg-brand-50 dark:bg-brand-950/60 text-[#5B5BD6] dark:text-brand-300 border-[#5B5BD6]'
                        : 'bg-[#FAF9F6] dark:bg-[#131825] border-[#E8E6DF] dark:border-[#232B3E] text-[#5B6475] dark:text-[#94A3B8] hover:border-slate-300'
                    }`}
                  >
                    {l === 'English' ? 'English' : l === 'Hindi' ? 'हिंदी' : 'मराठी'}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Visual Style
              </label>
              <div className="grid grid-cols-4 gap-1.5">
                {STYLES.map((s) => (
                  <button
                    type="button"
                    key={s}
                    onClick={() => setStylePreset(s)}
                    className={`py-1.5 px-1 rounded-lg text-[10px] font-semibold capitalize transition border ${
                      stylePreset === s
                        ? 'bg-brand-50 dark:bg-brand-950/60 text-[#5B5BD6] dark:text-brand-300 border-[#5B5BD6]'
                        : 'bg-[#FAF9F6] dark:bg-[#131825] border-[#E8E6DF] dark:border-[#232B3E] text-[#5B6475] dark:text-[#94A3B8] hover:border-slate-300'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5 flex items-center space-x-1">
                <Gauge className="w-3.5 h-3.5 text-[#5B5BD6]" />
                <span>Quality Threshold: {threshold}</span>
              </label>
              <input
                type="range"
                min={40}
                max={95}
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                className="w-full accent-[#5B5BD6]"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Extra Brief (optional)
              </label>
              <textarea
                value={brief}
                onChange={(e) => setBrief(e.target.value)}
                rows={3}
                maxLength={2000}
                placeholder="Angle, audience, CTA, anything specific…"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6] resize-none"
              />
            </div>

            {!isRunning ? (
              <Button
                variant="primary"
                size="lg"
                className="w-full"
                icon={Play}
                onClick={handleRun}
              >
                Run Agent Pipeline
              </Button>
            ) : (
              <Button
                variant="secondary"
                size="lg"
                className="w-full"
                icon={Square}
                onClick={cancelRun}
              >
                Cancel Run
              </Button>
            )}
          </div>
        </Card>

        {/* Pipeline + results */}
        <div className="lg:col-span-8 space-y-6">
          {/* Agent progress */}
          <Card className="p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-3">
              {isRunning ? 'Agents working…' : runComplete ? 'Pipeline complete' : 'Pipeline idle'}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {AGENT_ORDER.map((a) => (
                <AgentChip
                  key={a.id}
                  agent={a}
                  state={agentStates[a.id]}
                  isCurrent={currentAgent === a.id}
                />
              ))}
            </div>
            {runError && (
              <div className="mt-3 p-3 rounded-xl bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900/50 text-xs text-red-600 dark:text-red-400">
                {runError}
              </div>
            )}
            {runComplete && (
              <div className="mt-3 flex items-center justify-between text-[11px] text-[#858D9D]">
                <span>
                  {runComplete.total_llm_calls} LLM calls · ~{runComplete.total_tokens} tokens · provider: {runComplete.provider}
                </span>
                <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                  Project saved to Content Library
                </span>
              </div>
            )}
          </Card>

          {/* Results */}
          {runComplete && (
            <div className="space-y-5">
              {/* Research summary */}
              {research.trending_topics?.length > 0 && (
                <Collapsible title="Research Agent — Trends Found" icon={Search}>
                  <div className="flex flex-wrap gap-1.5">
                    {research.trending_topics.map((t, i) => (
                      <span key={i} className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-[#1E2638] text-[#5B6475] dark:text-[#94A3B8] font-medium">
                        {t}
                      </span>
                    ))}
                  </div>
                  {research.recommended_angles?.length > 0 && (
                    <div className="mt-3">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1">Recommended Angles</div>
                      <ul className="text-xs text-[#5B6475] dark:text-[#94A3B8] space-y-1 list-disc list-inside">
                        {research.recommended_angles.map((a, i) => <li key={i}>{a}</li>)}
                      </ul>
                    </div>
                  )}
                </Collapsible>
              )}

              {/* Writer output */}
              {writer.titles?.length > 0 && (
                <Collapsible title="Writer Agent — Content Draft" icon={PenTool}>
                  <div className="space-y-3">
                    <div>
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1.5">Titles</div>
                      {writer.titles.map((t, i) => (
                        <div key={i} className="text-xs font-medium text-[#1F2430] dark:text-slate-200 py-1.5 px-3 rounded-lg bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] mb-1.5">
                          {t}
                        </div>
                      ))}
                    </div>
                    {writer.hook && (
                      <div className="p-3 rounded-xl bg-brand-50 dark:bg-brand-950/40 border border-brand-200 dark:border-brand-900/50">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#5B5BD6] dark:text-brand-300 mb-1">Hook</div>
                        <p className="text-xs italic text-[#1F2430] dark:text-slate-200">"{writer.hook}"</p>
                      </div>
                    )}
                    {writer.script_body && (
                      <div>
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1.5">Script Body</div>
                        <pre className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap font-sans leading-relaxed p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] max-h-64 overflow-y-auto">
                          {writer.script_body}
                        </pre>
                      </div>
                    )}
                    {writer.hashtags?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {writer.hashtags.map((h, i) => (
                          <span key={i} className="text-[11px] text-[#5B5BD6] dark:text-brand-300 font-medium">{h}</span>
                        ))}
                      </div>
                    )}
                  </div>
                </Collapsible>
              )}

              {/* Critic score */}
              {critic.overall_score != null && (
                <Collapsible title={`Critic Agent — Quality Score: ${critic.overall_score}/100`} icon={BadgeCheck}>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-3">
                    {[
                      ['Hook', critic.hook_score],
                      ['Clarity', critic.clarity_score],
                      ['Brand Fit', critic.brand_fit_score],
                      ['Platform Fit', critic.platform_fit_score],
                    ].map(([label, val]) => (
                      <div key={label} className="p-2.5 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] text-center">
                        <div className="text-lg font-extrabold text-[#1F2430] dark:text-white">{val ?? '—'}</div>
                        <div className="text-[10px] text-[#858D9D]">{label}</div>
                      </div>
                    ))}
                  </div>
                  {critic.feedback && <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] mb-2">{critic.feedback}</p>}
                  {critic.suggestions?.length > 0 && (
                    <ul className="text-xs text-[#5B6475] dark:text-[#94A3B8] space-y-1 list-disc list-inside">
                      {critic.suggestions.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  )}
                </Collapsible>
              )}

              {/* SEO */}
              {seo.primary_keywords?.length > 0 && (
                <Collapsible title="SEO Agent — Search Optimisation" icon={TrendingUp}>
                  <div className="space-y-3">
                    <div>
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1.5">Primary Keywords</div>
                      <div className="flex flex-wrap gap-1.5">
                        {seo.primary_keywords.map((k, i) => (
                          <span key={i} className="text-[11px] px-2.5 py-1 rounded-full bg-brand-50 dark:bg-brand-950/50 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800 font-medium">{k}</span>
                        ))}
                      </div>
                    </div>
                    {seo.meta_description && (
                      <div className="p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E]">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1">Meta Description</div>
                        <p className="text-xs text-[#5B6475] dark:text-[#94A3B8]">{seo.meta_description}</p>
                      </div>
                    )}
                    {seo.tags?.length > 0 && (
                      <div className="text-[11px] text-[#858D9D]">
                        Tags: {seo.tags.join(', ')}
                      </div>
                    )}
                  </div>
                </Collapsible>
              )}

              {/* Visual assets */}
              {IMAGES_ENABLED && (visual.thumbnail?.url || visual.post_image?.url) && (
                <Collapsible title="Visual Agent — Generated Images" icon={ImageIcon}>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {[
                      { label: 'YouTube Thumbnail', data: visual.thumbnail, w: 1280, h: 720 },
                      { label: 'Post Image', data: visual.post_image, w: 1080, h: 1080 },
                    ].filter((x) => x.data?.url).map((item) => (
                      <div key={item.label} className="space-y-2">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D]">{item.label}</div>
                        <Card className="overflow-hidden">
                          <img src={mediaUrl(item.data.url)} alt={item.label} className="w-full object-cover" style={{ aspectRatio: `${item.w}/${item.h}` }} />
                        </Card>
                        <div className="flex items-center space-x-1.5">
                          <Button
                            size="sm"
                            variant="primary"
                            icon={Download}
                            loading={imgDownloading === item.label}
                            onClick={() => handleImageDownload(item.data.url, slugify(item.label, 'image'))}
                            className="flex-1"
                          >
                            Download
                          </Button>
                          <Link
                            to={`/thumbnails?prompt=${encodeURIComponent(item.data.prompt || niche)}`}
                            className="text-[11px] font-semibold text-[#5B5BD6] hover:underline px-2"
                          >
                            Variations →
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                  {visual.carousel_slides?.length > 0 && (
                    <div className="mt-4">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-2">Carousel Slides</div>
                      <div className="grid grid-cols-3 gap-2">
                        {visual.carousel_slides.filter((s) => s.url).map((s, i) => (
                          <a key={i} href={mediaUrl(s.url)} target="_blank" rel="noreferrer" title={s.prompt}>
                            <img src={mediaUrl(s.url)} alt={`Slide ${i + 1}`} className="w-full aspect-square object-cover rounded-xl border border-[#E8E6DF] dark:border-[#232B3E]" loading="lazy" />
                          </a>
                        ))}
                      </div>
                    </div>
                  )}
                </Collapsible>
              )}

              {/* Repurpose */}
              {Object.keys(repurpose).length > 0 && (
                <Collapsible title="Repurpose Agent — Multi-Platform Pack" icon={RefreshCcw}>
                  <div className="flex space-x-1.5 mb-3 overflow-x-auto">
                    {Object.keys(repurpose).map((plat) => (
                      <button
                        key={plat}
                        onClick={() => setActiveRepurpose(plat)}
                        className={`px-3 py-1.5 rounded-lg text-[11px] font-bold capitalize transition ${
                          activeRepurpose === plat
                            ? 'bg-[#5B5BD6] text-white'
                            : 'bg-[#FAF9F6] dark:bg-[#131825] text-[#5B6475] dark:text-[#94A3B8] border border-[#E8E6DF] dark:border-[#232B3E]'
                        }`}
                      >
                        {plat}
                      </button>
                    ))}
                  </div>
                  {repurpose[activeRepurpose] && (
                    <div className="space-y-2">
                      {repurpose[activeRepurpose].title && (
                        <div className="text-xs font-bold text-[#1F2430] dark:text-white">{repurpose[activeRepurpose].title}</div>
                      )}
                      {repurpose[activeRepurpose].body && (
                        <pre className="text-xs text-[#5B6475] dark:text-[#94A3B8] whitespace-pre-wrap font-sans leading-relaxed p-3 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] max-h-56 overflow-y-auto">
                          {repurpose[activeRepurpose].body}
                        </pre>
                      )}
                      {repurpose[activeRepurpose].hashtags?.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {repurpose[activeRepurpose].hashtags.map((h, i) => (
                            <span key={i} className="text-[11px] text-[#5B5BD6] dark:text-brand-300">{h}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </Collapsible>
              )}

              {/* Publish prep */}
              {publish.checklist?.length > 0 && (
                <Collapsible title={`Publish Prep — Readiness ${publish.final_score_readiness ?? '—'}/100`} icon={Rocket}>
                  <div className="space-y-4">
                    <div>
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1.5">Pre-Flight Checklist</div>
                      <div className="space-y-1.5">
                        {publish.checklist.map((c, i) => (
                          <div key={i} className="flex items-start space-x-2 text-xs text-[#5B6475] dark:text-[#94A3B8]">
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 mt-0.5 shrink-0" />
                            <span>{c}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    {publish.schedule?.length > 0 && (
                      <div>
                        <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1.5">Recommended Schedule</div>
                        <div className="space-y-1.5">
                          {publish.schedule.map((s, i) => (
                            <div key={i} className="flex items-center justify-between p-2.5 rounded-xl bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] text-xs">
                              <span className="font-semibold text-[#1F2430] dark:text-white capitalize">{s.platform}</span>
                              <span className="text-[#858D9D]">Day +{s.day_offset} · {s.best_time_local}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </Collapsible>
              )}

              {/* Cross-links to media studios */}
              {IMAGES_ENABLED && (
              <Card variant="tintedTeal" className="p-5">
                <div className="text-xs font-bold uppercase tracking-wider text-[#0D9488] dark:text-teal-300 mb-2 flex items-center space-x-2">
                  <ImageIcon className="w-4 h-4" />
                  <span>Need more visuals?</span>
                </div>
                <p className="text-xs text-[#5B6475] dark:text-[#94A3B8] mb-3">
                  Generate extra thumbnails or platform-specific post images from your content.
                </p>
                <div className="flex flex-wrap gap-2">
                  <Link
                    to={`/thumbnails?prompt=${encodeURIComponent(writer.titles?.[0] || niche)}`}
                    className="text-xs font-bold px-3.5 py-2 rounded-xl bg-[#5B5BD6] text-white hover:bg-[#4B4AC0] transition inline-flex items-center space-x-1.5"
                  >
                    <ImageIcon className="w-3.5 h-3.5" />
                    <span>Thumbnail Variations</span>
                  </Link>
                  <Link
                    to={`/images?prompt=${encodeURIComponent(writer.titles?.[0] || niche)}&platform=instagram_post`}
                    className="text-xs font-bold px-3.5 py-2 rounded-xl bg-[#14B8A6] text-white hover:bg-[#0D9488] transition inline-flex items-center space-x-1.5"
                  >
                    <ImageIcon className="w-3.5 h-3.5" />
                    <span>Platform Images</span>
                  </Link>
                </div>
              </Card>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
