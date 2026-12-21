from __future__ import annotations


def close(self) -> None:
    root = self.root
    if root is not None:
        root.after(0, root.destroy)
