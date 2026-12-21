//! Liquid glass, after the compositor of Rune's showreel example: each effect slot becomes a
//! rune-fx layer. Glass panes refract the window under them, tab bubbles share a drop that slides and merges
//! from one to the next, and the wallpaper gives them something to bend when Windows' blur is off.

mod backdrop;
mod bubble;
mod cache;
mod constants;
mod drop_shape;
mod ease;
mod glass;
mod layer;
mod pane;
mod shown;
mod tab_drop;
#[cfg(test)]
mod tests;

pub use backdrop::backdrop;
pub use bubble::bubble;
pub use glass::Glass;
pub use pane::pane;
pub use tab_drop::TabDrop;
