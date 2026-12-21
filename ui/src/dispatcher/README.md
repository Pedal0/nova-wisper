# ui/src/dispatcher — routes each Nova message to its target

Routes each message Nova sends to the pill, the tray or a window.

- `mod.rs` — declares the files below and re-exports `Dispatcher`.
- `dispatcher.rs` — struct `Dispatcher`: what the stdin thread drives.
- `handle.rs` — routes one message: an exhaustive `match`, with no wildcard.
