"""CLI entry point; deliberately independent of the FastAPI app."""

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from src.features.database_demo.generator import (
    DEFAULT_OUTPUT,
    DemoConfig,
    generate_database,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a synthetic SQLite demo database"
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--start", type=datetime.fromisoformat, default=DemoConfig.start
    )
    parser.add_argument("--end", type=datetime.fromisoformat, default=DemoConfig.end)
    parser.add_argument("--interval-seconds", type=int, default=60)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    try:
        output = generate_database(
            args.output,
            DemoConfig(args.start, args.end, args.interval_seconds, args.seed),
        )
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Demo generation failed: {error}\n")
    print(f"Created synthetic SQLite demo: {output}")
    print("Nine source tables; no SQL Server connection was attempted or verified.")


if __name__ == "__main__":
    main()
