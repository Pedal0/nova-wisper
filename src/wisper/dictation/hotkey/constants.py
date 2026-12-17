from __future__ import annotations

# EN/FR Windows key name aliases — events carry localized names ("ctrl droite"
# on a French layout), and the raw scan code (29) is identical for BOTH ctrl
# keys, so name matching is the only reliable way to isolate the right one.
_ALIASES: dict[str, frozenset[str]] = {
    "right ctrl":  frozenset({"right ctrl", "ctrl droite"}),
    "ctrl droite": frozenset({"right ctrl", "ctrl droite"}),
    "right alt":   frozenset({"right alt",  "alt droite"}),
    "left alt":    frozenset({"left alt",   "alt gauche"}),
    "right shift": frozenset({"right shift","maj droite"}),
}
