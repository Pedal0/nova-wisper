import re
from pathlib import Path

import wisper
from test_layout import PENDING
from test_rust_layout import RUST_PENDING, UI_SRC

SRC = Path(wisper.__file__).parent
ROOTS = [SRC, UI_SRC]
IGNORED = {"__pycache__", "target", "README.md", "__init__.py"}


def _checked_folders() -> list[Path]:
    folders = []
    for root in ROOTS:
        folders.append(root)
        for d in sorted(p for p in root.rglob("*") if p.is_dir()):
            rel = d.relative_to(root).parts
            if set(rel) & {"__pycache__", "target"}:
                continue
            if root == SRC and rel[0] in PENDING:
                continue
            if root == UI_SRC and rel[0] in RUST_PENDING:
                continue
            folders.append(d)
    return folders


def test_every_folder_has_a_complete_readme():
    for folder in _checked_folders():
        readme = folder / "README.md"
        assert readme.is_file(), f"{folder} has no README.md"
        tokens = set(re.findall(r"`([^`\s]+)`", readme.read_text(encoding="utf-8")))
        skipped = RUST_PENDING if folder == UI_SRC else set()
        children = {
            c.name + ("/" if c.is_dir() else "") for c in folder.iterdir() if c.name not in IGNORED | skipped
        }
        assert not children - tokens, f"{readme} does not list {sorted(children - tokens)}"
        for token in tokens:
            if token.endswith((".py", ".rs", ".json", "/")):
                assert (folder / token).exists(), f"{readme} lists missing {token}"


def test_every_readme_heading_names_its_folder_and_job():
    # `grep -rm1 '^# ' src/wisper ui/src --include=README.md` then reads as a map of the tree.
    for folder in _checked_folders():
        first = (folder / "README.md").read_text(encoding="utf-8").splitlines()[0]
        assert re.match(r"^# \S+ — \S", first), f"{folder / 'README.md'}: heading must be '# <path> — <job>'"
