#!/usr/bin/env python3
"""Renumber resume PDFs and matching numeric IDs in column A of Apple Numbers.

Expected layout:
    resume-counter/
      rename_resumes.py
      job-tracker.numbers
      pdfs/
        Resume_Name(101).pdf
        Another_Resume(105).pdf

Requires macOS with Apple Numbers installed. Python uses osascript/AppleScript
as a bridge; the Numbers document stays in .numbers format.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PDF_DIR = ROOT / "pdfs"
NUMBERS_FILE = ROOT / "job-tracker.numbers"
if not NUMBERS_FILE.is_file():
    # Accept a uniquely named uploaded/exported tracker such as job-tracker(10).numbers.
    candidates = [
        p for p in ROOT.glob("*.numbers")
        if ".backup_" not in p.name
    ]
    if len(candidates) == 1:
        NUMBERS_FILE = candidates[0]
TRACKER_COLUMN = 1  # Column A
SHEET_INDEX = 1     # First sheet in the Numbers document
TABLE_INDEX = 1     # First table on that sheet
SUFFIX_RE = re.compile(r"\((\d+)\)(?=\.pdf$)", re.IGNORECASE)


def get_old_id(filename: str) -> int:
    match = SUFFIX_RE.search(filename)
    if not match:
        raise ValueError(
            f"PDF name does not end with a numeric ID in parentheses: {filename}\n"
            "Expected something like Resume_Name(101).pdf"
        )
    return int(match.group(1))


def run_applescript(script: str) -> str:
    """Run AppleScript through macOS osascript and return its standard output."""
    try:
        result = subprocess.run(
            ["osascript", "-"], input=script, text=True,
            capture_output=True, check=False,
        )
    except FileNotFoundError:
        raise RuntimeError("This script requires macOS because 'osascript' was not found.")
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "Unknown AppleScript error"
        raise RuntimeError(detail)
    return result.stdout.rstrip("\n")


def applescript_path(path: Path) -> str:
    # AppleScript string literal escaping.
    return str(path.resolve()).replace("\\", "\\\\").replace('"', '\\"')


def read_column_a() -> dict[int, int]:
    """Return {numeric_id: row_number} from column A of first table/sheet."""
    file_path = applescript_path(NUMBERS_FILE)
    script = f'''set filePath to "{file_path}"
tell application "Numbers"
    set theDoc to open (POSIX file filePath)
    tell theDoc
        tell sheet {SHEET_INDEX}
            tell table {TABLE_INDEX}
                set rowCount to count of rows
                set outputText to ""
                repeat with rowNumber from 1 to rowCount
                    set cellValue to value of cell {TRACKER_COLUMN} of row rowNumber
                    if cellValue is not missing value then
                        set cellText to cellValue as text
                        set outputText to outputText & (rowNumber as text) & tab & cellText & linefeed
                    end if
                end repeat
            end tell
        end tell
    end tell
end tell
return outputText
'''
    output = run_applescript(script)
    row_by_id: dict[int, int] = {}
    duplicates: set[int] = set()
    for line in output.splitlines():
        if "\t" not in line:
            continue
        row_text, value_text = line.split("\t", 1)
        value_text = value_text.strip()
        # Ignore headers and other non-numeric cells; only numeric IDs in A map.
        if not re.fullmatch(r"\d+(?:\.0+)?", value_text):
            continue
        old_id = int(float(value_text))
        if old_id in row_by_id:
            duplicates.add(old_id)
        row_by_id[old_id] = int(row_text)
    if duplicates:
        raise RuntimeError(
            "Duplicate numeric IDs found in Numbers column A: "
            + ", ".join(map(str, sorted(duplicates)))
        )
    return row_by_id


def update_numbers(row_updates: list[tuple[int, int]]) -> None:
    """Set column A cells to new IDs and save the Numbers document."""
    file_path = applescript_path(NUMBERS_FILE)
    set_commands = "\n".join(
        f"set value of cell {TRACKER_COLUMN} of row {row} to {new_id}"
        for row, new_id in row_updates
    )
    script = f'''set filePath to "{file_path}"
tell application "Numbers"
    set theDoc to open (POSIX file filePath)
    tell theDoc
        tell sheet {SHEET_INDEX}
            tell table {TABLE_INDEX}
                {set_commands}
            end tell
        end tell
        save
    end tell
end tell
return "OK"
'''
    run_applescript(script)


def main() -> int:
    if sys.platform != "darwin":
        print("ERROR: This version requires macOS and the Apple Numbers application.")
        return 1
    if not PDF_DIR.is_dir():
        print(f"ERROR: PDF folder not found: {PDF_DIR}")
        return 1
    if not NUMBERS_FILE.is_file():
        print(f"ERROR: Numbers tracker not found: {NUMBERS_FILE}")
        print("Place your .numbers file beside rename_resumes.py. If it is not named job-tracker.numbers, keep only one .numbers tracker in this folder.")
        return 1

    pdfs = [p for p in PDF_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"]
    if not pdfs:
        print(f"No PDF files found in {PDF_DIR}")
        return 0

    try:
        ordered = sorted(
            ((get_old_id(p.name), p) for p in pdfs),
            key=lambda item: (item[0], item[1].name.lower()),
        )
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    old_ids = [old_id for old_id, _ in ordered]
    if len(old_ids) != len(set(old_ids)):
        print("ERROR: Two or more PDFs have the same numeric ID. Resolve duplicates first.")
        return 1

    try:
        row_by_id = read_column_a()
    except Exception as exc:
        print(f"ERROR: Could not read Numbers column A: {exc}")
        print("Make sure Numbers is installed and allow Terminal/Python to control Numbers if macOS asks.")
        return 1

    plans: list[tuple[int, Path, int, str, int]] = []
    missing: list[str] = []
    for new_id, (old_id, pdf_path) in enumerate(ordered, start=1):
        row = row_by_id.get(old_id)
        if row is None:
            missing.append(f"{pdf_path.name} (old ID {old_id})")
            continue
        new_name = SUFFIX_RE.sub(f"({new_id})", pdf_path.name)
        plans.append((old_id, pdf_path, row, new_name, new_id))

    if missing:
        print("ERROR: Could not find matching numeric IDs in Numbers column A:")
        for item in missing:
            print(f"  - {item}")
        print("No files or spreadsheet cells were changed. Check the IDs in column A.")
        return 1

    print("\nPlanned changes (sorted by existing numeric ID):")
    for old_id, path, row, new_name, new_id in plans:
        print(f"  {path.name} -> {new_name} | Numbers row {row}, A{row}: {old_id} -> {new_id}")

    answer = input("\nProceed with renaming PDFs and updating Numbers? [y/N]: ").strip().lower()
    if answer not in {"y", "yes"}:
        print("Cancelled. Nothing was changed.")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    numbers_backup = NUMBERS_FILE.with_name(
        f"{NUMBERS_FILE.stem}.backup_{stamp}{NUMBERS_FILE.suffix}"
    )
    try:
        shutil.copy2(NUMBERS_FILE, numbers_backup)
    except Exception as exc:
        print(f"ERROR: Could not create Numbers backup: {exc}")
        return 1

    # Stage all PDFs before assigning final names to prevent rename collisions.
    staged: list[tuple[Path, Path, Path]] = []
    try:
        for index, (_, original, _, new_name, _) in enumerate(plans, start=1):
            temp = PDF_DIR / f".__resume_renumber_tmp_{stamp}_{index}.pdf"
            final = PDF_DIR / new_name
            if final.exists() and final != original:
                if final not in [item[1] for item in plans]:
                    raise FileExistsError(f"Destination already exists: {final.name}")
            original.rename(temp)
            staged.append((original, temp, final))

        for _, temp, final in staged:
            if final.exists():
                raise FileExistsError(f"Destination unexpectedly exists: {final.name}")
            temp.rename(final)

        update_numbers([(row, new_id) for _, _, row, _, new_id in plans])

    except Exception as exc:
        print(f"ERROR during update: {exc}")
        # Best-effort PDF rollback.
        rollback_items: list[tuple[Path, Path]] = []
        for index, (original, temp, final) in enumerate(reversed(staged), start=1):
            current = final if final.exists() else temp if temp.exists() else None
            if current is not None:
                rollback_temp = PDF_DIR / f".__resume_rollback_{stamp}_{index}.pdf"
                try:
                    current.rename(rollback_temp)
                    rollback_items.append((rollback_temp, original))
                except Exception as rollback_exc:
                    print(f"WARNING: Could not stage rollback for {original.name}: {rollback_exc}")
        for rollback_temp, original in rollback_items:
            try:
                rollback_temp.rename(original)
            except Exception as rollback_exc:
                print(f"WARNING: Could not restore {original.name}: {rollback_exc}")
        # Restore the original Numbers file backup if the Numbers save partially succeeded.
        try:
            shutil.copy2(numbers_backup, NUMBERS_FILE)
        except Exception as rollback_exc:
            print(f"WARNING: Could not restore Numbers backup: {rollback_exc}")
        return 1

    print("\nSuccess! PDFs and Numbers column A have been renumbered from 1.")
    print(f"Numbers backup: {numbers_backup.name}")
    print("The original Numbers document remains in .numbers format.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
