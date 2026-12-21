use rune::{Color, Cx, El, col, el, row, text};

use crate::theme;

use super::beam::beam;
use super::constants::{HEIGHT, PAD, RISE};
use super::pill::Pill;
use super::shape_width::shape_width;

/// The overlay: the capsule centred at the top, lowered by the rise while it appears.
pub fn view(s: &Pill, _: &mut Cx<Pill>) -> El {
    let (pill_w, pill_h) = (s.width - 2.0 * PAD, HEIGHT - 2.0 * PAD);
    let t = s.t;
    let w = shape_width(t, pill_w, pill_h);
    let radius = (w / 2.0).min(pill_h / 2.0);
    let alpha = if s.visible { 1.0 - (1.0 - t) * (1.0 - t) } else { t * t };
    let rise = RISE * (1.0 - t).powf(1.6);
    let glow = el().size(w, pill_h).blur(4.0).pin(Some(0.0), Some(0.0), None, None)
        .children(beam(w, pill_h, radius, s.clock, 4.0));
    // Glass without the backdrop (an overlay cannot read the desktop): a top-lit rim and a sheen over the top half.
    let sheen = el().size((w - 2.0).max(0.0), pill_h / 2.0).radius(radius)
        .gradient(theme::pill_sheen(), Color { a: 0.0, ..theme::pill_sheen() })
        .pin(Some(1.0), Some(1.0), None, None);
    let mut capsule = el()
        .size(w, pill_h)
        .radius(radius)
        .fill(theme::pill_body())
        // Real glass: Windows blurs the desktop behind the pill (works unfocused); a light, saturated recipe keeps it clear.
        .system_material_with(rune::SystemMaterial::Glass, rune::MaterialParams::new().luminosity_opacity(0.3).tint_opacity(0.06).saturation(1.8))
        // Coloured light diffusing inside the glass from the bottom edge, drifting slowly (clipped to the capsule).
        .radial_gradient([0.5 + 0.28 * (s.clock as f32 * 0.5).sin(), 1.1], [w * 0.42, pill_h * 0.95], [
            (0.0, Color { a: 0.42, ..theme::beam_violet() }),
            (0.45, Color { a: 0.22, ..theme::beam_blue() }),
            (1.0, Color { a: 0.0, ..theme::beam_blue() }),
        ])
        .border_gradient(1.0, theme::pill_rim_top(), theme::pill_rim_bottom())
        .shadow(2.0, 8.0, theme::pill_shadow())
        .opacity(alpha)
        .pin(Some((s.width - w) / 2.0), Some(PAD + rise), None, None)
        .child(sheen)
        .child(glow)
        .children(beam(w, pill_h, radius, s.clock, 1.5));
    if s.formed() {
        // The content fades in over the last steps of the morph.
        let fade = ((t - 0.85) / 0.15).clamp(0.0, 1.0);
        let bars = row().gap(2.0).center_y().children(s.bar_half_heights().into_iter().map(|h| {
            el().size(2.5, 1.6 * h).radius(1.25).fill(theme::mix(theme::wave_lo(), theme::wave_hi(), h / 8.0))
        }));
        let chip = row().size(pill_h - 12.0, pill_h - 12.0).radius((pill_h - 12.0) / 2.0).fill(theme::pill_chip()).center().child(bars);
        let words = match s.placeholder() {
            Some(hint) => text(hint).font(theme::pill_font()).color(theme::pill_hint()),
            None => text(s.label()).font(theme::pill_font()).color(theme::pill_text()),
        };
        let width = (pill_w - pill_h - 18.0).max(0.0);
        let lines = col().gap(1.0).w(width)
            .child(text(s.phase.label()).font(theme::pill_label()).color(s.phase.color()))
            .child(words.truncate_head().w(width));
        capsule = capsule.child(row().h(pill_h).pl(6.0).gap(10.0).center_y().opacity(fade).child(chip).child(lines));
    }
    // The root stays unfilled so everything around the capsule is transparent.
    el().w_full().h_full().child(capsule)
}
