# CreatorPulse AI ⚡

> **CreatorPulse AI** is an intelligent, privacy-first decision studio and social media analytics web platform designed for content creators across YouTube, Instagram, X (formerly Twitter), and LinkedIn. Built around a closed optimization cycle—**Discover → Predict → Create → Publish → Learn**—the application unifies channel telemetry, forecasts calibrated breakout hit probabilities against creators' historical baselines, and generates audience-targeted, multi-lingual creative concepts.

---

> ⚠️ **IMPORTANT NOTE ON DATA & RESULTS (SYNTHETIC PROTOTYPE)**  
> All creator profiles, posts, engagement metrics, comment sentiment, and trend telemetry used in this prototype are **100% SYNTHETIC / MOCK DATA** generated strictly for system architecture demonstration, user interface testing, and machine learning pipeline benchmarking. The statistical outcomes, hit rates, and model performance scores reflect simulated mathematical distributions and **are not real empirical findings from commercial social media algorithms**.

---

## 🌟 Key Features & Core Pillars

CreatorPulse AI delivers three main pillars tailored specifically for modern creators:

1. **Creator Intelligence (Dashboard, Trends & Audience Voice)**
   - **Cross-Platform Dashboard**: Aggregated summary cards (followers, impressions, engagement rates, breakout count) and an interactive 30-day engagement trajectory area chart.
   - **Data Provenance & Freshness**: Every card explicitly reports data origin (`Data source: mock data`) and a last-refreshed timestamp.
   - **Trend Explorer**: Detect emerging conversation angles across platforms with 24-hour, 7-day, and 30-day velocity filters and narrative strength gauges. One-click sends trending topics directly into the Content Studio.
   - **Audience Voice (Comment Insights)**: Community mood breakdown (positive, neutral, critiques) paired with repeated viewer questions that can be transformed into content ideas with a single click.

2. **ViralScope Prediction Engine**
   - **Calibrated Hit Probability**: Predicts the likelihood that a draft post achieves a "breakout" hit status (e.g., `"18% (usual baseline: 5%)"`), never promising certainty.
   - **Contextual Anchoring & Diagnostics**: Displays realistic performance bounds (ranges), confidence ratings (low/medium/high), top algorithmic reasoning factors, and 3 comparable past posts.
   - **Customizable Percentile Strictness**: Adjust performance thresholds (`Top 20%`, `Top 10%`, `Top 5%`, or `Top 1% rare breakout`).
   - **Prediction Results & Scoreboard**: Comprehensive historical audit table tracking past predictions against actual post views, featuring a Brier score accuracy loss meter and calibration chart.

3. **ReelGenius Content Studio & Operations**
   - **Platform-Tailored Formats**:
     - *YouTube*: 5 click-worthy title options, 30-second cold hook, script retention outline, video description, and search tags.
     - *Instagram*: Reel concept, caption with CTA, hashtags, and a 5-slide carousel outline.
     - *X (Twitter)*: Opening hook variants and 7-tweet thread drafts.
     - *LinkedIn*: Narrative story post and actionable 5-point listicle.
   - **Multi-Lingual Generation**: Seamlessly outputs scripts and copy in **English**, **Hindi (हिंदी)**, and **Marathi (मराठी)**.
   - **Best Ideas Tournament**: Automatically generates 10 creative angles, scores each with the ViralScope prediction service, and ranks them by hit potential.
   - **Calendar & Drafts**: Kanban-style board and list views to track ideas through the creator lifecycle (`Idea`, `Drafted`, `Scheduled`, `Published`).
   - **Model Tests (Imbalance Lab)**: Interactive benchmark comparison of 8 class-imbalance mitigation techniques (class weights, ROS, SMOTE, SMOTE-Tomek, Balanced Random Forest, XGBoost, and Threshold Tuning) across 4 extreme rarity ratios (80:20, 90:10, 95:5, 99:1).

---

## 🛠️ Tech Stack

* **Frontend**:
  - React 19 + Vite 8
  - Tailwind CSS v4 (with `@tailwindcss/vite`)
  - Framer Motion (slide-over inspection panels, fluid tab indicators, page transitions)
  - Lucide React (creator-focused iconography)
  - Recharts (responsive trajectory area charts, calibration bar charts, and mood donut visualizations)
  - React Router v7
* **Backend**:
  - Python 3.10+ / 3.12
  - FastAPI (REST API with CORS and modular routers)
  - Pydantic v2 (data schema contracts)
  - Uvicorn (high-performance ASGI web server)
* **Machine Learning & Analytics**:
  - scikit-learn (CalibratedClassifierCV, RandomForest, LogisticRegression, time-based splits)
  - imbalanced-learn (SMOTE, SMOTE-Tomek, BalancedRandomForestClassifier, RandomOverSampler)
  - XGBoost (gradient boosting with weighted loss)
* **Storage & Persistence**:
  - Zero-database prototype using pure JSON flat files managed strictly through an isolated Data Access Layer (DAL).

---

## 📂 Folder Structure

