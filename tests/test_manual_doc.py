"""The zh manual's runnable commands must work — doc-rot guard.

Extracts ```bash fenced blocks from docs/manual-zh.md and executes the
runnable ones (blocks that install, clone, touch the user's real skill
setup, or carry a `# skip-in-doc-test` marker are skipped) inside a
scratch copy of the repo's example project. All runnable blocks are
concatenated into ONE script, in document order — the manual's examples
must form a coherent session (cd + provision first, then commands).

The scratch is hermetic: on a fresh clone the example's `state/` and
`logs/` do not exist (gitignored), and provision alone leaves the
services NOT running. Before the doc script we therefore bootstrap the
state the manual's samples assume — reset + provision + one CLI deploy
(services up, like demos/run-demo-a.sh) plus a historical FATAL line in
vector-search's log for the verify sample's log scan to hit.
"""
import re
import shutil
import subprocess
from difflib import get_close_matches
from pathlib import Path

from conftest import doc_test_env

REPO = Path(__file__).resolve().parents[1]
DOC = REPO / "docs" / "manual-zh.md"
SKIP_MARKERS = ("pip install", "git+", "clone", "skill-install", "# skip-in-doc-test")


def chapter_slug(heading: str) -> str:
    # Drop punctuation before replacing spaces: "run / runs" has two spaces.
    return "".join(c for c in heading.lower() if c.isalnum() or c in " -_").replace(" ", "-")


def test_chapter_slug_preserves_spaces_and_drops_punctuation():
    assert chapter_slug("4. 自定义任务与运行历史（run / runs）") == "4-自定义任务与运行历史run--runs"


def test_contents_links_resolve_to_chapters():
    text = DOC.read_text(encoding="utf-8")
    toc = text.split("**目录**", 1)[1].split("\n## ", 1)[0]
    headings = re.findall(r"^## (\d+\. .+)$", text, flags=re.M)
    chapters = {chapter_slug(h): h for h in headings}
    links = [line for line in toc.splitlines() if line.startswith("- ")]
    assert links and chapters, "missing table of contents or numbered chapters"
    for line in links:
        match = re.fullmatch(r"- \[.+?\]\(#([^)]+)\)", line)
        assert match, f"malformed contents link: {line}"
        anchor = match.group(1)
        if anchor not in chapters:
            closest = get_close_matches(anchor, chapters, n=1, cutoff=0)[0]
            raise AssertionError(f"{line} — closest heading: ## {chapters[closest]} (#{closest})")


def runnable_blocks() -> list[str]:
    blocks = re.findall(r"```bash\n(.*?)```", DOC.read_text(encoding="utf-8"), flags=re.S)
    kept = [b for b in blocks if not any(m in b for m in SKIP_MARKERS)]
    assert kept, "no runnable blocks found — doc/test convention drifted"
    return kept


def test_manual_commands_run_clean(tmp_path):
    work = tmp_path / "compound-ops"
    shutil.copytree(REPO / "examples" / "image-search", work / "examples" / "image-search")
    # strip local run history / experiences / simulated state so the demo
    # behaves as on a fresh clone (state/ and logs/ are gitignored)
    for stale in ("runs", "knowledge"):
        shutil.rmtree(work / "examples" / "image-search" / ".ops" / stale, ignore_errors=True)
    for stale in ("state", "logs"):
        shutil.rmtree(work / "examples" / "image-search" / stale, ignore_errors=True)

    env = doc_test_env(REPO, tmp_path)
    # bootstrap the deployed state the manual's samples assume; run as its
    # own subprocess so the doc script's leading `cd examples/image-search`
    # (from cwd=work) still works
    bootstrap = "\n".join([
        "set -e",
        "cd examples/image-search",
        "sh scripts/reset.sh",
        "sh scripts/provision.sh",
        "$COMPOUNDOPS deploy --env test --mode apply",
        'echo "$(date \'+%F %T\') FATAL vector-search: historical crash line '
        'kept for the verify example" >> logs/vector-search.log',
    ])
    boot = subprocess.run(["/bin/sh", "-c", bootstrap], cwd=work, env=env,
                          capture_output=True, text=True, timeout=300)
    assert boot.returncode == 0, (
        f"bootstrap failed\nstdout:\n{boot.stdout}\nstderr:\n{boot.stderr}")

    script = "set -e\n" + "\n".join(runnable_blocks())
    result = subprocess.run(["/bin/sh", "-c", script], cwd=work, env=env,
                            capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
