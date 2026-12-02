#!/usr/bin/env python3
"""Build the published JSONL splits in data/ from the raw source files in raw/.

Usage:
    python3 scripts/build.py           # rebuild data/ and print statistics
    python3 scripts/build.py --check   # fail if data/ is not up to date

Only the Python standard library is required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
DATA = ROOT / "data"

TEST_SHARE = 5  # every 5th bucket -> 20 % of new questions go to the test split

COARSE = {
    "ABB": "ABBREVIATION",
    "DES": "DESCRIPTION",
    "ENT": "ENTITY",
    "HUM": "HUMAN",
    "LOC": "LOCATION",
    "NUM": "NUMERIC",
}

FINE = {
    "ABB": ["ABBREVIATION", "EXPRESSION"],
    "DES": ["DEFINITION", "DESCRIPTION", "MANNER", "REASON"],
    "ENT": ["ANIMAL", "BODY", "COLOR", "CREATIVE", "CURRENCY", "EVENT", "FOOD",
            "INSTRUMENT", "LANG", "LETTER", "MEDICINE", "OTHER", "PLANT", "PRODUCT",
            "RELIGION", "SPORT", "SUBSTANCE", "SYMBOL", "TECHNIQUE", "TERM",
            "VEHICLE", "WORD"],
    "HUM": ["DESCRIPTION", "GROUP", "INDIVIDUAL", "TITLE"],
    "LOC": ["CITY", "COUNTRY", "MOUNTAIN", "OTHER", "STATE"],
    "NUM": ["CODE", "COUNT", "DATE", "DISTANCE", "MONEY", "ORDER", "OTHER", "PERCENT",
            "PERIOD", "SPEED", "TEMP", "VOLSIZE", "WEIGHT"],
}
FINE_LABELS = {f"{p}_{s}" for p, subs in FINE.items() for s in subs}
REPRESENTATION_LABELS = {"FACT", "LIST", "PARAGRAPH"}

# Questions that carry two different labels in the 2015 answer-representation file.
# The label given here is the one kept.
REPRESENTATION_OVERRIDES = {
    "Was ist der Grund für Konrad Zuses Tod?": "FACT",
    "Aus welchem Grund muss man sich beim Meldeamt melden?": "PARAGRAPH",
    "Was ist der Grund für den Fall der Mauer?": "PARAGRAPH",
    "Was sind die Gründe für Kopfschmerzen?": "LIST",
    "Aus welchen Gründen wurde die Vorratsdatenspeicherung beschlossen?": "LIST",
}

HEADER = re.compile(r"^#\s+([A-Z]+(?:_[A-Z]+)?)\s*$")


class BuildError(Exception):
    pass


def clean(text: str) -> str:
    """Unicode-normalise and collapse whitespace; spelling is left untouched."""
    text = unicodedata.normalize("NFC", text).replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def key(text: str) -> str:
    """Normalised form used to detect duplicates."""
    text = clean(text).casefold()
    text = re.sub(r"[\"'“”„‚‘’«»]", "", text)
    return re.sub(r"[\s?!.]+$", "", text)


def bucket(text: str) -> int:
    return int(hashlib.sha1(key(text).encode("utf-8")).hexdigest(), 16) % TEST_SHARE


def read_hash_file(path: Path) -> list[tuple[str, str]]:
    """Read the 2015 format: one `question#LABEL` per line."""
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        question, sep, label = line.rpartition("#")
        if not sep:
            raise BuildError(f"{path}:{n}: missing '#LABEL'")
        rows.append((clean(question), label.strip()))
    return rows


def read_section_file(path: Path) -> list[tuple[str, str]]:
    """Read the 2026 format: `# LABEL` headers followed by one question per line."""
    rows, label = [], None
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("#"):
            m = HEADER.match(line)
            if m:
                label = m.group(1)
            continue
        if label is None:
            raise BuildError(f"{path}:{n}: question before first '# LABEL' header")
        rows.append((clean(line), label))
    return rows


def validate(rows, allowed, origin):
    for question, label in rows:
        if label not in allowed:
            raise BuildError(f"{origin}: unknown label {label!r} for {question!r}")
        if "#" in question or len(question) < 8:
            raise BuildError(f"{origin}: malformed question {question!r}")


class Collector:
    """Collects questions, drops duplicates and records what was dropped."""

    def __init__(self):
        self.seen: dict[str, tuple[str, str]] = {}
        self.dropped: Counter = Counter()

    def add(self, split, rows, source, out, make_record):
        for question, label in rows:
            k = key(question)
            if k in self.seen:
                self.dropped[(source, split, "duplicate of " + self.seen[k][0])] += 1
                continue
            self.seen[k] = (f"{source}/{split}", label)
            out[split].append(make_record(question, label, source))


def build_answer_type():
    out = {"train": [], "test": []}
    col = Collector()

    def record(question, label, source):
        prefix = label.split("_", 1)[0]
        return {"question": question, "coarse": COARSE[prefix], "fine": label, "source": source}

    # 2015: the original test split is added first so it wins over train overlaps.
    for split in ("test", "train"):
        rows = []
        for path in sorted((RAW / "2015" / "answer_type" / split).glob("*.txt")):
            part = read_hash_file(path)
            validate(part, FINE_LABELS, path)
            rows += part
        col.add(split, rows, "2015", out, record)

    # 2026: deterministic hash split.
    rows = []
    for path in sorted((RAW / "2026" / "answer_type").glob("*.txt")):
        part = read_section_file(path)
        validate(part, FINE_LABELS, path)
        rows += part
    col.add("test", [r for r in rows if bucket(r[0]) == 0], "2026", out, record)
    col.add("train", [r for r in rows if bucket(r[0]) != 0], "2026", out, record)
    return out, col


def build_answer_representation():
    out = {"train": [], "test": []}
    col = Collector()

    def record(question, label, source):
        return {"question": question, "label": label, "source": source}

    path = RAW / "2015" / "answer_representation" / "questions.txt"
    rows = []
    for question, label in read_hash_file(path):
        rows.append((question, REPRESENTATION_OVERRIDES.get(question, label)))
    validate(rows, REPRESENTATION_LABELS, path)
    path = RAW / "2026" / "answer_representation" / "questions.txt"
    new = read_section_file(path)
    validate(new, REPRESENTATION_LABELS, path)

    for source, part in (("2015", rows), ("2026", new)):
        col.add("test", [r for r in part if bucket(r[0]) == 0], source, out, record)
        col.add("train", [r for r in part if bucket(r[0]) != 0], source, out, record)
    return out, col


def render(task: str, splits: dict) -> dict[Path, str]:
    files = {}
    for split, records in splits.items():
        lines = []
        for i, rec in enumerate(records, 1):
            rec = {"id": f"{task}-{split}-{i:05d}", **rec}
            lines.append(json.dumps(rec, ensure_ascii=False))
        files[DATA / task / f"{split}.jsonl"] = "\n".join(lines) + "\n"
    return files


def stats(name, splits, field):
    print(f"\n## {name}\n")
    labels = sorted({r[field] for s in splits.values() for r in s})
    print("| Label | train | test | total |\n|---|---:|---:|---:|")
    for label in labels:
        tr = sum(r[field] == label for r in splits["train"])
        te = sum(r[field] == label for r in splits["test"])
        print(f"| {label} | {tr} | {te} | {tr + te} |")
    tr, te = len(splits["train"]), len(splits["test"])
    print(f"| **Summe** | **{tr}** | **{te}** | **{tr + te}** |")
    by_source = Counter(r["source"] for s in splits.values() for r in s)
    print("\nnach Quelle: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_source.items())))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify data/ is up to date")
    parser.add_argument("--quiet", action="store_true", help="do not print statistics")
    args = parser.parse_args()

    try:
        at, at_col = build_answer_type()
        ar, ar_col = build_answer_representation()
    except BuildError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    files = {**render("answer_type", at), **render("answer_representation", ar)}

    if args.check:
        stale = [p for p, c in files.items() if not p.exists() or p.read_text(encoding="utf-8") != c]
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT)}", file=sys.stderr)
        return 1 if stale else 0

    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    if not args.quiet:
        for name, col in (("answer_type", at_col), ("answer_representation", ar_col)):
            for (source, split, reason), n in sorted(col.dropped.items()):
                print(f"[{name}] dropped {n} from {source}/{split}: {reason}", file=sys.stderr)
        stats("Answer Type (coarse)", at, "coarse")
        stats("Answer Type (fine)", at, "fine")
        stats("Answer Representation", ar, "label")
    return 0


if __name__ == "__main__":
    sys.exit(main())
