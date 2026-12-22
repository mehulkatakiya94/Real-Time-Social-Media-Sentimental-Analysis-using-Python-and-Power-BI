# Real-Time Social Media Sentiment Analysis (Python + Power BI)

End-to-end pipeline that collects **YouTube** and **Reddit** comments from their official APIs, classifies each comment as **Positive**, **Negative**, or **Neutral** using NLP (`VADER` by default, optional `RoBERTa`), groups results by configurable **topics**, stores deduplicated records in SQLite, exports Power BI CSVs, serves live JSON endpoints for **Power BI Desktop**, and optionally pushes rows in real time to a **Power BI Service Streaming Dataset**.

---

## Architecture

```text
YouTube Data API v3 ─┐
Reddit API (PRAW)   ─┼─► Clean Text ─► Sentiment Engine (VADER / RoBERTa)
Demo Stream (Test)  ─┘                  │
                                        ▼
                            Topic Keyword Refinement
                                        │
                                        ▼
                           SQLite DB (Deduplicated)
                          ├──► Power BI CSV Exports (data/*.csv)
                          ├──► FastAPI Live Endpoints (/api/*) + Web Preview (/)
                          └──► Power BI Service Streaming Push API (optional)
```

---

## Project Structure

```text
social_media_sentiment_analysis/
├── config.py                         # Settings, topics, keywords, and thresholds
├── main.py                           # CLI entrypoint (demo / once / live / serve / export)
├── requirements.txt                  # Python dependencies
├── .env.example                      # API key & settings template
├── src/
│   ├── models.py                     # RawComment & AnalyzedComment dataclasses
│   ├── sentiment.py                  # Cleaning, VADER / RoBERTa analyzer, topic matcher
│   ├── storage.py                    # SQLite persistence, queries, CSV export
│   ├── powerbi_pusher.py             # Power BI Streaming Dataset HTTP pusher
│   ├── pipeline.py                   # Real-time orchestration loop
│   ├── api.py                        # FastAPI server + built-in live preview UI
│   └── collectors/
│       ├── youtube_collector.py      # YouTube Data API v3 collector
│       ├── reddit_collector.py       # Reddit PRAW collector
│       └── demo_collector.py         # Realistic demo stream (no API keys needed)
├── powerbi/
│   ├── POWERBI_SETUP_GUIDE.md        # Step-by-step Power BI connection guide
│   ├── DAX_MEASURES.md               # Ready-to-use DAX KPIs & topic measures
│   ├── powerbi_theme.json            # Importable dark sentiment color theme
│   └── streaming_dataset_schema.json # Schema for Power BI Service Streaming Dataset
├── data/                             # Runtime SQLite DB & exported CSVs
└── tests/
    └── test_pipeline.py              # Automated unit & API tests
```

---

## Quick Start

### 1. Create a virtual environment & install dependencies

```powershell
cd C:\Users\Acer\AI_Monitoring\social_media_sentiment_analysis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Test immediately in Demo Mode (no API keys required)

```powershell
# Generate an initial batch of realistic YouTube & Reddit comments across 5 topics
python main.py --mode demo --cycles 2 --interval 3

# Or run Demo Mode + live web server for Power BI Desktop simultaneously
python main.py --mode demo --with-api --interval 15
```

Open **`http://127.0.0.1:8000`** in your browser to see the live preview, or connect Power BI Desktop directly to **`http://127.0.0.1:8000/api/comments`**.

### 3. Configure Real YouTube & Reddit APIs

Copy `.env.example` to `.env` and fill in your credentials:

```powershell
Copy-Item .env.example .env
```

- **YouTube Data API v3**: Go to [Google Cloud Console](https://console.cloud.google.com/) → create/select a project → enable **YouTube Data API v3** → **Credentials** → create an **API key** → set `YOUTUBE_API_KEY`.
- **Reddit API**: Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) → **create another app...** → select **script** → copy the client ID and secret → set `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, and `REDDIT_USER_AGENT`.
- **Power BI Streaming Push URL (Optional)**: See [`powerbi/POWERBI_SETUP_GUIDE.md`](powerbi/POWERBI_SETUP_GUIDE.md#option-c--power-bi-service-real-time-push-streaming-dataset-true-zero-click-live-tiles).

### 4. Run Live Real-Time Sentiment Analysis

```powershell
# Single live fetch from YouTube + Reddit
python main.py --mode once --source both

# Continuous polling every 60 seconds + FastAPI server for Power BI Desktop
python main.py --mode live --with-api --interval 60

# Filter to specific topics
python main.py --mode live --topics "Artificial Intelligence,Cryptocurrency,Gaming"

# Only YouTube or only Reddit
python main.py --mode live --source youtube
python main.py --mode live --source reddit

# Optional: use HuggingFace RoBERTa instead of VADER (pip install transformers torch)
python main.py --mode live --engine roberta
```

---

## Connecting to Power BI

Full instructions are in [`powerbi/POWERBI_SETUP_GUIDE.md`](powerbi/POWERBI_SETUP_GUIDE.md):
- **Option A (Web API)**: Connect Power BI Desktop → *Get Data* → *Web* → `http://127.0.0.1:8000/api/comments?limit=5000`
- **Option B (CSV)**: Import `data/comments_for_powerbi.csv`
- **Option C (Streaming Push)**: Set `POWERBI_PUSH_URL` in `.env` for live Power BI Service tiles

Import [`powerbi/powerbi_theme.json`](powerbi/powerbi_theme.json) for consistent Green/Slate/Red sentiment styling and paste KPIs from [`powerbi/DAX_MEASURES.md`](powerbi/DAX_MEASURES.md).

---

## Running Tests

```powershell
pytest -v
```

---

## Notes & Troubleshooting

- **YouTube quota limits**: `search.list` costs 100 units/request on YouTube's default 10,000 units/day quota. Keep `MAX_YOUTUBE_VIDEOS_PER_TOPIC` moderate and `POLL_INTERVAL_SECONDS >= 60` (or higher for 5+ topics) to stay comfortably within free quotas.
- **No comments on a video**: Videos with comments disabled are skipped automatically without stopping the pipeline.
- **Switching from Demo to Live data**: Delete `data/sentiment.db` or pass `?include_demo=false` to any `/api/*` endpoint to exclude demo records from Power BI.
