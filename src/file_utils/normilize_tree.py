#!/usr/bin/env python3
"""
normalize_tree.py — recursively normalize folder and file names.

Features
- Renames BOTH folders and files (not the root itself).
- Styles:
    * snake (default): example_file.pdf
    * title:           Example_File.pdf
- ASCII-only with custom transliteration (e.g., ß→ss, ä→ae, ö→oe, ü→ue, æ→ae, œ→oe, ñ→n, ç→c, …).
- File extensions filter (default: pdf). Repeat --ext or use comma lists.
- Lowercases file extensions.
- Avoids collisions by appending _1, _2, ...
- Actually renames by default; pass --dry-run to preview.
- Optional: include hidden files/folders.

Usage
  python normalize_tree.py .
  python normalize_tree.py . --dry-run
  python normalize_tree.py /path --ext pdf --ext docx,jpg --style title
  python normalize_tree.py . --include-hidden
"""

from __future__ import annotations
import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable, Set, Tuple, Dict

# Replace any run of non a-z0-9 with underscores
NON_ALNUM = re.compile(r"[^a-z0-9]+")

# Common transliteration map (extend as needed)
TRANSLIT_MAP: Dict[str, str] = {
    # German
    "ß": "ss", "ẞ": "SS",
    "ä": "ae", "Ä": "Ae",
    "ö": "oe", "Ö": "Oe",
    "ü": "ue", "Ü": "Ue",
    # French / Latin ligatures
    "œ": "oe", "Œ": "Oe",
    "æ": "ae", "Æ": "Ae",
    # Nordic
    "å": "a",  "Å": "A",
    "ø": "o",  "Ø": "O",
    "ð": "d",  "Ð": "D",
    "þ": "th", "Þ": "Th",
    # Spanish / Portuguese
    "ñ": "n",  "Ñ": "N",
    "ç": "c",  "Ç": "C",
    # Optional symbol words
    "&": "and",
    "@": "at",
    "+": "plus",
}

def parse_extensions(values: Iterable[str]) -> Set[str]:
    """Parse --ext entries (repeated or comma-separated) into a set like {'.pdf', '.docx'}."""
    exts: Set[str] = set()
    for v in values:
        for piece in str(v).split(","):
            piece = piece.strip().lstrip(".").lower()
            if piece:
                exts.add("." + piece)
    return exts or {".pdf"}

def transliterate(s: str) -> str:
    """Apply custom map first, then strip diacritics to ASCII."""
    if any(ch in s for ch in TRANSLIT_MAP):
        s = "".join(TRANSLIT_MAP.get(ch, ch) for ch in s)
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ascii", "ignore").decode("ascii")
    return s

def normalize_token(token: str, style: str = "snake") -> str:
    """Normalize a filename/folder token according to style."""
    t = transliterate(token)
    if style == "snake":
        t = t.lower()
    # Replace non-alphanumeric with underscores
    t = NON_ALNUM.sub("_", t)
    t = t.strip("_")
    t = re.sub(r"_+", "_", t)
    if not t:
        t = "item"
    if style == "title":
        t = "_".join(w.capitalize() for w in t.split("_"))
    return t

def unique_path(directory: Path, stem: str, ext: str = "") -> Path:
    """Return a unique path in directory for stem(+ext), adding _1, _2, ... on collision."""
    candidate = directory / f"{stem}{ext}"
    if not candidate.exists():
        return candidate
    i = 1
    while True:
        alt = directory / f"{stem}_{i}{ext}"
        if not alt.exists():
            return alt
        i += 1

def plan_dir_rename(dir_path: Path, style: str) -> Tuple[Path, Path] | None:
    parent = dir_path.parent
    new_name = normalize_token(dir_path.name, style=style)
    if new_name == dir_path.name:
        return None
    target = unique_path(parent, new_name)
    if target == dir_path:
        return None
    return (dir_path, target)

