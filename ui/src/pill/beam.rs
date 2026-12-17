use rune::{El, el};

use super::beam_color::beam_color;
use super::constants::{BEAM_DASHES, BEAM_PERIOD};

/// The beam: a gradient of short dashes end to end, marching round the rounded edge with the clock.
pub(super) fn beam(w: f32, h: f32, radius: f32, clock: f64, width: f32) -> impl Iterator<Item = El> {
    let perimeter = 2.0 * (w + h) - 8.0 * radius + 2.0 * std::f32::consts::PI * radius;
    let arc = (perimeter * 0.24).min(120.0) / BEAM_DASHES as f32;
    let head = (clock as f32 / BEAM_PERIOD).fract() * perimeter;
    (0..BEAM_DASHES).map(move |i| {
        el().size(w, h)
            .radius(radius)
            .border(width, beam_color((i as f32 + 0.5) / BEAM_DASHES as f32))
            .border_dash(arc, perimeter - arc)
            .border_dash_phase(head + i as f32 * arc)
            .pin(Some(0.0), Some(0.0), None, None)
    })
}
