"""Central configuration for the Real-Time Social Media Sentiment Analysis project."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Load .env from project directory if present
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class TopicConfig:
    """Search and classification configuration for a tracked topic."""

    name: str
    youtube_query: str
    reddit_query: str
    subreddits: List[str] = field(default_factory=lambda: ["all"])
    keywords: List[str] = field(default_factory=list)


DEFAULT_TOPICS: List[TopicConfig] = [
    TopicConfig(
        name="Artificial Intelligence",
        youtube_query="artificial intelligence news 2026",
        reddit_query="artificial intelligence OR LLM OR AI agents",
        subreddits=["artificial", "MachineLearning", "technology"],
        keywords=[
            "ai",
            "artificial intelligence",
            "llm",
            "gpt",
            "gemini",
            "claude",
            "model",
            "neural",
            "chatbot",
            "automation",
            "agent",
            "openai",
        ],
    ),
    TopicConfig(
        name="Cryptocurrency",
        youtube_query="bitcoin cryptocurrency market news",
        reddit_query="bitcoin OR ethereum OR crypto",
        subreddits=["CryptoCurrency", "Bitcoin", "ethereum"],
        keywords=[
            "crypto",
            "bitcoin",
            "btc",
            "ethereum",
            "eth",
            "blockchain",
            "wallet",
            "defi",
            "altcoin",
            "bull run",
            "bear market",
            "token",
        ],
    ),
    TopicConfig(
        name="Electric Vehicles",
        youtube_query="electric vehicles EV review news",
        reddit_query="electric vehicle OR EV charging OR Tesla",
        subreddits=["electricvehicles", "teslamotors", "cars"],
        keywords=[
            "ev",
            "electric vehicle",
            "electric car",
            "tesla",
            "rivian",
            "battery",
            "charging",
            "range",
            "hybrid",
            "byd",
            "supercharger",
        ],
    ),
    TopicConfig(
        name="Climate Change",
        youtube_query="climate change renewable energy news",
        reddit_query="climate change OR solar OR renewable energy",
        subreddits=["climate", "environment", "renewableenergy"],
        keywords=[
            "climate",
            "warming",
            "renewable",
            "solar",
            "wind energy",
            "emissions",
            "carbon",
            "green",
            "sustainability",
            "heatwave",
            "net zero",
        ],
    ),
    TopicConfig(
        name="Gaming",
        youtube_query="new video games review release",
        reddit_query="video games OR gaming news OR review",
        subreddits=["gaming", "pcgaming", "Games"],
        keywords=[
            "game",
            "gaming",
            "gameplay",
            "fps",
            "console",
            "ps5",
            "xbox",
            "nintendo",
            "steam",
            "patch",
            "dlc",
            "rpg",
            "graphics",
        ],
    ),
]


def _parse_int(env_key: str, default: int) -> int:
    raw = os.getenv(env_key, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def build_topics(override: str | None = None) -> List[TopicConfig]:
    """Return configured topics, optionally overridden by a comma-separated string."""
    raw = (override if override is not None else os.getenv("TOPICS", "")).strip()
    if not raw:
        return list(DEFAULT_TOPICS)

    default_map: Dict[str, TopicConfig] = {t.name.lower(): t for t in DEFAULT_TOPICS}
    result: List[TopicConfig] = []
    for part in raw.split(","):
        label = part.strip()
        if not label:
            continue
        existing = default_map.get(label.lower())
        if existing:
            result.append(existing)
        else:
            result.append(
                TopicConfig(
                    name=label,
                    youtube_query=f"{label} latest news",
                    reddit_query=label,
                    subreddits=["all"],
                    keywords=[w.lower() for w in label.split() if len(w) > 1],
                )
            )
    return result or list(DEFAULT_TOPICS)


@dataclass
class Settings:
    """Runtime settings loaded from environment variables."""

    youtube_api_key: str = field(default_factory=lambda: os.getenv("YOUTUBE_API_KEY", "").strip())
    reddit_client_id: str = field(default_factory=lambda: os.getenv("REDDIT_CLIENT_ID", "").strip())
    reddit_client_secret: str = field(
        default_factory=lambda: os.getenv("REDDIT_CLIENT_SECRET", "").strip()
    )
    reddit_user_agent: str = field(
        default_factory=lambda: os.getenv(
            "REDDIT_USER_AGENT", "SentimentAnalysisPipeline/1.0"
        ).strip()
    )
    powerbi_push_url: str = field(default_factory=lambda: os.getenv("POWERBI_PUSH_URL", "").strip())

    poll_interval_seconds: int = field(
        default_factory=lambda: max(5, _parse_int("POLL_INTERVAL_SECONDS", 60))
    )
    sentiment_engine: str = field(
        default_factory=lambda: os.getenv("SENTIMENT_ENGINE", "vader").strip().lower()
    )

    max_youtube_videos_per_topic: int = field(
        default_factory=lambda: max(1, _parse_int("MAX_YOUTUBE_VIDEOS_PER_TOPIC", 3))
    )
    max_youtube_comments_per_video: int = field(
        default_factory=lambda: max(1, _parse_int("MAX_YOUTUBE_COMMENTS_PER_VIDEO", 25))
    )
    max_reddit_posts_per_topic: int = field(
        default_factory=lambda: max(1, _parse_int("MAX_REDDIT_POSTS_PER_TOPIC", 5))
    )
    max_reddit_comments_per_post: int = field(
        default_factory=lambda: max(1, _parse_int("MAX_REDDIT_COMMENTS_PER_POST", 15))
    )

    api_host: str = field(default_factory=lambda: os.getenv("API_HOST", "127.0.0.1").strip())
    api_port: int = field(default_factory=lambda: _parse_int("API_PORT", 8000))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").strip().upper())

    db_path: Path = DATA_DIR / "sentiment.db"
    comments_csv_path: Path = DATA_DIR / "comments_for_powerbi.csv"
    topic_summary_csv_path: Path = DATA_DIR / "topic_summary.csv"
    hourly_trends_csv_path: Path = DATA_DIR / "hourly_trends.csv"

    # Standard VADER compound thresholds
    positive_threshold: float = 0.05
    negative_threshold: float = -0.05

    topics: List[TopicConfig] = field(default_factory=build_topics)

    @property
    def has_youtube_credentials(self) -> bool:
        return bool(self.youtube_api_key)

    @property
    def has_reddit_credentials(self) -> bool:
        return bool(self.reddit_client_id and self.reddit_client_secret)

    @property
    def has_powerbi_push_url(self) -> bool:
        return bool(self.powerbi_push_url)
