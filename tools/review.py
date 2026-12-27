"""Independent translation reviews through the review agent (docs/decisions.md D7), one run per chapter file.

    python -X utf8 tools/review.py lines [NN ..]   accuracy and voice, docs/reviewer-brief.md -> work/review/NN_*.md
    python -X utf8 tools/review.py story [NN ..]   the story pass, docs/story-reviewer-brief.md -> work/qa/story/reports/
                                                   and its verdict; with no NN, only chapters without a current verdict

Both regenerate work/qa/story/chapters first. The brief, glossary, style, synopsis and chapter go in the prompt.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
AGENT = "codex"


def run(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, text=True, encoding="utf-8", **kw)


def gate(*args, **kw):
    return run(f"{SKILL}/scripts/qa_gate.py", *args, **kw)


def review(kind, path):
    brief = "reviewer-brief.md" if kind == "lines" else "story-reviewer-brief.md"
    docs = [ROOT / "docs" / brief, ROOT / "glossary.md", ROOT / "docs/style-reference.md", ROOT / "docs/synopsis.md", path]
    prompt = "Follow the first document below. Every input it names is included here: read no other file and run no " \
             "command. Quote ids exactly.\n\n" + "\n\n".join(f"===== {p.name}\n{p.read_text('utf8')}" for p in docs)
    out = (ROOT / "work/review" if kind == "lines" else STORY / "reports") / f"{path.stem}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = run(f"{SKILL}/scripts/review_agent.py", AGENT, "--out", out, input=prompt, capture_output=True)
    if done.returncode:
        return f"{path.stem}: FAILED {done.stderr[-400:]}"
    if kind == "story":
        done = gate("verdict", out, STORY / f"verdicts/{path.stem}.tsv", "--polish", "docs/polish.md", capture_output=True)
        return f"{path.stem}: {done.stdout.strip()} {done.stderr.strip()}"
    return f"{path.stem}: {out.relative_to(ROOT).as_posix()}"


def main():
    kind, names = sys.argv[1], sys.argv[2:]
    if run("tools/batches.py", "chapters").returncode:
        return 1
    chapters = sorted((STORY / "chapters").glob("*.txt"))
    if kind == "story":
        (STORY / "verdicts").mkdir(parents=True, exist_ok=True)
        gate("init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt")
        if not names:
            todo = gate("todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", "1", capture_output=True).stdout
            names = re.findall(r"^(\d\d)_", todo, re.M)
    chapters = [c for c in chapters if not names and kind == "lines" or c.name[:2] in names]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(lambda c: review(kind, c), chapters):
            print(line, flush=True)


if __name__ == "__main__":
    sys.exit(main())
