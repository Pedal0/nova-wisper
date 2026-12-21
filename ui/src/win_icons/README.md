# ui/src/win_icons — an executable's icon and description

An executable's real icon and its "FileDescription", read through Win32 for the Applications window.

- `mod.rs` — declares the files below and re-exports `exe_icon_rgba` and `exe_description`.
- `exe_icon_rgba.rs` — the file's shell icon as RGBA pixels (Windows), `None` elsewhere.
- `exe_description.rs` — the version resource's FileDescription (Windows), `None` elsewhere.
- `to_rgba.rs` — converts GDI's premultiplied BGRA to straight RGBA.
- `wide.rs` — a path as a null-terminated UTF-16 string for Win32.
- `tests.rs` — Windows-only tests against notepad.exe.
