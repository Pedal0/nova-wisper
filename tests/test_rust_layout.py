import re
from pathlib import Path

UI_SRC = Path(__file__).resolve().parents[1] / "ui" / "src"
# Top-level entries of ui/src not split yet; Tasks 15 and 16 empty it.
RUST_PENDING: set[str] = {
    "notes.rs", "apps.rs", "settings.rs", "meetings.rs", "dialogs.rs",
    "settings_sample.json",
}
RUST_EXCEPTIONS: dict[str, str] = {
    "protocol/in_msg.rs": "exhaustive enum",
    "protocol/out_msg.rs": "exhaustive enum",
    "theme/colors.rs": "colors! macro and its 33 colours",
    "lens/glass.rs": "Compositor trait impl",
    "win_icons/exe_icon_rgba.rs": "one unsafe GDI sequence; cfg(windows)/cfg(not(windows)) pair",
    "win_icons/exe_description.rs": "cfg(windows)/cfg(not(windows)) pair",
    "dispatcher/handle.rs": "exhaustive match over every In message",
}
VIS = r"(pub(\([a-z]+\))? )?"
FN_HEAD = r"((const|async|unsafe) )*fn\b"
# `macro_rules!` ends in a non-word character, so it takes no `\b`.
ITEM = re.compile(rf"^{VIS}({FN_HEAD}|struct\b|enum\b|(unsafe )?(impl|trait)\b|type\b|macro_rules!)")
MOD_LINE = re.compile(rf"^({VIS}(mod|use) |#|//)")
FN = re.compile(rf"^\s*{VIS}{FN_HEAD}")
# A `const`/`static` item in column 0; one inside a fn body is indented. `const fn` is an ITEM, not a constant.
CONST = re.compile(rf"^{VIS}(const|static)\b")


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


def test_rust_constants_live_in_constants_rs():
    for path in _checked():
        if path.name == "constants.rs":
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        consts = [line for line in lines if CONST.match(line) and not ITEM.match(line)]
        assert not consts, f"{_rel(path)} declares {consts}: a folder's const and static items go in constants.rs"