def plan_file_rename(file_path: Path, style: str) -> Tuple[Path, Path] | None:
    parent = file_path.parent
    stem_new = normalize_token(file_path.stem, style=style)
    ext_new = file_path.suffix.lower()
    target = unique_path(parent, stem_new, ext_new)
    if target == file_path:
        return None
    return (file_path, target)

def main():
    ap = argparse.ArgumentParser(description="Recursively normalize folder and file names.")
    ap.add_argument("root", type=Path, help="Root directory to scan (root itself is not renamed).")
    ap.add_argument("--ext", "-e", action="append", default=["pdf"],
                    help="File extensions to include (repeat or comma-separated). Default: pdf")
    ap.add_argument("--style", choices=["snake", "title"], default="snake",
                    help="Naming style: 'snake' → example_file.pdf (default), 'title' → Example_File.pdf")
    ap.add_argument("--dry-run", action="store_true",
                    help="Preview changes without renaming.")
    ap.add_argument("--include-hidden", action="store_true",
                    help="Include hidden files/folders (those starting with '.').")
    args = ap.parse_args()

    root: Path = args.root.resolve()
    if not root.exists() or not root.is_dir():
        print(f"Error: {root} is not a directory.", file=sys.stderr)
        sys.exit(2)

    exts = parse_extensions(args.ext)

    # 1) PLAN directory renames (deepest-first later)
    dir_plans: list[Tuple[Path, Path]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        if not args.include_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        current = Path(dirpath)
        if current != root:
            plan = plan_dir_rename(current, style=args.style)
            if plan:
                dir_plans.append(plan)

    # 2) APPLY directory renames (deepest first)
    dir_plans_sorted = sorted(dir_plans, key=lambda p: str(p[0]).count(os.sep), reverse=True)

    renamed_dirs = 0
    if dir_plans_sorted:
        print(f"Directories to rename: {len(dir_plans_sorted)}")
        for src, dst in dir_plans_sorted:
            rel_src = src.relative_to(root) if src.is_relative_to(root) else src
            rel_dst = dst.relative_to(root) if dst.is_relative_to(root) else dst
            print(f"  [DIR]  {rel_src}  -->  {rel_dst}")
        if not args.dry_run:
            for src, dst in dir_plans_sorted:
                try:
                    src.rename(dst)
                    renamed_dirs += 1
                except OSError as e:
                    print(f"ERROR: Could not rename directory '{src}' → '{dst}': {e}", file=sys.stderr)
        else:
            print("Directory renames shown above (dry run).")

    # 3) PLAN file renames (walk the possibly-renamed tree now)
    total_files_matched = 0
    file_plans: list[Tuple[Path, Path]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        if not args.include_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            filenames = [f for f in filenames if not f.startswith(".")]
        current_dir = Path(dirpath)
        for fname in filenames:
            p = current_dir / fname
            if p.is_file() and p.suffix.lower() in exts:
                total_files_matched += 1
                plan = plan_file_rename(p, style=args.style)
                if plan:
                    file_plans.append(plan)

    renamed_files = 0
    if file_plans:
        print(f"Files to rename: {len(file_plans)} (matched {total_files_matched} with {', '.join(sorted(exts))})")
        for src, dst in file_plans:
            rel_src = src.relative_to(root)
            rel_dst = dst.relative_to(root)
            print(f"  [FILE] {rel_src}  -->  {rel_dst}")
        if not args.dry_run:
            for src, dst in sorted(file_plans, key=lambda t: len(str(t[0])), reverse=True):
                try:
                    src.rename(dst)
                    renamed_files += 1
                except OSError as e:
                    print(f"ERROR: Could not rename file '{src}' → '{dst}': {e}", file=sys.stderr)
        else:
            print("File renames shown above (dry run).")
    else:
        print(f"No files need renaming (matched {total_files_matched} with {', '.join(sorted(exts))}). ✅")

    # 4) Summary
    if args.dry_run:
        print("\nSummary: DRY RUN complete.")
    else:
        print(f"\nSummary: Renamed {renamed_dirs} directorie(s) and {renamed_files} file(s). ✅")

if __name__ == "__main__":
    main()
