use rune::{Color, El, el};

use super::colors::{rim_bottom, rim_top};
use super::constants::GLIDE;

/// The selected tab or choice as a glass chip that flies from the old one to the new one on a springy curve,
/// like rust-glass's tab bar (Rune's matched-geometry motion). Place it before the label so the label stays on top.
pub fn indicator(id: impl Into<String>, radius: f32, fill: Color) -> El {
    el().key("indicator")
        .radius(radius)
        .fill(fill)
        .border_gradient(1.0, rim_top(), rim_bottom())
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .matched(id)
        .matched_motion(GLIDE)
}
