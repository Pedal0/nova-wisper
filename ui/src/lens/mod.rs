//! Liquid-glass lenses: each `El::effect(LENS)` slot becomes a rune-fx lens that refracts and magnifies what
//! Rune drew under it (tab labels), after the compositor of Rune's showreel example.

mod cache;
mod constants;
mod glass;
mod lens;
mod params;

pub use glass::Glass;
pub use lens::lens;
