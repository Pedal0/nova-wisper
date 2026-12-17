use rune::Color;

use crate::theme;

/// The beam's colour at `f` (0 = tail, 1 = head): blue to violet to amber, fading in at the tail and out at the head.
pub fn beam_color(f: f32) -> Color {
    let (blue, violet, amber) = (theme::beam_blue(), theme::beam_violet(), theme::beam_amber());
    let color = if f < 0.5 { theme::mix(blue, violet, f * 2.0) } else { theme::mix(violet, amber, (f - 0.5) * 2.0) };
    let fade = (f / 0.35).min(1.0) * ((1.0 - f) / 0.2).min(1.0);
    Color { a: color.a * fade * fade * (3.0 - 2.0 * fade), ..color }
}
