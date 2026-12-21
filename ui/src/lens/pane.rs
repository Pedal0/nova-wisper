use rune::El;

use super::constants::GLASS;

/// A liquid-glass pane filling its parent: bevelled edges refract what the window drew under it, with a rim
/// light, a shadow and `frost` (0 clear, 1 fully frosted). Make it the parent's first child so the content
/// draws on top: the lens writes opaque pixels.
pub fn pane(radius: f32, frost: f32) -> El {
    rune::effect(GLASS)
        .effect_data([0.0, 0.0, 0.0, frost])
        .effect_backdrop(true)
        .key("pane")
        .radius(radius)
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
}
