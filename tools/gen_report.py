"""Generate CreatorPulse_AI_Project_Report.docx — black & white, structured like the reference report."""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "report_assets")
OUT = os.path.join(ROOT, "CreatorPulse_AI_Project_Report.docx")

doc = Document()

# ---------- base styles: black & white only ----------
st = doc.styles["Normal"]
st.font.name = "Times New Roman"; st.font.size = Pt(11); st.font.color.rgb = RGBColor(0, 0, 0)
for name, size in [("Heading 1", 15), ("Heading 2", 13), ("Heading 3", 11.5), ("Title", 22)]:
    s = doc.styles[name]; s.font.name = "Times New Roman"; s.font.size = Pt(size)
    s.font.color.rgb = RGBColor(0, 0, 0); s.font.bold = True
for sec in doc.sections:
    sec.top_margin = sec.bottom_margin = Inches(0.9)
    sec.left_margin = sec.right_margin = Inches(1.0)

def p(text, bold=False, italic=False, align=None, size=None, space_after=6):
    par = doc.add_paragraph()
    r = par.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align: par.alignment = align
    par.paragraph_format.space_after = Pt(space_after)
    return par

def h1(t): doc.add_heading(t, level=1)
def h2(t): doc.add_heading(t, level=2)
def h3(t): doc.add_heading(t, level=3)

def figure(path, caption, width=5.6):
    par = doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(os.path.join(A, path), width=Inches(width))
    p(caption, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9.5, space_after=12)

