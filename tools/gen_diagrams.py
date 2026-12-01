"""Generate black-and-white report diagrams (PNG) with straight arrows only."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse, Rectangle
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "report_assets")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "font.family": "DejaVu Sans",
    "font.size": 9, "axes.edgecolor": "black", "axes.labelcolor": "black",
    "xtick.color": "black", "ytick.color": "black", "text.color": "black",
})
INK, GRAY = "black", "0.45"

def box(ax, x, y, w, h, text, fs=8.5, lw=1.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                 fc="white", ec=INK, lw=lw))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

def arrow(ax, p1, p2, text="", fs=7.5):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=12,
                 color=INK, lw=1.1))
    if text:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx, my + 0.03, text, ha="center", va="bottom", fontsize=fs)

def canvas(w=8, h=4.5):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight")
    plt.close(fig)

# ---------- Fig 3.1 System Architecture ----------
fig, ax = canvas(8, 4.6)
layers = [
    ("Presentation Layer", ["Dashboard", "AI Studio", "Creator Toolkit", "AI Content Planner", "Calendar & Drafts"]),
    ("API Layer", ["FastAPI Routers: agents · toolkit · drafts · trends · dashboard · comments · settings"]),
    ("Service Layer", ["Agent Orchestrator (SSE)", "LLM Chain: Groq → Gemini → Mock", "Structured-JSON Toolkit", "Verified Image Pipeline", "Supabase / JSON Storage"]),
    ("External Services", ["Groq API", "Gemini API", "Pollinations.ai / HuggingFace / Picsum", "Tavily · YouTube Data API", "Supabase (optional)"]),
]
y = 0.88
for name, items in layers:
    ax.text(0.02, y + 0.045, name, fontsize=9, fontweight="bold")
    x = 0.30
    for it in items:
        w = min(0.16, len(it) * 0.011 + 0.05)
        box(ax, x, y - 0.02, w, 0.09, it, fs=7.2)
        x += w + 0.015
    if y < 0.9:
        arrow(ax, (0.5, y - 0.005), (0.5, y - 0.115))
    y -= 0.135
save(fig, "fig_architecture.png")

# ---------- Fig 3.2 Agent Pipeline ----------
fig, ax = canvas(9, 2.2)
agents = ["Research", "Strategy", "Writer", "Critic", "SEO", "Visual", "Repurpose", "Publish"]
x = 0.02
for i, a in enumerate(agents):
    box(ax, x, 0.35, 0.105, 0.3, a, fs=8)
    if i < len(agents) - 1:
        arrow(ax, (x + 0.11, 0.5), (x + 0.135, 0.5))
    x += 0.1225
ax.text(0.02, 0.82, "Figure: Eight-agent pipeline orchestrated over Server-Sent Events", fontsize=9)
ax.text(0.02, 0.15, "Brief (topic · platform · niche · language · brand voice)  →  Structured content pack (script · SEO · captions · calendar · checklist)", fontsize=8)
save(fig, "fig_pipeline.png")

# ---------- Fig 3.3 Use-case ----------
fig, ax = canvas(7, 4.2)
ax.add_patch(Ellipse((0.10, 0.5), 0.16, 0.34, fc="white", ec=INK, lw=1.2))
ax.text(0.10, 0.5, "Content\nCreator", ha="center", va="center", fontsize=9)
uses = ["Run agent pipeline", "Generate hooks/captions/SEO", "Build content plan", "Repurpose content", "Manage drafts & calendar", "Explore trends", "Analyse comments"]
for i, u in enumerate(uses):
    y = 0.90 - i * 0.12
    ax.add_patch(Ellipse((0.62, y), 0.42, 0.09, fc="white", ec=INK, lw=1.0))
    ax.text(0.62, y, u, ha="center", va="center", fontsize=8)
    arrow(ax, (0.185, 0.55 if i == 0 else y + 0.02), (0.41, y))
ax.text(0.02, 0.98, "CreatorPulse AI — Use-Case Diagram", fontsize=9, fontweight="bold")
save(fig, "fig_usecase.png")

# ---------- Fig 3.4 DFD Level 0 ----------
fig, ax = canvas(7, 3.6)
box(ax, 0.04, 0.42, 0.16, 0.16, "Creator\n(User)", fs=8.5)
box(ax, 0.42, 0.40, 0.16, 0.20, "0. CreatorPulse AI\nPlatform", fs=8.5)
box(ax, 0.76, 0.72, 0.20, 0.14, "LLM APIs\n(Groq/Gemini)", fs=8)
box(ax, 0.76, 0.14, 0.20, 0.14, "Data Sources\n(Tavily/YouTube/Supabase)", fs=8)
arrow(ax, (0.20, 0.55), (0.42, 0.52), "brief / requests")
arrow(ax, (0.58, 0.52), (0.20, 0.47), "content packs / results")
arrow(ax, (0.58, 0.56), (0.76, 0.79), "prompts")
arrow(ax, (0.76, 0.72), (0.58, 0.48), "responses")
arrow(ax, (0.58, 0.47), (0.76, 0.21), "queries")
arrow(ax, (0.76, 0.14), (0.58, 0.44), "trends / data")
ax.text(0.02, 0.97, "Data-Flow Diagram — Level 0", fontsize=9, fontweight="bold")
save(fig, "fig_dfd0.png")

# ---------- Fig 3.5 DFD Level 1 ----------
fig, ax = canvas(8.5, 4.4)
procs = [
    ("1.0 Agent Orchestrator\n(SSE pipeline)", 0.30, 0.78),
    ("2.0 Toolkit Service\n(structured JSON + retry)", 0.30, 0.50),
    ("3.0 Image Pipeline\n(verified bytes)", 0.30, 0.22),
    ("4.0 Storage Layer\n(Supabase / JSON)", 0.72, 0.50),
]
for t, x, y in procs:
    box(ax, x, y, 0.24, 0.12, t, fs=8)
box(ax, 0.04, 0.62, 0.14, 0.12, "User", fs=8.5)
box(ax, 0.82, 0.80, 0.15, 0.12, "LLM APIs", fs=8)
box(ax, 0.82, 0.06, 0.15, 0.12, "Image APIs", fs=8)
arrow(ax, (0.18, 0.68), (0.30, 0.80))
arrow(ax, (0.30, 0.74), (0.18, 0.66), "results")
arrow(ax, (0.42, 0.80), (0.72, 0.80), "")
arrow(ax, (0.42, 0.55), (0.72, 0.56))
arrow(ax, (0.42, 0.28), (0.72, 0.52), "media files")
arrow(ax, (0.54, 0.84), (0.82, 0.86), "prompts")
arrow(ax, (0.82, 0.80), (0.54, 0.79), "JSON")
arrow(ax, (0.54, 0.24), (0.82, 0.12), "image req")
arrow(ax, (0.82, 0.06), (0.54, 0.20), "bytes")
ax.text(0.02, 0.97, "Data-Flow Diagram — Level 1", fontsize=9, fontweight="bold")
save(fig, "fig_dfd1.png")

# ---------- Fig 3.6 Sequence diagram ----------
fig, ax = canvas(9, 4.6)
actors = ["User", "Frontend", "FastAPI", "Orchestrator", "LLM (Groq)"]
xs = [0.08, 0.30, 0.52, 0.72, 0.92]
for x, a in zip(xs, actors):
    ax.plot([x, x], [0.06, 0.90], color=GRAY, lw=1, ls="--")
    box(ax, x - 0.07, 0.90, 0.14, 0.07, a, fs=8)
y = 0.80
msgs = [
    (0, 2, "POST /api/agents/run (brief)"),
    (2, 3, "start pipeline (SSE)"),
    (3, 4, "agent prompt"),
    (4, 3, "structured JSON"),
    (3, 2, "agent_result events"),
    (2, 1, "stream progress"),
    (1, 0, "render results"),
]
for a, b, m in msgs:
    arrow(ax, (xs[a], y), (xs[b], y), "")
    ax.text((xs[a] + xs[b]) / 2, y + 0.015, m, ha="center", fontsize=7.2)
    y -= 0.105
ax.text(0.02, 0.985, "Sequence Diagram — Agent Pipeline Run", fontsize=9, fontweight="bold")
save(fig, "fig_sequence.png")

# ---------- Fig 3.7 Agent state diagram ----------
fig, ax = canvas(8, 3.4)
states = ["Idle", "Running", "Agent N done", "Critic pass?", "Complete", "Failed"]
pos = [(0.10, 0.62), (0.32, 0.62), (0.55, 0.62), (0.74, 0.78), (0.88, 0.50), (0.55, 0.28)]
for (x, y), s in zip(pos, states):
    box(ax, x, y, 0.15, 0.10, s, fs=8)
arrow(ax, (0.25, 0.67), (0.32, 0.67), "run")
arrow(ax, (0.47, 0.67), (0.55, 0.67))
arrow(ax, (0.70, 0.69), (0.815, 0.72), "yes")
ax.annotate("", xy=(0.62, 0.80), xytext=(0.60, 0.72), arrowprops=dict(arrowstyle="-|>", color=INK))
ax.text(0.60, 0.83, "loop ≤2", fontsize=7.5)
arrow(ax, (0.815, 0.62), (0.88, 0.55), "")
arrow(ax, (0.70, 0.60), (0.62, 0.36), "no → retry/fail")
ax.text(0.02, 0.97, "Agent Run State & Transition Diagram", fontsize=9, fontweight="bold")
save(fig, "fig_states.png")

# ---------- Fig 3.8 LLM fallback chain ----------
fig, ax = canvas(8, 2.6)
chain = ["Request", "Groq\n(openai/gpt-oss-120b)", "Gemini\n(gemini-3.1-flash-lite)", "Mock\n(deterministic)"]
x = 0.05
for i, c in enumerate(chain):
    box(ax, x, 0.40, 0.19, 0.22, c, fs=8.5)
    if i < len(chain) - 1:
        arrow(ax, (x + 0.20, 0.51), (x + 0.225, 0.51), "on error" if i == 0 else "on error")
    x += 0.235
ax.text(0.02, 0.85, "LLM Provider Fallback Chain — provider tracked per call for honest UI badges", fontsize=9, fontweight="bold")
ax.text(0.02, 0.15, "Every call records which provider answered (get_last_provider) so mock output is always badged.", fontsize=8)
save(fig, "fig_llm_chain.png")

# ---------- Fig 3.9 Image verification pipeline ----------
fig, ax = canvas(8.5, 3.0)
steps = ["Prompt +\nunique seed", "Provider\nrequest", "Download\nbytes", "Validate\n(magic/type/size)", "Store file\n+ media URL", "UI card\n(success/fail)"]
x = 0.02
for i, s in enumerate(steps):
    box(ax, x, 0.35, 0.14, 0.24, s, fs=7.8)
    if i < len(steps) - 1:
        arrow(ax, (x + 0.145, 0.47), (x + 0.165, 0.47))
    x += 0.1625
ax.text(0.02, 0.82, "Verified Image Generation Pipeline", fontsize=9, fontweight="bold")
ax.text(0.02, 0.15, "Providers tried in order: Pollinations (turbo) → Hugging Face (if key) → Picsum → labeled placeholder. Max 2 images/request, sequential with delay.", fontsize=8)
save(fig, "fig_image_pipeline.png")

print("diagrams done:", os.listdir(OUT))
