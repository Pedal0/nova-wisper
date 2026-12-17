use rune::El;

use super::constants::LENS;

/// A glass lens over the selected tab or choice, flying with the chip under it (`theme::indicator`).
/// Place it before the label: the label stays sharp on top at rest; in flight the lens draws above
/// the whole window and bends the labels it crosses.
pub fn lens(id: impl Into<String>, radius: f32) -> El {
    rune::effect(LENS)
        .effect_backdrop(true)
        .key("lens")
        .radius(radius)
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .matched(id)
        .matched_motion(crate::theme::GLIDE)
}
