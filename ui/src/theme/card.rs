use rune::{El, col};

use super::colors::{panel, rim_bottom, rim_top};
use super::constants::R_CARD;

/// A card's column. Over Windows' blur (`acrylic`) a translucent plate with a top-lit rim: a lens would hide
/// the desktop, since it writes opaque pixels. Without the blur a frosted liquid-glass pane over the wallpaper.
pub fn card(acrylic: bool) -> El {
    let card = col().radius(R_CARD);
    if acrylic { card.fill(panel()).border_gradient(1.0, rim_top(), rim_bottom()) } else { card.child(crate::lens::pane(R_CARD, 0.7)) }
}
