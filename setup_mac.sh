#!/bin/bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

if [ ! -d "$PROJECT_ROOT/.venv" ]; then
    python3 -m venv "$PROJECT_ROOT/.venv"
fi

source "$PROJECT_ROOT/.venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$PROJECT_ROOT/requirements.txt"
python -m playwright install chromium

echo
echo "Setup complete."
echo "Activate with: source "$PROJECT_ROOT/.venv/bin/activate""
echo "Run job scraping with: python job-scraping/run_all.py"
echo "Run resume generation with: python resume-generator/generate_resumes.py"
