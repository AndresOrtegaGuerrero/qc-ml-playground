"""Refresh progress bars in a README from the checkboxes in a PLAN.md."""
import re
import sys
from pathlib import Path

START, END = "<!-- progress:start -->", "<!-- progress:end -->"


def bar(done, total, width=20):
    filled = round(width * done / total) if total else 0
    return f"`{'█' * filled}{'░' * (width - filled)}` {done}/{total}"


def stages(plan):
    """Yield (title, done, total) for each '## ' section."""
    for block in plan.split("\n## ")[1:]:
        title = block.splitlines()[0]
        done = len(re.findall(r"- \[x\]", block, re.I))
        total = done + len(re.findall(r"- \[ \]", block))
        yield title, done, total


def main(project):
    plan, readme = project / "PLAN.md", project / "README.md"
    rows = list(stages(plan.read_text()))
    done, total = sum(r[1] for r in rows), sum(r[2] for r in rows)
    lines = [f"**Overall** {bar(done, total, 30)}", ""]
    lines += [f"- {t}: {bar(d, n)}" for t, d, n in rows]
    block = f"{START}\n" + "\n".join(lines) + f"\n{END}"
    text = re.sub(f"{START}.*?{END}", block, readme.read_text(), flags=re.S)
    readme.write_text(text)
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "projects/orca-assistant"))
