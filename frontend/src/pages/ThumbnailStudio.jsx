import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import { generateThumbnail } from '../api/apiClient';
import { downloadImage, mediaUrl, slugify } from '../utils/download';
import { useToast } from '../context/ToastContext';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import {
  AlertTriangle,
  Image as ImageIcon,
  Sparkles,
  Download,
  RefreshCw,
  Type,
  Wand2,
  Loader2,
  Copy,
  Check,
} from 'lucide-react';

const STYLES = [
  'bold', 'minimal', 'cinematic', 'cartoon',
  'photorealistic', 'illustration', 'neon', 'vintage',
];

const PRESET_PROMPTS = [
  ' shocked face next to a glowing laptop with code on screen, dark room, dramatic rim lighting',
  'futuristic AI robot assistant waving, neon blue and purple gradient background, 3D render style',
  'massive red arrow pointing at a simple phone mockup showing a viral video, bright studio lighting',
  'split screen before and after: messy desk vs clean minimal workspace, warm tones',
];

export default function ThumbnailStudio() {
  const [searchParams] = useSearchParams();
  const { addToast } = useToast();

  const [prompt, setPrompt] = useState(
    searchParams.get('prompt') || searchParams.get('topic') || ''
  );
  const [textOverlay, setTextOverlay] = useState('');
  const [style, setStyle] = useState('bold');
  const [variations, setVariations] = useState(2);
  const [enhance, setEnhance] = useState(true);

  const [generating, setGenerating] = useState(false);
  const [variants, setVariants] = useState([]);
  const [enhancedPrompt, setEnhancedPrompt] = useState('');
  const [summary, setSummary] = useState(null);
  const [lastRequest, setLastRequest] = useState(null);
  const [downloading, setDownloading] = useState(null);
  const [busyIdx, setBusyIdx] = useState(null);
  const [copiedIdx, setCopiedIdx] = useState(null);

  const runGeneration = async (request) => {
    const res = await generateThumbnail(request);
    const list = res.variants || [];
    setVariants(list);
    setEnhancedPrompt(res.enhanced_prompt || '');
    setSummary(res.summary || null);
    setLastRequest(request);
    const s = res.summary;
    if (s && s.failed > 0) {
      addToast(`${s.succeeded}/${s.total} thumbnails generated — ${s.failed} failed`, 'error');
    } else {
      addToast(`${s?.succeeded ?? list.length} thumbnail variation${(s?.succeeded ?? list.length) !== 1 ? 's' : ''} generated`, 'success');
    }
  };

  const handleGenerate = async (e) => {
    if (e) e.preventDefault();
    if (!prompt.trim()) {
      addToast('Enter a prompt first', 'error');
      return;
    }
    setGenerating(true);
    try {
      await runGeneration({
        prompt: prompt.trim(),
        variations,
        style,
        enhance,
        text_overlay: textOverlay.trim(),
      });
    } catch (err) {
      addToast(`Generation failed: ${err.message}`, 'error');
    } finally {
      setGenerating(false);
    }
  };

  // Regenerate / retry a single variation through a fresh independent request.
  const handleVariantAction = async (variant) => {
    if (!lastRequest) return;
    setBusyIdx(variant.index);
    try {
      const res = await generateThumbnail({ ...lastRequest, variations: 1 });
      const fresh = (res.variants || [])[0];
      if (fresh) {
        setVariants((prev) =>
          prev.map((v) => (v.index === variant.index ? { ...fresh, index: variant.index } : v))
        );
        setSummary((prev) =>
          prev
            ? {
                ...prev,
                succeeded: prev.succeeded + (fresh.status === 'success' ? 1 : 0) - (variant.status === 'success' ? 1 : 0),
                failed: prev.failed + (fresh.status !== 'success' ? 1 : 0) - (variant.status !== 'success' ? 1 : 0),
              }
            : prev
        );
        if (fresh.status === 'success') {
          addToast(`Variation #${variant.index + 1} regenerated`, 'success');
        } else {
          addToast(`Variation #${variant.index + 1} still failing: ${fresh.error || 'provider error'}`, 'error');
        }
      }
    } catch (err) {
      addToast(`Retry failed: ${err.message}`, 'error');
    } finally {
      setBusyIdx(null);
    }
  };

  const handleDownload = async (variant) => {
    if (variant.status !== 'success' || !variant.url) return;
    setDownloading(variant.index);
    const ok = await downloadImage(
      variant.url,
      `thumbnail_${slugify(textOverlay || prompt, 'thumb')}_${variant.index + 1}.png`
    );
    setDownloading(null);
    if (!ok) addToast('Download blocked — opening image in new tab instead', 'info');
  };

  const copyPrompt = (text, idx) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 1500);
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#1F2430] dark:text-white flex items-center space-x-2.5">
          <span>AI Thumbnail Studio</span>
          <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-red-50 text-red-600 border border-red-200 dark:bg-red-950/50 dark:text-red-400 dark:border-red-900/50">
            YouTube
          </span>
        </h1>
        <p className="text-sm text-[#5B6475] dark:text-[#94A3B8] mt-1">
          Prompt-based YouTube thumbnail generation with multiple variations,
          previews, regeneration and download. Powered by Pollinations.ai.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Controls */}
        <Card className="lg:col-span-4 p-6 space-y-5">
          <h2 className="text-base font-bold text-[#1F2430] dark:text-white flex items-center space-x-2">
            <ImageIcon className="w-4 h-4 text-[#5B5BD6]" />
            <span>Thumbnail Brief</span>
          </h2>

          <form onSubmit={handleGenerate} className="space-y-4">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Image Prompt
              </label>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={4}
                placeholder="e.g. shocked creator pointing at a glowing AI dashboard, dark studio, dramatic lighting…"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6] resize-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5 flex items-center space-x-1">
                <Type className="w-3.5 h-3.5 text-[#5B5BD6]" />
                <span>Text Overlay (optional)</span>
              </label>
              <input
                type="text"
                value={textOverlay}
                onChange={(e) => setTextOverlay(e.target.value)}
                maxLength={120}
                placeholder="e.g. 'I Tried AI for 30 Days'"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Style
              </label>
              <div className="grid grid-cols-4 gap-1.5">
                {STYLES.map((s) => (
                  <button
                    type="button"
                    key={s}
                    onClick={() => setStyle(s)}
                    className={`py-1.5 px-1 rounded-lg text-[10px] font-semibold capitalize transition border ${
                      style === s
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
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Variations: <span className="text-[#5B5BD6]">{variations}</span>
              </label>
              <input
                type="range"
                min={1}
                max={2}
                value={variations}
                onChange={(e) => setVariations(Number(e.target.value))}
                className="w-full accent-[#5B5BD6]"
              />
              <div className="flex justify-between text-[10px] text-[#858D9D]">
                <span>1</span><span>2</span>
              </div>
            </div>

            <label className="flex items-center space-x-2 text-xs text-[#5B6475] dark:text-[#94A3B8] cursor-pointer">
              <input
                type="checkbox"
                checked={enhance}
                onChange={(e) => setEnhance(e.target.checked)}
                className="accent-[#5B5BD6]"
              />
              <Wand2 className="w-3.5 h-3.5 text-[#5B5BD6]" />
              <span>AI-enhance prompt (uses your LLM provider)</span>
            </label>

            <Button
              type="submit"
              loading={generating}
              variant="primary"
              size="lg"
              className="w-full"
              icon={Sparkles}
            >
              {generating ? 'Generating…' : 'Generate Thumbnails'}
            </Button>
          </form>

          {/* Prompt presets */}
          <div className="pt-2 border-t border-[#E8E6DF] dark:border-[#232B3E]">
            <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-2">
              Try a preset
            </div>
            <div className="space-y-1.5">
              {PRESET_PROMPTS.map((p, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => setPrompt(p.trim())}
                  className="w-full text-left text-[11px] text-[#5B6475] dark:text-[#94A3B8] p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-[#1E2638] transition line-clamp-2"
                >
                  {p.trim()}
                </button>
              ))}
            </div>
          </div>
        </Card>

        {/* Results */}
        <div className="lg:col-span-8 space-y-5">
          {enhancedPrompt && variants.length > 0 && (
            <Card variant="tintedIndigo" className="p-4">
              <div className="text-[10px] font-bold uppercase tracking-wider text-[#5B5BD6] dark:text-brand-300 mb-1">
                Enhanced Prompt
              </div>
              <p className="text-xs text-[#1F2430] dark:text-slate-200 leading-relaxed">{enhancedPrompt}</p>
            </Card>
          )}

          {summary && variants.length > 0 && (
            <Card
              variant={summary.failed > 0 ? 'tintedPeach' : 'tintedTeal'}
              className="p-4 flex items-center justify-between"
            >
              <div className="flex items-center space-x-2">
                {summary.failed > 0 ? (
                  <AlertTriangle className="w-4 h-4 text-orange-500" />
                ) : (
                  <Check className="w-4 h-4 text-emerald-500" />
                )}
                <span className="text-xs font-semibold text-[#1F2430] dark:text-white">
                  {summary.succeeded} of {summary.total} generated
                  {summary.failed > 0 && ` — ${summary.failed} failed`}
                </span>
              </div>
              {summary.failed > 0 && (
                <Button
                  size="sm"
                  variant="secondary"
                  icon={RefreshCw}
                  disabled={busyIdx !== null}
                  onClick={async () => {
                    for (const v of variants.filter((x) => x.status !== 'success')) {
                      // eslint-disable-next-line no-await-in-loop
                      await handleVariantAction(v);
                    }
                  }}
                >
                  Retry Failed
                </Button>
              )}
            </Card>
          )}

          {variants.length === 0 && !generating && (
            <Card className="p-10 text-center">
              <ImageIcon className="w-10 h-10 text-[#C9C4B8] dark:text-[#3A4358] mx-auto mb-3" />
              <p className="text-sm font-semibold text-[#5B6475] dark:text-[#94A3B8]">
                Your thumbnail variations will appear here
              </p>
              <p className="text-xs text-[#858D9D] mt-1">
                Images are generated at 1280×720 by Pollinations.ai — may take up to a minute on first load.
              </p>
            </Card>
          )}

          {generating && (
            <Card className="p-10 text-center">
              <Loader2 className="w-8 h-8 text-[#5B5BD6] animate-spin mx-auto mb-3" />
              <p className="text-sm font-semibold text-[#5B6475] dark:text-[#94A3B8]">
                Preparing {variations} variation{variations > 1 ? 's' : ''}…
              </p>
            </Card>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
            {variants.map((v) => (
              <motion.div
                key={`${v.index}-${v.seed}`}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3 }}
              >
                <Card className="overflow-hidden">
                  <div className="relative aspect-video bg-[#FAF9F6] dark:bg-[#131825]">
                    {v.status === 'success' && v.url ? (
                      <img
                        src={mediaUrl(v.url)}
                        alt={`Thumbnail variation ${v.index + 1}`}
                        className="w-full h-full object-cover"
                        loading="lazy"
                      />
                    ) : (
                      <div className="w-full h-full flex flex-col items-center justify-center p-4 text-center">
                        {busyIdx === v.index ? (
                          <Loader2 className="w-6 h-6 text-[#5B5BD6] animate-spin mb-2" />
                        ) : (
                          <AlertTriangle className="w-6 h-6 text-orange-400 mb-2" />
                        )}
                        <span className="text-[11px] font-semibold text-[#5B6475] dark:text-[#94A3B8]">
                          {busyIdx === v.index ? 'Generating…' : 'Generation failed'}
                        </span>
                        {v.error && (
                          <span className="text-[10px] text-[#858D9D] mt-1 line-clamp-2" title={v.error}>
                            {v.error}
                          </span>
                        )}
                      </div>
                    )}
                    <div className="absolute top-2 left-2 text-[10px] font-bold px-2 py-0.5 rounded-full bg-black/60 text-white">
                      #{v.index + 1}
                    </div>
                  </div>
                  <div className="p-3 space-y-2">
                    <p className="text-[10px] text-[#858D9D] font-mono truncate" title={v.prompt}>
                      {v.status === 'success' ? `seed ${v.seed} · ${v.width}×${v.height}${v.provider ? ` · ${v.provider}` : ''}` : `seed ${v.seed}`}
                    </p>
                    <div className="flex items-center space-x-1.5">
                      <Button
                        size="sm"
                        variant="primary"
                        icon={Download}
                        onClick={() => handleDownload(v)}
                        disabled={v.status !== 'success' || !v.url}
                        loading={downloading === v.index}
                        className="flex-1"
                      >
                        Download
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        icon={busyIdx === v.index ? Loader2 : RefreshCw}
                        onClick={() => handleVariantAction(v)}
                        disabled={busyIdx !== null}
                        title={v.status === 'success' ? 'Regenerate with a new seed' : 'Retry generation'}
                      >
                        {v.status === 'success' ? 'Regen' : 'Retry'}
                      </Button>
                      {v.prompt && (
                        <Button
                          size="sm"
                          variant="ghost"
                          icon={copiedIdx === v.index ? Check : Copy}
                          onClick={() => copyPrompt(v.prompt, v.index)}
                          title="Copy prompt"
                        />
                      )}
                    </div>
                  </div>
                </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
