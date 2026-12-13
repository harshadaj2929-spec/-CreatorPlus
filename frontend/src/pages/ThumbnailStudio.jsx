import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  generateYouTubeThumbnail,
  getThumbnailConfig,
  updateThumbnailHeadline,
} from '../api/apiClient';
import { downloadImage, mediaUrl, slugify } from '../utils/download';
import { useToast } from '../context/ToastContext';
import Card from '../components/ui/Card';
import Button from '../components/ui/Button';
import {
  AlertTriangle,
  Download,
  Image as ImageIcon,
  Loader2,
  RefreshCw,
  Sparkles,
  Type,
  Wand2,
} from 'lucide-react';

export default function ThumbnailStudio() {
  const [searchParams] = useSearchParams();
  const { addToast } = useToast();

  const [title, setTitle] = useState(
    searchParams.get('title') || searchParams.get('topic') || searchParams.get('prompt') || ''
  );
  const [description, setDescription] = useState(searchParams.get('description') || '');
  const [customHeadline, setCustomHeadline] = useState('');

  const [config, setConfig] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [updatingText, setUpdatingText] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [result, setResult] = useState(null);
  const [headlineEdit, setHeadlineEdit] = useState('');

  useEffect(() => {
    getThumbnailConfig()
      .then(setConfig)
      .catch(() => setConfig(null));
  }, []);

  const runGenerate = async () => {
    if (!title.trim()) {
      addToast('Enter your YouTube video title first', 'error');
      return;
    }
    setGenerating(true);
    try {
      const res = await generateYouTubeThumbnail({
        title: title.trim(),
        description: description.trim(),
        headline: customHeadline.trim() || undefined,
      });
      setResult(res);
      setHeadlineEdit(res.headline || '');
      addToast('Thumbnail generated', 'success');
    } catch (err) {
      addToast(`Generation failed: ${err.message}`, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerate = (e) => {
    if (e) e.preventDefault();
    runGenerate();
  };

  const handleApplyHeadline = async () => {
    if (!result?.base_image_url) {
      addToast('Generate a thumbnail before editing the headline', 'error');
      return;
    }
    if (!headlineEdit.trim()) {
      addToast('Headline cannot be empty', 'error');
      return;
    }
    setUpdatingText(true);
    try {
      const res = await updateThumbnailHeadline({
        image_url: result.base_image_url,
        headline: headlineEdit.trim(),
      });
      setResult((prev) => ({ ...prev, image_url: res.image_url, headline: res.headline }));
      addToast('Headline updated', 'success');
    } catch (err) {
      addToast(`Text update failed: ${err.message}`, 'error');
    } finally {
      setUpdatingText(false);
    }
  };

  const handleDownload = async () => {
    if (!result?.image_url) return;
    setDownloading(true);
    const ok = await downloadImage(
      result.image_url,
      `youtube-thumbnail_${slugify(title, 'thumbnail')}.png`
    );
    setDownloading(false);
    if (!ok) addToast('Download blocked — opening image in new tab instead', 'info');
  };

  const analysis = result?.analysis || {};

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
          Paste your video title and description — Gemini understands the content,
          Cloudflare renders one relevant background, and Pillow adds crisp headline text.
        </p>
      </div>

      {config && !config.configured && (
        <Card variant="tintedPeach" className="p-4 flex items-start space-x-3">
          <AlertTriangle className="w-5 h-5 text-orange-500 shrink-0 mt-0.5" />
          <div className="text-xs text-[#1F2430] dark:text-slate-200">
            <span className="font-bold">Cloudflare Workers AI is not configured.</span>{' '}
            Set <code>CLOUDFLARE_ACCOUNT_ID</code> and <code>CLOUDFLARE_API_TOKEN</code>{' '}
            in Render environment variables to enable image generation.
          </div>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Controls */}
        <Card className="lg:col-span-4 p-6 space-y-5">
          <h2 className="text-base font-bold text-[#1F2430] dark:text-white flex items-center space-x-2">
            <ImageIcon className="w-4 h-4 text-[#5B5BD6]" />
            <span>Video Brief</span>
          </h2>

          <form onSubmit={handleGenerate} className="space-y-4">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Video title <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                maxLength={200}
                placeholder="e.g. I Tried AI for 30 Days — Here's What Happened"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                Description / script <span className="normal-case font-medium">(recommended)</span>
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={7}
                placeholder="Paste your YouTube description, script, or key points. More context = more relevant thumbnail."
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6] resize-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5 flex items-center space-x-1">
                <Type className="w-3.5 h-3.5 text-[#5B5BD6]" />
                <span>Custom headline <span className="normal-case font-medium">(optional)</span></span>
              </label>
              <input
                type="text"
                value={customHeadline}
                onChange={(e) => setCustomHeadline(e.target.value)}
                maxLength={90}
                placeholder="Leave blank to let AI write it"
                className="w-full bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]"
              />
            </div>

            <Button
              type="submit"
              loading={generating}
              variant="primary"
              size="lg"
              className="w-full"
              icon={Sparkles}
            >
              {generating ? 'Generating…' : 'Generate Thumbnail'}
            </Button>
            <p className="text-[11px] text-[#858D9D] dark:text-[#64748B] text-center">
              Generates exactly one 1280×720 thumbnail per request.
            </p>
          </form>
        </Card>

        {/* Results */}
        <div className="lg:col-span-8 space-y-5">
          {generating && (
            <Card className="p-10 text-center">
              <Loader2 className="w-8 h-8 text-[#5B5BD6] animate-spin mx-auto mb-3" />
              <p className="text-sm font-semibold text-[#5B6475] dark:text-[#94A3B8]">
                Analysing your content and rendering one thumbnail…
              </p>
              <p className="text-xs text-[#858D9D] mt-1">
                Gemini Flash → Cloudflare FLUX.1-schnell → Pillow text overlay
              </p>
            </Card>
          )}

          {!generating && !result && (
            <Card className="p-10 text-center">
              <ImageIcon className="w-10 h-10 text-[#C9C4B8] dark:text-[#3A4358] mx-auto mb-3" />
              <p className="text-sm font-semibold text-[#5B6475] dark:text-[#94A3B8]">
                Your AI thumbnail will appear here
              </p>
              <p className="text-xs text-[#858D9D] mt-1">
                The image is generated from your actual video content — not a random template.
              </p>
            </Card>
          )}

          {result && !generating && (
            <>
              <Card className="overflow-hidden">
                <div className="relative aspect-video bg-[#FAF9F6] dark:bg-[#131825]">
                  <img
                    src={mediaUrl(result.image_url)}
                    alt="Generated YouTube thumbnail"
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute top-2 left-2 text-[10px] font-bold px-2 py-0.5 rounded-full bg-black/60 text-white">
                    1280×720
                  </div>
                </div>
                <div className="p-4 space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <Button
                      variant="secondary"
                      icon={RefreshCw}
                      onClick={runGenerate}
                      loading={generating}
                    >
                      Regenerate
                    </Button>
                    <Button
                      variant="primary"
                      icon={Download}
                      onClick={handleDownload}
                      loading={downloading}
                    >
                      Download PNG
                    </Button>
                    <div className="text-[11px] text-[#858D9D] dark:text-[#64748B] flex items-center justify-end">
                      {result.provider} · {result.model}
                    </div>
                  </div>

                  <div className="border-t border-[#E8E6DF] dark:border-[#232B3E] pt-4">
                    <label className="block text-xs font-bold uppercase tracking-wider text-[#5B6475] dark:text-[#94A3B8] mb-1.5">
                      Edit headline
                    </label>
                    <div className="flex items-center space-x-2">
                      <input
                        type="text"
                        value={headlineEdit}
                        onChange={(e) => setHeadlineEdit(e.target.value)}
                        maxLength={90}
                        className="flex-1 bg-[#FAF9F6] dark:bg-[#131825] border border-[#E8E6DF] dark:border-[#232B3E] rounded-xl px-3.5 py-2.5 text-xs text-[#1F2430] dark:text-white focus:outline-none focus:border-[#5B5BD6]"
                      />
                      <Button
                        variant="teal"
                        icon={updatingText ? Loader2 : Wand2}
                        onClick={handleApplyHeadline}
                        loading={updatingText}
                      >
                        Apply
                      </Button>
                    </div>
                  </div>
                </div>
              </Card>

              {(analysis.topic || analysis.visual_concept) && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {analysis.topic && (
                    <Card variant="tintedIndigo" className="p-4">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#5B5BD6] dark:text-brand-300 mb-1">
                        Topic
                      </div>
                      <p className="text-xs text-[#1F2430] dark:text-slate-200">{analysis.topic}</p>
                    </Card>
                  )}
                  {analysis.audience && (
                    <Card variant="tintedTeal" className="p-4">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#0D9488] dark:text-teal-300 mb-1">
                        Audience
                      </div>
                      <p className="text-xs text-[#1F2430] dark:text-slate-200">{analysis.audience}</p>
                    </Card>
                  )}
                  {analysis.visual_concept && (
                    <Card className="p-4 sm:col-span-2">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-[#858D9D] mb-1">
                        Visual concept
                      </div>
                      <p className="text-xs text-[#1F2430] dark:text-slate-200 leading-relaxed">
                        {analysis.visual_concept}
                      </p>
                    </Card>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
