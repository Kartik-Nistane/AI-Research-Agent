from __future__ import annotations

import argparse

import uvicorn

from .api import app


def start_server(host: str = "127.0.0.1", port: int = 5000) -> None:
    uvicorn.run(app, host=host, port=port, log_level="info")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the ResearchFlow API server")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface for the API server")
    parser.add_argument("--port", type=int, default=5000, help="Port for the API server")
    args = parser.parse_args()
    start_server(host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