```
creatorpulse-ai/
├── backend/
│   ├── main.py                     # FastAPI server entry point & CORS configuration
│   ├── .env.example                # Example environment configuration
│   ├── requirements.txt            # Python dependencies (FastAPI, scikit-learn, etc.)
│   ├── ml/
│   │   ├── generate_data.py        # Generates synthetic data across 4 platforms
│   │   ├── train.py                # Time-based split training & imbalance benchmarking
│   │   ├── model.pkl               # Calibrated inference model (recreatable via train.py)
│   │   └── results.json            # Model benchmark results (recreatable via train.py)
│   ├── services/
│   │   ├── data_access.py          # EXCLUSIVE Data Access Layer (DAL) for all reads/writes
│   │   ├── prediction.py           # Calibrated prediction inference & diagnostics
│   │   └── content_generator.py    # Multi-lingual templates & external LLM adapter
│   ├── routers/                    # Feature routers (dashboard, trends, studio, etc.)
│   └── data/                       # Mock data files (posts, creators, snapshots, drafts)
├── frontend/
│   ├── src/
│   │   ├── api/apiClient.js        # Centralized typed API client
│   │   ├── context/                # ThemeContext, ToastContext, PlatformContext
│   │   ├── components/             # Reusable UI cards, slide-overs, badges, navbar
│   │   │   ├── ui/                 # Accessible button, card, tabs, skeleton loaders
│   │   │   └── SocialIcons.jsx     # Official platform brand SVG icons
│   │   ├── assets/illustrations/   # On-brand local SVG illustrations
│   │   └── pages/                  # 9 creator feature pages
│   ├── package.json
│   ├── vite.config.js              # Vite bundler configuration & backend API proxy
│   └── eslint.config.js            # Code hygiene & undefined identifier rules
├── docs/                           # Project reports, whitepapers, and documentation
├── .gitignore                      # Safe multi-stack ignore rules
└── README.md                       # Master project overview and documentation
```

---

## ⚡ How to Run the Project

### Prerequisites

| Tool | Version |
|------|---------|
| **Python** | 3.10, 3.11, or 3.12 |
| **Node.js** | 18 or later (includes `npm`) |
| **Git** | Any recent version |

---

### Step 1 — Clone / Extract the Project

```bash
# If cloning from Git:
git clone <repo-url>
cd creatorpulse-ai-main

# If you downloaded a ZIP, extract it and open a terminal in the folder:
cd creatorpulse-ai-main
```

> All commands in Steps 2–4 must be run from the **project root** (`creatorpulse-ai-main/`), not from inside `backend/` or `frontend/`.

---

### Step 2 — Backend: Python Environment & Dependencies

```bash
# Create a virtual environment in the project root
python -m venv venv

# Activate it
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (Command Prompt):
.\venv\Scripts\activate.bat
# macOS / Linux:
source venv/bin/activate

# Install all Python dependencies
pip install -r backend/requirements.txt
```

---

### Step 3 — Generate Synthetic Data & Train the ML Model

> These two steps create the data files and `model.pkl` that the backend needs. They are not included in the repo and **must be run once** before starting the server.

```bash
# Step A — Generate 1,800 synthetic posts across YouTube, Instagram, X, and LinkedIn
python -m backend.ml.generate_data

# Step B — Train the ViralScope imbalance-benchmarking model (saves model.pkl & results.json)
python -m backend.ml.train
```

Expected output for Step A:
```
Saved: .../data/creators.json (8 items)
Saved: .../data/posts.json (1800 items)
[OK] Synthetic generation complete! Total posts generated: 1800
```

Expected output for Step B:
```
[OK] Saved best inference model (smote, PR-AUC: 0.258) to .../ml/model.pkl
[OK] Saved Imbalance Lab results to .../ml/results.json
```

---

### Step 4 — Start the Backend Server

```bash
# Run from the project root with the virtual environment active
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

| URL | Description |
|-----|-------------|
| `http://127.0.0.1:8000` | REST API base |
| `http://127.0.0.1:8000/api/health` | Health check endpoint |
| `http://127.0.0.1:8000/docs` | Interactive Swagger / OpenAPI docs |

---

### Step 5 — Start the Frontend (open a second terminal)

```bash
# Navigate into the frontend folder
cd frontend

# Install Node.js dependencies (first time only)
npm install

# Start the Vite development server
npm run dev
```

| URL | Description |
|-----|-------------|
| `http://localhost:5173` | Main web application |

> The Vite dev server automatically proxies all `/api` requests to `http://127.0.0.1:8000`, so no manual CORS configuration is needed.

---

### Full Startup Checklist

```
✅  venv created and activated
✅  pip install -r backend/requirements.txt   (from project root)
✅  python -m backend.ml.generate_data        (from project root)
✅  python -m backend.ml.train               (from project root)
✅  uvicorn backend.main:app --reload         (Terminal 1 — keep running)
✅  cd frontend && npm install && npm run dev (Terminal 2 — keep running)
✅  Open http://localhost:5173 in your browser
```

---

