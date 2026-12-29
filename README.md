# Priya Job Automation

This repository contains two Python workflows:

1. **Job scraping** — collects job postings, filters and ranks them, and creates an Excel tracker.
2. **Resume generation** — reads tailored LaTeX from the tracker and compiles individual PDF resumes.

Both workflows use **one shared Python virtual environment (`.venv`) and one root-level `requirements.txt`**. Do not create separate virtual environments inside `job-scraping/` or `resume-generator/`.

---

## Project structure

```text
priya-job-automation/
├── .venv/                         # One shared virtual environment (created locally)
├── requirements.txt               # Dependencies for both workflows
├── setup_mac.sh                   # One-time macOS setup
├── README.md                      # This guide
│
├── job-scraping/
│   ├── config/
│   ├── common/
│   ├── linkedin/
│   ├── naukri/
│   ├── indeed/
│   ├── jobs/                      # Scraper output
│   └── run_all.py
│
└── resume-generator/
    ├── input/                     # Put the Excel tracker here
    ├── resumes/                   # Generated .tex files
    ├── pdfs/                      # Compiled PDFs
    ├── logs/
    ├── generate_resumes.py
    └── rename_resumes.py          # Optional macOS + Apple Numbers utility
```

Generated folders and files may be created the first time you run the relevant script.

---

## 1. Prerequisites

- Python 3.10 or newer
- macOS for the included `setup_mac.sh` helper
- Chromium installed through Playwright
- MacTeX or another TeX Live distribution for PDF compilation
- Poppler (`pdfinfo`) if you want the script to verify that each PDF is exactly one page
- Apple Numbers only if you use `rename_resumes.py`

Check Python:

```bash
python3 --version
```

### Install system tools on macOS

Install MacTeX for `pdflatex`. For PDF page-count validation, install Poppler:

```bash
brew install poppler
```

After installing MacTeX, ensure `pdflatex` is available:

```bash
which pdflatex
pdflatex --version
```

And check Poppler:

```bash
which pdfinfo
pdfinfo -v
```

---

## 2. Create the ONE shared virtual environment

Run these commands **once from the repository root** (`priya-job-automation/`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Alternatively, on macOS, run the setup script from any directory:

```bash
./setup_mac.sh
```

The script creates `.venv` at the repository root if it does not already exist, installs the shared dependencies, and installs Playwright Chromium.

### Activate the same environment in future terminal sessions

Whenever you open a new terminal, go to the repository root and activate the existing environment:

```bash
cd /path/to/priya-job-automation
source .venv/bin/activate
```

You do **not** need to recreate `.venv` or reinstall packages each time.

To leave the environment:

```bash
deactivate
```

### Windows activation

If using Windows, create the environment with `py -m venv .venv`, install the same root `requirements.txt`, and activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Install Playwright Chromium after activating:

```powershell
python -m playwright install chromium
```

---

## 3. Workflow A — scrape jobs and create the Excel tracker

Make sure the shared `.venv` is activated, then run from the repository root:

```bash
python job-scraping/run_all.py
```

The scraper uses the existing configuration in:

```text
job-scraping/config/job_search.json
```

The common processing pipeline performs the configured job collection, deduplication, experience filtering, ranking, and Excel/JSON generation.

Expected output location:

```text
job-scraping/jobs/
├── job-tracker.xlsx
└── jobs.json
```

The Excel tracker includes these columns:

```text
Rank
Source
Title
Company
Location
Experience
Skills
Description
URL
Resume Prompt
```

**Current runner note:** In the uploaded version of `job-scraping/run_all.py`, the LinkedIn and Naukri execution blocks are commented out; Indeed is the only scraper currently enabled. The LinkedIn and Naukri scraper modules are present, but they will not run until those blocks are enabled in `run_all.py`.

---

## 4. Workflow B — generate resume PDFs

The resume generator expects the workbook at:

```text
resume-generator/input/job-tracker.xlsx
```

After the scraping workflow creates its tracker, copy it into the resume generator's input folder:

```bash
cp job-scraping/jobs/job-tracker.xlsx resume-generator/input/job-tracker.xlsx
```

The workbook must contain these columns:

- `Rank`
- `Tailored Resume .tex`

The `Tailored Resume .tex` cells should contain complete LaTeX documents. Generate or add those tailored LaTeX values before running the PDF generator.

Run:

```bash
python resume-generator/generate_resumes.py
```

Outputs are stored in:

```text
resume-generator/
├── resumes/    # One .tex file per job row
├── pdfs/       # Compiled PDF resumes
└── logs/       # Generation and error logs
```

The script checks that each LaTeX document has the expected document markers and compiles it with `pdflatex`. If `pdfinfo` is installed, it also checks the resulting PDF page count. If `pdfinfo` is missing, the script logs a warning and cannot verify the one-page requirement.

The PDF generator uses the same root `.venv`; do not create another environment under `resume-generator/`.

---

## 5. Optional — renumber PDFs and update Apple Numbers

`resume-generator/rename_resumes.py` is a separate macOS utility. It requires:

- macOS
- Apple Numbers installed
- A `.numbers` tracker file beside `rename_resumes.py`
- The PDFs in `resume-generator/pdfs/`

Run it from the repository root with the shared environment activated:

```bash
python resume-generator/rename_resumes.py
```

It displays the proposed renaming and asks for confirmation before making changes. It creates a backup of the Numbers file before updating it.

---

## 6. Important notes

- **One environment:** create `.venv` only at the repository root.
- **One dependency file:** install from the root `requirements.txt` for both workflows.
- **Run from the root:** use the commands shown above so paths and output locations stay predictable.
- **Secrets:** do not commit passwords, cookies, session data, API keys, or `.env` files.
- **Job site access:** respect each site's terms, rate limits, login requirements, and verification challenges. Do not bypass CAPTCHA, OTP, or other security checks.
- **Resume accuracy:** review generated resumes before applying. Do not add technologies, responsibilities, or achievements that are not supported by the source resume.
- **Application automation:** this uploaded project archive does not contain a `job-application-bot/` directory, so this guide does not describe or claim that an application bot is included.

---

## Troubleshooting

### `ModuleNotFoundError`

Confirm the root environment is active:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Playwright cannot find Chromium

```bash
python -m playwright install chromium
```

### `pdflatex` not found

Install MacTeX/TeX Live and verify:

```bash
which pdflatex
```

### PDF page count is not checked

Install Poppler:

```bash
brew install poppler
```

Then verify:

```bash
which pdfinfo
```

### Resume generator cannot find the Excel file

Confirm the workbook is named exactly `job-tracker.xlsx` and is located at:

```text
resume-generator/input/job-tracker.xlsx
```

### Scraper returns no jobs

Check the search roles, locations, experience settings, source configuration, login/session state, and whether the job site has changed its page structure.
