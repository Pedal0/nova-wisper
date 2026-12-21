//! Design tokens (docs/superpowers/specs/2026-12-08-rune-ui-design.md, amendment of 2026-12-09):
//! the original tkinter pill and PR #8's window palette.
#![allow(dead_code)] // the windows use the rest in the next tasks

mod body;
mod button;
mod card;
mod colors;
mod constants;
mod glass_window;
mod indicator;
mod meta;
mod mix;
mod pill_font;
mod pill_label;
mod srgb;
#[cfg(test)]
mod tests;
mod title;

pub use body::body;
pub use button::button;
pub use card::card;
// The 34 colour functions the colors! macro defines.
pub use colors::*;
pub use constants::{FAMILIES, R_CARD, R_CONTROL, R_WINDOW};
pub use glass_window::glass_window;
pub use indicator::indicator;
pub use meta::meta;
pub use mix::mix;
pub use pill_font::pill_font;
pub use pill_label::pill_label;
pub use title::title;