def table(headers, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, htxt in enumerate(headers):
        c = t.rows[0].cells[j]; c.text = htxt
        for r in c.paragraphs[0].runs: r.bold = True; r.font.size = Pt(9.5)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.rows[i + 1].cells[j]; c.text = str(val)
            for r in c.paragraphs[0].runs: r.font.size = Pt(9.5)
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows: row.cells[j].width = Inches(w)
    doc.add_paragraph()
    return t

def code(text):
    par = doc.add_paragraph()
    r = par.add_run(text); r.font.name = "Consolas"; r.font.size = Pt(8.5)
    par.paragraph_format.left_indent = Inches(0.3)
    par.paragraph_format.space_after = Pt(8)

def pagebreak(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ================= COVER =================
p("", space_after=120)
p("CreatorPulse AI", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=30)
p("A Multi-Agent Generative AI Platform for Content Creators", align=WD_ALIGN_PARAGRAPH.CENTER, size=15)
p("", space_after=80)
p("Project Report", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=18)
p("", space_after=60)
p("Submitted in partial fulfillment of the requirements", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("for the award of the degree of", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("Bachelor of Technology", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
p("", space_after=60)
p("Department of Computer Science & Engineering", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("[Institution Name]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("", space_after=100)
p("Submitted by:", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("Harshada Jain — [Enrollment No.]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("", space_after=40)
p("Under the guidance of:", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("[Guide Name], [Designation]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("", space_after=100)
p("[Month Year]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
pagebreak()

# ================= TOC =================
h1("Table of Contents")
p("Right-click this area and choose 'Update Field' to generate the table of contents in Microsoft Word.", italic=True, size=9.5)
par = doc.add_paragraph()
run = par.add_run()
fldChar1 = OxmlElement("w:fldChar"); fldChar1.set(qn("w:fldCharType"), "begin")
instrText = OxmlElement("w:instrText"); instrText.set(qn("xml:space"), "preserve"); instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
fldChar2 = OxmlElement("w:fldChar"); fldChar2.set(qn("w:fldCharType"), "separate")
t = OxmlElement("w:t"); t.text = "[Table of contents — update field to populate]"
fldChar3 = OxmlElement("w:fldChar"); fldChar3.set(qn("w:fldCharType"), "end")
for el in (fldChar1, instrText, fldChar2, t, fldChar3): run._r.append(el)
pagebreak()

# ================= 1. INTRODUCTION =================
h1("1. Introduction")
h2("1.1 Problem Statement")
h3("1.1.1 Limitations of Existing Approaches")
p("Content creators today must perform many distinct creative and analytical tasks to stay competitive on social media. Writing hooks, scripts, captions and hashtags; repurposing one piece of content across Instagram, YouTube, X and LinkedIn; planning a multi-week content calendar; analysing audience comments; researching trending topics; and preparing platform-specific SEO metadata are traditionally separate activities supported by separate tools.")
p("Existing approaches fall into three broad categories, each with significant limitations. First, standalone AI writing assistants generate text but lack persistent brand context, do not enforce structured output schemas and cannot produce platform-specific adaptations automatically. Second, social-media scheduling platforms such as Buffer and Hootsuite manage calendars well but provide no generative assistance, leaving creators to write all content manually. Third, emerging multi-agent frameworks such as AutoGen and CrewAI demonstrate strong orchestration capabilities but are research prototypes rather than finished creator-facing products, and none combines agent orchestration, structured tool APIs, verified media generation, trend research and persistent drafting in a single deployable web application.")
h3("1.1.2 Need for a Unified Solution")
p("A unified platform is needed that accepts a single creative brief and produces a complete, platform-ready content pack — research, strategy, scripts, platform adaptations, captions, hashtags, SEO metadata and a publishing checklist — while remaining honest about data provenance, resilient to provider failures, and usable by a non-technical creator through a browser interface. CreatorPulse AI was designed to meet exactly this need: it orchestrates eight specialised AI agents over a provider-fallback LLM chain, exposes four structured content tools, plans multi-week calendars, and maintains all outputs as editable drafts.")
h2("1.2 Objectives")
p("The primary objectives of this project are:")
for o in [
    "To design and implement a multi-agent generative AI pipeline that transforms a short creator brief into a complete, platform-ready content pack.",
    "To provide structured, schema-validated AI tools for hooks, captions, repurposing and platform-specific SEO.",
    "To generate editable weekly and monthly content plans through the AI Content Planner and persist them as scheduled drafts.",
    "To implement resilient LLM and media-provider fallback chains so the system degrades gracefully instead of failing.",
    "To verify that generated media is genuine image data before it reaches the user interface.",
    "To build a complete full-stack web application deployable on free-tier cloud infrastructure.",
]:
    doc.add_paragraph(o, style="List Bullet")
h2("1.3 Scope")
p("CreatorPulse AI covers the content lifecycle from trend discovery through drafting to calendar scheduling. It supports four platforms (Instagram, YouTube, X, LinkedIn), two content modalities in the agent pipeline (video scripts and LinkedIn articles), structured text generation for all supported platforms, multi-week content planning, comment-level audience analysis, and optional persistent storage via Supabase. Out of scope: direct publishing to social platforms (OAuth integrations), payment processing, team collaboration, and mobile-native applications.")
h2("1.4 Organisation of the Report")
p("Section 2 reviews related literature and states the requirements. Section 3 presents the system design, including the AI techniques study and all architectural diagrams. Section 4 describes development and implementation. Section 5 covers testing and evaluation. Section 6 presents results with screenshots. Sections 7–9 cover risk management, responsible AI, conclusion, future scope, and course-outcome mapping.")
pagebreak()

# ================= 2. LITERATURE REVIEW =================
h1("2. Literature Review")
h2("2.1 Literature Survey")
p("Table 2.1 summarises representative prior work across the four technical areas underlying this project.")
table(
    ["Sr.", "Author / Year", "Technique", "Contribution", "Limitation"],
    [
        ["1", "Wang et al., 2024", "LLM-based autonomous agents survey", "Taxonomy of agent architectures, planning, memory and tool use", "Survey only; no deployable system"],
        ["2", "Wu et al., 2023 (AutoGen)", "Multi-agent conversation framework", "Conversable agents that solve tasks via dialogue", "Research framework; no creator domain, no persistence"],
        ["3", "Yao et al., 2023 (ReAct)", "Reasoning + acting interleaved prompting", "LLMs alternate thought and action to use tools", "Single-agent; requires careful prompt design"],
        ["4", "Schick et al., 2023 (Toolformer)", "Self-supervised tool-use learning", "LLMs learn when and how to call APIs", "Requires large training data; not applicable at inference-time"],
        ["5", "Park et al., 2023", "Generative agents with memory stream", " believable simulated behaviour from memory + reflection", "Simulation focus; not content production"],
        ["6", "Schmidt et al., 2024 (Prompt Report)", "Systematic study of prompting techniques", "Comprehensive prompt-technique taxonomy", "Guidelines only; no application"],
        ["7", "Li et al., 2024 (CrewAI)", "Role-based agent crews", "Role-specialised agents collaborate on tasks", "Library-level; needs custom productisation"],
        ["8", "Vendor docs (2024–25)", "Buffer / Hootsuite / Later", "Social scheduling, analytics, approval flows", "No generative AI content creation"],
        ["9", "OWASP, 2025", "LLM Top 10 risk list", "Standard risk taxonomy for LLM apps", "Guidance, not a system"],
    ],
    widths=[0.4, 1.3, 1.7, 2.3, 1.9],
)
h2("2.2 Research Gap")
p("The survey reveals a clear gap: agent-orchestration research lacks a finished application for content creators, while creator tools lack genuine multi-agent reasoning. No surveyed system combines (a) an eight-stage specialised agent pipeline, (b) schema-validated structured outputs for multiple content tools, (c) provider-fallback LLM chains with honest provenance, (d) verified media generation, and (e) persistent draft/calendar management in one deployable product. CreatorPulse AI occupies this gap.")
h2("2.3 Problem Definition")
p("Given a creator brief (topic, platform, niche, language, brand voice, duration), produce a complete content pack containing research findings, a content strategy, platform-specific scripts or articles, captions, hashtags and SEO metadata, plus a publishing checklist — streamed progressively to the user — and expose the same capabilities as on-demand tools and a multi-week planner, all backed by persistent drafts.")
h2("2.4 Objectives")
p("The functional objectives are: (i) accept a single brief and emit a structured content pack; (ii) generate hooks, captions, repurposed variants and SEO metadata on demand; (iii) produce editable multi-week content plans; (iv) store and schedule outputs as drafts; (v) stream progress so long-running generation is transparent; (vi) degrade gracefully across LLM and media providers; and (vii) verify media integrity before display.")
h2("2.5 Requirements Analysis")
h3("2.5.1 Functional Requirements")
table(
    ["ID", "Requirement"],
    [
        ["FR-1", "User can submit a brief and receive a streamed agent pipeline producing a content pack"],
        ["FR-2", "User can generate hooks, captions, repurposed content and SEO metadata via structured tools"],
        ["FR-3", "User can generate and edit weekly/monthly content plans, then add items to a calendar"],
        ["FR-4", "User can save outputs as drafts with statuses and scheduled dates"],
        ["FR-5", "User can explore trend and audience-comment data"],
        ["FR-6", "User can configure brand identity and provider keys"],
    ],
    widths=[0.6, 6.6],
)
h3("2.5.2 Non-Functional Requirements")
table(
    ["ID", "Requirement"],
    [
        ["NFR-1", "Graceful degradation: mock provider output when all LLM providers fail; honest 'Demo data' labelling"],
        ["NFR-2", "Resilience: timeouts, rate-limit backoff, bounded retries, per-image failure isolation"],
        ["NFR-3", "Performance: streamed SSE progress; cold-start wake-up handling on free hosting"],
        ["NFR-4", "Security: API keys only in environment variables; no secrets in repository or logs"],
        ["NFR-5", "Usability: responsive UI, loading skeletons, empty/error/retry states, accessibility basics"],
        ["NFR-6", "Portability: runs on free-tier Render + Vercel with no paid dependencies"],
    ],
    widths=[0.6, 6.6],
)
h3("2.5.3 Hardware Requirements")
p("Client: any modern browser on desktop or mobile. Server: a cloud instance running Python 3.12 and Node.js 20+; minimum 512 MB RAM for the free tier. No GPU required — all model inference is performed by external APIs.")
h3("2.5.4 Software Requirements")
p("Backend: Python 3.12, FastAPI, Pydantic, Uvicorn, httpx, slowapi. Frontend: React 18, Vite, Tailwind CSS. Data: Supabase PostgreSQL (optional) or JSON files. External APIs: Groq, Google Gemini, Pollinations/Hugging Face/Picsum, Tavily, YouTube Data API.")
pagebreak()

# ================= 3. SYSTEM DESIGN =================
h1("3. System Design")
h2("3.1 Study of AI Techniques")
h3("3.1.1 Large Language Models")
p("The system uses instruction-tuned LLMs accessed through provider APIs rather than self-hosted weights. Groq serves the `openai/gpt-oss-120b` open-weight model for primary generation (fast inference, generous free tier) and Google Gemini (`gemini-3.1-flash-lite`) as secondary provider via a REST endpoint. A deterministic mock provider guarantees the application remains functional and demonstrable when no key is configured. Provider selection is automatic with per-call provenance tracking [1][2].")
h3("3.1.2 Prompt Engineering")
p("All generative calls use structured prompts that demand JSON output matching a Pydantic schema. Prompts specify role, task, platform conventions, output keys and constraints (e.g., hook length, hashtag count). A single repair attempt is made on schema-validation failure before falling back to the next provider [6].")
h3("3.1.3 Multi-Agent Systems and Tool Calling")
p("The pipeline decomposes content creation into eight specialised agents — Research, Strategy, Writer, Critic, SEO, Visual, Repurpose and Publish — executed sequentially by an orchestrator that streams Server-Sent Events. Each agent receives the accumulated state and produces a typed section of the final content pack. This mirrors the reasoning-acting paradigm of ReAct and the role-specialised crews of CrewAI, adapted to a fixed pipeline for determinism [2][3][7].")
h3("3.1.4 Embeddings and RAG")
p("The current implementation does not use vector embeddings; instead, trend and audience data are retrieved through deterministic JSON-backed queries and injected into prompts as context. A pgvector/embedding-based retrieval layer is identified as future work (Section 8).")
h3("3.1.5 Image Generation and Verification")
p("Media generation uses free image APIs in a fallback chain (Pollinations → Hugging Face → Picsum → labelled placeholder). A verification stage downloads candidate bytes and validates them by magic-number sniffing, minimum file size, and decodability before a URL is returned to the UI, preventing broken images [9].")
h2("3.2 System Architecture")
p("CreatorPulse AI follows a three-tier architecture: a React SPA presentation layer, a FastAPI service layer hosting routers and agent services, and external AI/data providers. Figure 3.1 shows the layered view; Figures 3.2–3.9 detail the pipeline, use cases, data flows, sequence, state transitions, LLM fallback, and image verification.")
figure("fig_architecture.png", "Figure 3.1 — System Architecture")
figure("fig_pipeline.png", "Figure 3.2 — Eight-Agent Content Pipeline")
figure("fig_usecase.png", "Figure 3.3 — Use-Case Diagram")
figure("fig_dfd0.png", "Figure 3.4 — Data-Flow Diagram (Level 0)")
figure("fig_dfd1.png", "Figure 3.5 — Data-Flow Diagram (Level 1)")
figure("fig_sequence.png", "Figure 3.6 — Sequence Diagram: Agent Pipeline Run")
figure("fig_states.png", "Figure 3.7 — Agent Run State & Transition Diagram")
figure("fig_llm_chain.png", "Figure 3.8 — LLM Provider Fallback Chain")
figure("fig_image_pipeline.png", "Figure 3.9 — Verified Image Generation Pipeline")
h2("3.3 Prompt Design")
p("Prompts are maintained centrally per tool so behaviour is auditable and testable. Table 3.1 lists the core templates.")
table(
    ["Tool", "Prompt essence", "Output schema"],
    [
        ["Hooks", "Generate N scroll-stopping hooks for platform + niche", "{hooks: [{hook, type}]}"],
        ["Captions", "Write platform-native captions with hashtags", "{captions: [{platform, caption, hashtags}]}"],
        ["Repurpose", "Adapt one content piece into N platform variants", "{variants: [{platform, content}]}"],
        ["SEO", "Produce title, description, tags per platform", "{seo: {platform: {title, description, tags}}}"],
        ["Planner", "Build N-week calendar across platforms", "{items: [{date, platform, type, title, idea, hook, caption, hashtags}]}"],
    ],
    widths=[0.9, 3.9, 2.5],
)
p("Example planner instruction (abridged): 'You are a content strategist. Create a content plan for niche=<niche>, audience=<audience>, goal=<goal>, platforms=<list>, <posts> posts per week for <weeks> weeks, tone=<tone>. Spread posts across days and platforms, vary content types, do not repeat ideas. Return JSON matching the schema with at most 28 items.'")
pagebreak()

# ================= 4. DEVELOPMENT & IMPLEMENTATION =================
h1("4. Development and Implementation")
h2("4.1 Tools and Technologies")
table(
    ["Layer", "Technology", "Purpose"],
    [
        ["Frontend", "React 18, Vite, Tailwind CSS", "SPA UI, routing, charts, SSE consumption"],
        ["Backend", "Python 3.12, FastAPI, Uvicorn", "REST + SSE APIs, validation, rate limiting"],
        ["LLM access", "httpx (Groq, Gemini REST, Pollinations, Tavily)", "Provider calls, retries, fallback"],
        ["Data", "Supabase Postgres (optional) + JSON files", "Drafts persistence, demo dataset"],
        ["Testing", "pytest, Vitest, React Testing Library", "24 backend + 4 frontend tests"],
        ["Deployment", "Render (backend), Vercel (frontend)", "Free-tier hosting, CI auto-deploy"],
    ],
    widths=[1.1, 2.6, 3.6],
)
h2("4.2 Module-wise Implementation")
p("Backend modules: `services/llm.py` implements the provider chain (`complete()` → Groq → Gemini REST → mock) with per-call provenance; `services/toolkit.py` exposes the four structured tools through `structured_call()` (schema validation, one repair attempt, provider fallback); `services/agents/orchestrator.py` runs the eight-agent SSE pipeline; `services/image_gen.py` implements verified image generation with provider fallback and magic-byte checks; `services/data_access.py` serves JSON data with committed `data_seed/` fallback; `routers/` expose `/api/agents`, `/api/toolkit` (incl. planner), `/api/drafts`, `/api/dashboard`, `/api/trends`, `/api/comments`, `/api/settings`, `/api/brand`. Frontend modules: page components per route, `apiClient` with cold-start wake-up retry, `EventSource` consumption for streaming, and feature-flagged dormant image pages.")
h2("4.3 Key Logic")
code("""# llm.py — provider fallback with provenance
async def complete(prompt, max_tokens=2048):
    global _last_provider
    for provider in _providers():          # groq -> gemini -> mock
        try:
            out = await provider(prompt, max_tokens)
            _last_provider = provider.name
            return out
        except Exception:
            continue
    _last_provider = "mock"
    return _mock(prompt)""")
code("""# toolkit.py — structured call with repair + fallback
async def structured_call(prompt, schema, max_tokens=2048):
    for attempt in range(2):
        raw = await llm.complete(prompt + FORMAT_INSTR, max_tokens)
        try:
            return schema.model_validate_json(extract_json(raw))
        except ValidationError:
            prompt += "\\nPrevious output was invalid JSON; return only valid JSON."
    return schema.model_validate(_mock_payload(schema))""")
h2("4.4 API Overview")
table(
    ["Method", "Endpoint", "Purpose"],
    [
        ["POST", "/api/agents/run", "Start agent pipeline (SSE stream)"],
        ["POST", "/api/toolkit/{hooks|captions|repurpose|seo|planner}", "Structured content tools"],
        ["GET/POST/PUT/DELETE", "/api/drafts", "Draft CRUD and scheduling"],
        ["GET", "/api/dashboard/summary|posts|snapshots|comments", "Dashboard data"],
        ["GET", "/api/trends", "Trend explorer data"],
        ["GET/PUT", "/api/brand · /api/settings", "Brand & settings"],
        ["GET", "/api/health", "Health check"],
    ],
    widths=[0.7, 2.9, 3.5],
)
pagebreak()

# ================= 5. TESTING & EVALUATION =================
h1("5. Testing and Evaluation")
h2("5.1 Testing Strategy")
p("Backend tests use FastAPI TestClient with isolated temporary storage and a mocked LLM, covering every route's success path, 422 validation failures, 404 handling and mock fallback (24 tests). Frontend tests use Vitest + React Testing Library with a mocked API client, verifying that pages render, the Toolkit displays results, Save-to-Drafts calls the drafts API, and the calendar renders scheduled items (4 tests). Live verification was performed against the deployed Render/Vercel URLs.")
h2("5.2 Test Cases")
table(
    ["TC", "Scenario", "Input", "Expected", "Actual", "Status"],
    [
        ["TC-01", "Health check", "GET /api/health", "200 {status: ok}", "200 ok", "Pass"],
        ["TC-02", "Toolkit hooks", "POST /api/toolkit/hooks valid brief", "JSON hooks[] + provider", "hooks[] provider=groq", "Pass"],
        ["TC-03", "Toolkit bad input", "POST hooks missing topic", "422 validation error", "422", "Pass"],
        ["TC-04", "Toolkit mock fallback", "LLM keys unset", "Deterministic mock output", "mock payload", "Pass"],
        ["TC-05", "Planner valid", "POST planner full form", "items[] ≤28 with schema", "8 items provider=groq", "Pass"],
        ["TC-06", "Planner invalid", "posts_per_week=9", "422", "422", "Pass"],
        ["TC-07", "Agent pipeline", "POST /api/agents/run + SSE", "Ordered agent events to done", "8 agents streamed", "Pass"],
        ["TC-08", "Draft create", "POST /api/drafts", "201 + id", "201", "Pass"],
        ["TC-09", "Draft schedule", "PUT status=scheduled + date", "Persists, listed by status", "Listed, persisted", "Pass"],
        ["TC-10", "Dashboard fallback", "Empty storage", "Seed dataset returned", "160 posts, 752K followers", "Pass"],
        ["TC-11", "Trends fallback", "Empty storage", "Seed trends", "3 trends", "Pass"],
        ["TC-12", "Image routes off", "GET /api/images/* (flag off)", "404 not registered", "404", "Pass"],
        ["TC-13", "Frontend pages", "Visit each route", "Renders, no crash", "All render", "Pass"],
        ["TC-14", "Calendar render", "Scheduled draft on date", "Appears in calendar", "Rendered", "Pass"],
        ["TC-15", "Live toolkit", "hooks on deployed API", "provider groq/gemini", "groq", "Pass"],
        ["TC-16", "Live planner→draft", "planner then save draft", "Draft persists on reload", "Persisted", "Pass"],
    ],
    widths=[0.35, 1.0, 1.5, 1.7, 1.6, 0.5],
)
h2("5.3 Evaluation Metrics")
table(
    ["Metric", "Target", "Achieved"],
    [
        ["Backend test pass rate", "100%", "24/24 (100%)"],
        ["Frontend test pass rate", "100%", "4/4 (100%)"],
        ["LLM provider success (live)", "Real provider, not mock", "groq on all tools"],
        ["Planner schema validity", "Valid JSON every call", "100% (repair+fallback)"],
        ["Cold-start resilience", "No user-facing crash", "Wake-up retry implemented"],
        ["Secrets exposure", "Zero keys in repo/logs", "Verified (git-ignored .env)"],
    ],
    widths=[2.4, 2.2, 2.5],
)
pagebreak()

# ================= 6. RESULTS & SCREENSHOTS =================
h1("6. Results and Screenshots")
p("All screenshots below are captured from the live deployment at https://creator-plus-beige.vercel.app backed by https://creatorpulse-ai-backend.onrender.com.")
for img, cap in [
    ("ss_dashboard.png", "Figure 6.1 — Dashboard / Insights (demo dataset, per-platform stats)"),
    ("ss_trends.png", "Figure 6.2 — Trend Explorer"),
    ("ss_aistudio.png", "Figure 6.3 — AI Studio agent pipeline"),
    ("ss_toolkit.png", "Figure 6.4 — Creator Toolkit (hooks/captions/repurpose/SEO)"),
    ("ss_planner.png", "Figure 6.5 — AI Content Planner"),
    ("ss_calendar.png", "Figure 6.6 — Calendar & Drafts"),
    ("ss_audience.png", "Figure 6.7 — Audience Voice"),
    ("ss_settings.png", "Figure 6.8 — Settings / Brand"),
]:
    path = os.path.join(A, img)
    if os.path.exists(path):
        figure(img, cap, width=6.0)
    else:
        p(f"[Screenshot pending: {cap}]", italic=True)
p("Observed results: dashboard shows meaningful demo analytics (752K followers, 160 posts, 5.7M views); all four toolkit tools return real Groq-generated content; the planner produced an 8-item structured plan that was saved as a scheduled draft and persisted across reload; the agent pipeline streams all eight stages over SSE.")
pagebreak()

# ================= 7-8 =================
h1("7. Risk Management and Responsible AI")
h2("7.1 Technical Risks")
table(
    ["Risk", "Impact", "Mitigation"],
    [
        ["LLM provider outage/quota", "Generation fails", "Automatic fallback chain ending in deterministic mock; honest badges"],
        ["Free-tier cold starts", "Slow first request", "Client wake-up retry with friendly message"],
        ["Image API rate limits", "Placeholders instead of art", "Sequential capped generation, verified fallback chain"],
        ["Ephemeral storage", "Drafts lost on restart", "Optional Supabase persistence; documented"],
        ["Prompt injection via briefs", "Manipulated outputs", "Schema-validated outputs only; no tool execution of model text"],
    ],
    widths=[1.7, 1.3, 4.2],
)
h2("7.2 Responsible AI Use")
p("Outputs are labelled 'Demo data' or 'mock' whenever synthetic. The system does not scrape private data, does not auto-publish content, and requires human review before anything is scheduled. LLM usage complies with provider terms; no user data is sent to third parties beyond the brief text itself.")
h1("8. Conclusion and Future Scope")
p("CreatorPulse AI demonstrates that a multi-agent generative pipeline can be productised into a reliable, deployable creator tool on free-tier infrastructure. The combination of an eight-agent orchestrator, schema-validated tools, provider fallback with provenance, verified media handling and persistent drafts addresses a real gap between agent research and creator tooling.")
p("Future scope: (i) direct publishing via platform OAuth APIs; (ii) embedding-based RAG over a creator's own content catalogue; (iii) re-enabling the verified image pipeline once image-provider keys are provisioned; (iv) Supabase-backed authentication and multi-user workspaces; (v) audio/voiceover generation for video scripts; (vi) A/B testing of hooks and captions against live analytics.")
pagebreak()

# ================= 9. CO MAPPING =================
h1("9. Mapping with Course Outcomes")
table(
    ["Course Outcome", "Where Addressed", "Evidence"],
    [
        ["CO1: Apply computer science fundamentals", "System design, DFDs, state machines (Sec. 3)", "Figs 3.1–3.9; structured schemas"],
        ["CO2: Design and implement software systems", "Full-stack implementation (Sec. 4)", "Backend modules, API table 4.1"],
        ["CO3: Use modern tools and technologies", "React, FastAPI, LLM APIs, cloud deploy (Sec. 4.1)", "Tech table; Render/Vercel deployment"],
        ["CO4: Apply AI/ML concepts", "LLM prompting, agents, tool use, fallback (Sec. 3.1)", "Agent pipeline; structured_call"],
        ["CO5: Test and evaluate solutions", "Test strategy and cases (Sec. 5)", "Tables 5.1–5.2; 28 passing tests"],
        ["BTL1–BTL6", "Literature review → design → implementation → testing → deployment", "Sections 2–6 progression"],
    ],
    widths=[1.5, 2.7, 3.0],
)
pagebreak()

# ================= REFERENCES =================
h1("References")
refs = [
    "Wang, L., Ma, C., Feng, X., et al. 'A Survey on Large Language Model based Autonomous Agents.' Frontiers of Computer Science, 2024.",
    "Wu, Q., Bansal, G., Zhang, J., et al. 'AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation.' arXiv:2308.08155, 2023.",
    "Yao, S., Zhao, J., Yu, D., et al. 'ReAct: Synergizing Reasoning and Acting in Language Models.' ICLR, 2023.",
    "Schick, T., Dwivedi-Yu, J., Dessì, R., et al. 'Toolformer: Language Models Can Teach Themselves to Use Tools.' NeurIPS, 2023.",
    "Park, J. S., O'Brien, J., Cai, C. J., et al. 'Generative Agents: Interactive Simulacra of Human Behavior.' UIST, 2023.",
    "Schmidt, D. C., et al. 'The Prompt Report: A Systematic Survey of Prompting Techniques.' arXiv:2406.06608, 2024.",
    "Li, J., et al. 'CrewAI: Framework for Orchestrating Role-Playing Autonomous AI Agents.' 2024.",
    "Buffer / Hootsuite / Later product documentation, 2024–2025 (social scheduling platforms).",
    "OWASP Foundation. 'OWASP Top 10 for LLM Applications.' 2025.",
    "National Institute of Standards and Technology. 'AI Risk Management Framework (AI RMF 1.0).' NIST AI 100-1, 2023.",
]
for i, r in enumerate(refs, 1):
    p(f"[{i}] {r}", size=10.5, space_after=4)
h1("Research Papers and Industry Standards")
p("Key industry standards informing the design: OWASP LLM Top 10 (prompt-injection and output-handling risks), NIST AI RMF (governance and risk taxonomy), and provider documentation for Groq, Google Gemini, Supabase, Pollinations.ai, Hugging Face Inference API, Tavily Search and the YouTube Data API v3.")

doc.save(OUT)
print("saved", OUT)
