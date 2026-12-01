# CreatorPulse AI — Demo Script (3 minutes) + Viva Q&A

**Links**
- Frontend: https://creator-plus-beige.vercel.app
- Backend API docs: https://creatorpulse-ai-backend.onrender.com/docs

## 3-minute demo flow

1. **Hook (0:00–0:20)** — "Creating a week of content normally takes hours
   across five different tools. Watch one prompt do it." Open the dashboard.
2. **Agentic pipeline (0:20–1:10)** — Go to **AI Studio**, enter a topic
   (e.g. "AI tools every creator needs"), pick YouTube, hit **Run Pipeline**.
   Point out the live agent chips lighting up (Research → Strategy → Writer →
   Critic → SEO → Visual → Repurpose → Publish) and results streaming in.
   Finish with **Save to Drafts**.
3. **Creator Toolkit (1:10–1:50)** — Open **Creator Toolkit → Repurpose
   Engine**, paste a paragraph of script, generate. Show the organised tabs:
   3 Instagram Reel scripts, 2 LinkedIn posts, 5 X posts, 5 hooks, captions
   with hashtags, thumbnail text ideas. Mention copy / Save to Drafts /
   Add to Calendar on every card.
4. **Media studios (1:50–2:20)** — **Thumbnails**: type a prompt, generate 2
   variations, regenerate one, download. **Image Studio**: switch platform to
   Instagram Story — show platform-correct dimensions and honest per-image
   loading/error states.
5. **Calendar (2:20–2:50)** — **Calendar & Drafts → Calendar view**: show the
   month grid, drag a scheduled draft to another day (date updates via API),
   toggle Board/List views.
6. **Close (2:50–3:00)** — "Eight agents, four AI tools, verified images, one
   calendar — all running on free-tier infrastructure."

## Viva questions & short answers

**Q1. What makes this "agentic"?**
A: A central orchestrator runs eight specialised agents in sequence over
SSE; each agent has one responsibility and passes structured output forward —
research feeds strategy feeds writing, etc.

**Q2. How do you guarantee usable LLM output?**
A: Every agent/tool uses Pydantic response models; malformed JSON triggers one
automatic retry, and the UI badges mock fallback honestly.

**Q3. What happens if the primary LLM provider fails?**
A: Automatic fallback chain Groq → Gemini → mock; `get_last_provider()` tracks
which provider actually answered so the UI can badge it.

**Q4. How are generated images verified?**
A: The backend downloads real bytes and validates HTTP status, content-type,
magic bytes and minimum size before storing — error pages can never be shown
as "generated" images.

**Q5. Why cap image generation at 2 per request?**
A: Free-tier providers rate-limit aggressively; sequential requests with
delays and a provider fallback chain (Pollinations → HF → Picsum → labeled
placeholder) keep success rates high without tripping quotas.

**Q6. Where is data stored?**
A: Supabase Postgres when configured (drafts, projects, brand profiles);
otherwise local JSON files — the app degrades gracefully either way.

**Q7. How is the frontend kept responsive during long generations?**
A: SSE streaming for the agent pipeline, per-variant async image generation,
and a client-side retry for Render free-tier cold starts.

**Q8. What are the main limitations?**
A: Free-tier quotas (occasional image placeholders), ephemeral JSON storage
without Supabase, and cold-start latency on free hosting.

**Q9. What would you add next?**
A: Direct publishing APIs (YouTube/LinkedIn/Meta), analytics feedback into
the Critic agent, A/B hook testing, and team workspaces.

**Q10. How does the Content Planner work?**
A: It calls the same structured-call pipeline as the other toolkit tools �
a prompt template builds a Pydantic-validated JSON calendar (date, platform,
content type, title, idea, hook, caption, hashtags), capped at 28 items and
spread across platforms/days. Results save straight into drafts via the
existing drafts API.

**Q11. Why is image generation disabled by default?**
A: Free image APIs (Pollinations anonymous tier) are aggressively rate-limited
from cloud hosting IPs, so live demos mostly produced placeholders. The code
remains behind `VITE_ENABLE_IMAGES`/`ENABLE_IMAGES` flags and can be
re-enabled with provider keys.

**Q12. How is security handled?**
A: API keys live only in environment variables (never committed), CORS is
restricted to configured origins, per-IP rate limiting is enforced, and
`.env` is git-ignored.
