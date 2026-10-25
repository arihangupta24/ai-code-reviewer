#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
case "${1:-backend}" in
  frontend) cd frontend; exec npm run dev ;;
  test) exec backend/.venv/bin/python -m pytest ;;
  backend) exec backend/.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --http h11 --loop asyncio ;;
  *) echo "Usage: sh run.sh [backend|frontend|test]"; exit 1 ;;
esac
