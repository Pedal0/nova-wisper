use rune::El;

use super::constants::BUBBLE;

/// Tab `index`'s glass bubble, filling the tab: make it the tab's first child. `at` is the drop's position in
/// tabs (`TabDrop`); the compositor merges the drop into whichever bubble is nearest.
pub fn bubble(index: usize, at: f32, radius: f32) -> El {
    rune::effect(BUBBLE)
        .effect_data([index as f32, at, 0.0, 0.3])
        .effect_backdrop(true)
        .key("bubble")
        .radius(radius)
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
}
