#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
if [ ! -f backend/.env ]; then
    cp .env.example backend/.env
fi
echo "Set JWT_SECRET, GEMINI_API_KEY and GEMINI_MODEL in backend/.env."
echo "Then run cd backend && python3 app.py"