### Useful Development Commands

```bash
# Lint the frontend (from frontend/)
npm run lint

# Production build check (from frontend/)
npm run build

# Re-generate fresh synthetic data (clears existing data files)
python -m backend.ml.generate_data

# Re-train the ML model after data regeneration
python -m backend.ml.train
```

---

## 🚀 Deployment

> ⚠️ **Free-tier warnings (Render)**
> - **Cold starts**: The free tier spins down after ~15 minutes of inactivity. The first request after a sleep period can take **up to 30 seconds**. Subsequent requests are fast.
> - **Ephemeral storage**: Render's free tier does not persist files between deploys. JSON data files in `backend/data/` (drafts, predictions, etc.) **reset on every redeploy** because `generate_data.py` regenerates them at build time. This is acceptable for this prototype.

---

### Architecture

| Layer | Host | URL pattern |
|-------|------|-------------|
| **Frontend** (React + Vite) | Vercel | `https://your-app.vercel.app` |
| **Backend** (FastAPI) | Render | `https://your-app.onrender.com` |

---

### Step-by-step deployment

#### 1. Push to GitHub (do this first)

See the **Git** section below for exact commands.

---

#### 2. Deploy the Backend on Render

1. Go to [render.com](https://render.com) → **New → Blueprint** (uses `render.yaml` automatically), or **New → Web Service** and enter settings manually.
2. Connect your GitHub repository.
3. Confirm the auto-detected settings from `render.yaml`:
   - **Build command**: `pip install -r backend/requirements.txt && python -m backend.ml.generate_data && python -m backend.ml.train`
   - **Start command**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health check path**: `/api/health`
4. In **Environment → Environment Variables**, add:
   | Key | Value |
   |-----|-------|
   | `GROQ_API_KEY` | your Groq key |
   | `LLM_PROVIDER` | `groq` |
   | `CORS_ORIGINS` | `https://your-app.vercel.app` *(update after Vercel deploy)* |
5. Click **Deploy**. The first build takes ~3–5 minutes (data generation + training).
6. Note your backend URL: `https://your-app.onrender.com`.
7. Test: open `https://your-app.onrender.com/api/health` — should return `{"status":"healthy"}`.

---

#### 3. Deploy the Frontend on Vercel

1. Go to [vercel.com](https://vercel.com) → **New Project** → import your GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Vite** (auto-detected).
4. In **Environment Variables**, add:
   | Key | Value |
   |-----|-------|
   | `VITE_API_URL` | `https://your-app.onrender.com` *(from step 2)* |
5. Click **Deploy**. Note your frontend URL: `https://your-app.vercel.app`.

---

#### 4. Wire CORS back on Render

1. Go back to your Render service → **Environment**.
2. Update `CORS_ORIGINS` to: `https://your-app.vercel.app,http://localhost:5173`
3. Click **Save Changes** → Render redeploys automatically.

---

#### 5. Smoke-test the live deployment

- [ ] Open `https://your-app.vercel.app` — Dashboard loads with synthetic data badge.
- [ ] Navigate to Viral Predictor → run a prediction.
- [ ] Navigate to Content Studio → generate content.
- [ ] **Hard-refresh on** `https://your-app.vercel.app/studio` — page should load (not 404).

---

### Local development (unchanged)

```bash
# Terminal 1 — backend
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — frontend (proxy auto-routes /api → localhost:8000)
cd frontend && npm run dev
```

No `.env` needed locally for the frontend — the Vite proxy handles it.  
For the Groq LLM locally, copy `backend/.env.example` → `backend/.env` and add your key.

---

## 🗺️ Roadmap & Future Architecture

1. **Database Persistence Layer**:
   - Seamlessly transition from JSON flat files to PostgreSQL / Supabase with SQLAlchemy ORM. Because **all** data reads and writes are strictly encapsulated inside [`backend/services/data_access.py`](file:///C:/Users/vaish/.gemini/antigravity/scratch/creatorpulse-ai/backend/services/data_access.py), no routers or frontend components require changes.
2. **Direct Social Platform Integrations (OAuth 2.0)**:
   - YouTube Data API v3 & YouTube Analytics API.
   - Meta Graph API (Instagram Professional / Reels Insights).
   - X (Twitter) API v2.
   - LinkedIn Community Management & Analytics API.
3. **Channel CSV Analytics Ingestion**:
   - Zero-lock-in direct upload supporting native analytics exports from YouTube Studio and Meta Business Suite.
4. **LLM Studio Expansion**:
   - Connect live Gemini 1.5 Pro and Claude 3.5 Sonnet endpoints via [`backend/services/content_generator.py`](file:///C:/Users/vaish/.gemini/antigravity/scratch/creatorpulse-ai/backend/services/content_generator.py) for dynamic content rewriting and tone personalization.
5. **Advanced Imbalance Experimentation**:
   - Online adaptive learning adjusting decision thresholds dynamically based on shifts in individual creator baseline engagement rates.

---

## 📄 License
This project is open-source under the [MIT License](LICENSE).
