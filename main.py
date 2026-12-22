"""CLI entrypoint for the Real-Time Social Media Sentiment Analysis pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
import threading

from config import Settings, build_topics
from src.pipeline import SentimentPipeline


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Real-Time YouTube & Reddit Sentiment Analysis Pipeline for Power BI"
    )
    parser.add_argument(
        "--mode",
        choices=["once", "live", "demo"],
        default="demo",
        help="once: single fetch cycle | live: continuous polling | demo: simulated real-time stream",
    )
    parser.add_argument(
        "--source",
        choices=["both", "youtube", "reddit", "demo"],
        default=None,
        help="Data source override (defaults to 'demo' in demo mode, 'both' otherwise).",
    )
    parser.add_argument(
        "--topics",
        type=str,
        default=None,
        help='Comma-separated topics override, e.g. "Artificial Intelligence,Gaming,Crypto"',
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=None,
        help="Polling interval in seconds for continuous modes.",
    )
    parser.add_argument(
        "--cycles",
        type=int,
        default=None,
        help="Number of cycles to run (default: 1 for demo unless --serve/interval specified, infinite for live).",
    )
    parser.add_argument(
        "--engine",
        choices=["vader", "roberta"],
        default=None,
        help="Sentiment analysis engine override (default from .env or 'vader').",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start FastAPI server so Power BI Desktop can connect via Get Data -> Web.",
    )
    parser.add_argument(
        "--with-api",
        action="store_true",
        help="Run the FastAPI server in the background alongside the live/demo pipeline.",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Re-export Power BI CSV files from SQLite database and exit.",
    )
    parser.add_argument(
        "--spread-hours",
        type=int,
        default=24,
        help="In demo mode, spread initial comment timestamps over the last N hours for trend charts.",
    )
    return parser.parse_args()


def _start_api_server(settings: Settings) -> None:
    import uvicorn
    from src.api import create_app

    app = create_app(settings)
    uvicorn.run(app, host=settings.api_host, port=settings.api_port, log_level="info")


def main() -> int:
    args = parse_args()
    settings = Settings()
    if args.topics:
        settings.topics = build_topics(args.topics)
    if args.engine:
        settings.sentiment_engine = args.engine

    configure_logging(settings.log_level)
    logger = logging.getLogger("main")

    pipeline = SentimentPipeline(settings)

    if args.export:
        paths = pipeline.storage.export_powerbi_csvs(
            comments_csv=settings.comments_csv_path,
            topic_summary_csv=settings.topic_summary_csv_path,
            hourly_trends_csv=settings.hourly_trends_csv_path,
            include_demo=True,
        )
        logger.info("Export complete: %s", {k: str(v) for k, v in paths.items()})
        return 0

    if args.serve and not args.with_api:
        logger.info(
            "Starting Power BI Web API & Live Preview at http://%s:%d",
            settings.api_host,
            settings.api_port,
        )
        _start_api_server(settings)
        return 0

    source = args.source or ("demo" if args.mode == "demo" else "both")

    if source in ("youtube", "reddit", "both") and args.mode != "demo":
        if source in ("youtube", "both") and not settings.has_youtube_credentials:
            logger.warning("YOUTUBE_API_KEY missing in .env — YouTube collection will be skipped.")
        if source in ("reddit", "both") and not settings.has_reddit_credentials:
            logger.warning(
                "REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET missing in .env — Reddit collection will be skipped."
            )
        if (
            source == "both"
            and not settings.has_youtube_credentials
            and not settings.has_reddit_credentials
        ):
            logger.error(
                "No YouTube or Reddit API keys configured. Copy .env.example to .env and add keys, "
                "or run with '--mode demo' to test immediately."
            )
            return 1

    if args.with_api:
        api_thread = threading.Thread(target=_start_api_server, args=(settings,), daemon=True)
        api_thread.start()
        logger.info(
            "FastAPI server started in background at http://%s:%d",
            settings.api_host,
            settings.api_port,
        )

    if args.mode == "once":
        report = pipeline.run_cycle(source=source, spread_hours=0)
        logger.info("Single cycle complete: %s", report)
        return 0

    if args.mode == "demo":
        cycles = args.cycles if args.cycles is not None else 1
        interval = args.interval if args.interval is not None else 5
        if cycles == 1 and not args.with_api:
            pipeline.run_cycle(source="demo", spread_hours=args.spread_hours)
        else:
            pipeline.run_continuous(
                source="demo",
                interval_seconds=interval,
                max_cycles=None if args.with_api and args.cycles is None else cycles,
            )
        return 0

    # live mode
    pipeline.run_continuous(
        source=source,
        interval_seconds=args.interval,
        max_cycles=args.cycles,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
