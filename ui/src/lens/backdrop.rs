use rune::El;

use super::constants::BACKDROP;

/// The window's still wallpaper slot, filling its parent: make it the window root's first child, behind everything.
pub fn backdrop() -> El {
    rune::effect(BACKDROP).effect_data([0.0; 4]).key("backdrop").pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
}
