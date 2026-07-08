#!/usr/bin/env python3

# python .\tools\build_process_platform_doc.py
# output: .\out\process-platform-doc.md

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path


DEFAULT_OUTPUT_NAME = "process-platform-doc.md"
DEFAULT_OUTPUT_DIR = "out"

FILE_ORDER = {
    "home.md": 0,
    "architecture.md": 10,
    "pluginbuild.md": 20,
    "runningplatform.md": 30,
}

SKIPPED_DIRS = {".git", "out"}


def natural_key(value: str) -> tuple[object, ...]:
    parts = re.split(r"(\d+)", value.casefold())
    return tuple(int(part) if part.isdigit() else part for part in parts)


def markdown_sort_key(path: Path, docs_root: Path) -> tuple[object, ...]:
    relative_path = path.relative_to(docs_root).as_posix()
    return (FILE_ORDER.get(relative_path.casefold(), 900), natural_key(relative_path))


def collect_markdown_files(docs_root: Path, output_path: Path) -> list[Path]:
    files: list[Path] = []
    resolved_output = output_path.resolve()

    for path in docs_root.rglob("*.md"):
        if not path.is_file():
            continue

        if path.resolve() == resolved_output:
            continue

        relative_parts = path.relative_to(docs_root).parts
        if any(part.casefold() in SKIPPED_DIRS for part in relative_parts[:-1]):
            continue

        files.append(path)

    files.sort(key=lambda item: markdown_sort_key(item, docs_root))
    return files


def read_non_empty_text(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        return None

    return text.strip()


def format_generated_at(value: str | None) -> str:
    if value is None:
        return datetime.now().astimezone().isoformat(timespec="seconds")

    parsed_value = value.strip()
    if not parsed_value:
        raise ValueError("Cas generovani nesmi byt prazdny.")

    if parsed_value.endswith("Z"):
        parsed_value = parsed_value[:-1] + "+00:00"

    parsed_datetime = datetime.fromisoformat(parsed_value)
    if parsed_datetime.tzinfo is None:
        parsed_datetime = parsed_datetime.astimezone()

    return parsed_datetime.isoformat(timespec="seconds")


def build_document(root: Path, output_path: Path, generated_at: str | None) -> tuple[int, int]:
    markdown_files = collect_markdown_files(root, output_path)
    if not markdown_files:
        raise RuntimeError(f"Nebyly nalezeny zadne markdown soubory v {root}.")

    included_count = 0
    skipped_empty_count = 0
    chunks: list[str] = [f"Build date: {format_generated_at(generated_at)}", ""]

    for path in markdown_files:
        text = read_non_empty_text(path)
        if text is None:
            skipped_empty_count += 1
            continue

        relative_path = path.relative_to(root).as_posix()
        chunks.append(f"=== {relative_path} ===")
        chunks.append("")
        chunks.append(text)
        chunks.append("")
        included_count += 1

    if included_count == 0:
        raise RuntimeError("Vsechny nalezene markdown soubory jsou prazdne.")

    output_path.write_text("\n".join(chunks).rstrip() + "\n", encoding="utf-8")
    return included_count, skipped_empty_count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Slouci markdown dokumentaci Process Platform do jednoho souboru."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Korenovy adresar wiki projektu. Vychozi hodnota je nadrazeny adresar slozky tools.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help=f"Vystupni soubor. Vychozi hodnota je {DEFAULT_OUTPUT_DIR}/{DEFAULT_OUTPUT_NAME} v koreni projektu.",
    )
    parser.add_argument(
        "--generated-at",
        default=None,
        help="Cas generovani ve formatu ISO 8601. Bez hodnoty se pouzije aktualni lokalni cas.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Korenovy adresar neexistuje: {root}")

    output_path = args.output if args.output is not None else root / DEFAULT_OUTPUT_DIR / DEFAULT_OUTPUT_NAME
    if not output_path.is_absolute():
        output_path = root / output_path
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    included_count, skipped_empty_count = build_document(root, output_path, args.generated_at)
    print(f"Vytvoreno: {output_path}")
    print(f"Zahrnuto markdown souboru: {included_count}")
    print(f"Preskoceno prazdnych souboru: {skipped_empty_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
