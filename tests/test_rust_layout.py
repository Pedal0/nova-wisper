import re
from pathlib import Path

UI_SRC = Path(__file__).resolve().parents[1] / "ui" / "src"
# Top-level entries of ui/src not split yet; Tasks 15 and 16 empty it.
RUST_PENDING: set[str] = {
    "main.rs", "pill.rs", "tray.rs", "notes.rs", "apps.rs", "settings.rs", "meetings.rs", "dialogs.rs",
    "settings_sample.json",
}
RUST_EXCEPTIONS: dict[str, str] = {
    "protocol/in_msg.rs": "exhaustive enum",
    "protocol/out_msg.rs": "exhaustive enum",
    "theme/colors.rs": "colors! macro and its 33 colours",
    "lens/glass.rs": "Compositor trait impl",
    "win_icons/exe_icon_rgba.rs": "one unsafe GDI sequence; cfg(windows)/cfg(not(windows)) pair",
    "win_icons/exe_description.rs": "cfg(windows)/cfg(not(windows)) pair",
}
# `macro_rules!` ends in a non-word character, so it takes no `\b`.
ITEM = re.compile(r"^(pub(\([a-z]+\))? )?(fn\b|struct\b|enum\b|impl\b|macro_rules!)")
MOD_LINE = re.compile(r"^((pub(\([a-z]+\))? )?(mod|use) |#|//)")
FN = re.compile(r"^\s*(pub(\([a-z]+\))? )?fn\b")


def _rel(path: Path) -> str:
    return path.relative_to(UI_SRC).as_posix()


def _checked() -> list[Path]:
    return [
        p for p in sorted(UI_SRC.rglob("*.rs"))
        if p.relative_to(UI_SRC).parts[0] not in RUST_PENDING
        and p.name != "tests.rs"
        and _rel(p) not in RUST_EXCEPTIONS
    ]


def test_one_item_per_rust_file():
    for path in _checked():
        lines = path.read_text(encoding="utf-8").splitlines()
        items = [line for line in lines if ITEM.match(line)]
        assert len(items) <= 1, f"{_rel(path)} holds {len(items)} items: {items}"
        if path.name == "mod.rs":
            extra = [line for line in lines if line.strip() and not MOD_LINE.match(line.strip())]
            assert not extra, f"{_rel(path)} must hold only mod/use lines, attributes and comments: {extra}"
        if path.name == "constants.rs":
            assert not [line for line in lines if FN.match(line)], f"{_rel(path)} must hold no fn"
