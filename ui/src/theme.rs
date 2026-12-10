//! Design tokens (docs/superpowers/specs/2026-12-08-rune-ui-design.md, amendment of 2026-12-09):
//! the original tkinter pill and PR #8's window palette.
#![allow(dead_code)] // the windows use the rest in the next tasks

use rune::{Color, Curve, Easing, El, MaterialParams, SystemMaterial, TextStyle, el};

/// An sRGB colour as Rune must receive it here.
/// shortcut: Rune 554c6fd draws `Color` as linear light on this PC (double sRGB encoding, measured:
/// #171728 rendered as (85,85,110)), so the components are linearised; drop this when Rune is fixed.
fn srgb(r: u8, g: u8, b: u8, a: f32) -> Color {
    fn lin(c: u8) -> f32 {
        let c = c as f32 / 255.0;
        if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
    }
    Color { r: lin(r), g: lin(g), b: lin(b), a }
}

macro_rules! colors {
    ($($(#[$doc:meta])* $name:ident = $hex:literal, $a:expr;)*) => {
        $($(#[$doc])* pub fn $name() -> Color {
            srgb(($hex >> 16) as u8, ($hex >> 8 & 0xff) as u8, ($hex & 0xff) as u8, $a)
        })*
    };
}

colors! {
    // Windows as glass (Alex's references): a smoky tint over Windows' live blur, lighter glass cards with a
    // top-lit rim, dark translucent fields; text and the one action colour keep PR #8's palette.
    window_tint = 0x0d0d12, 0.45;
    // A meeting dialog: a darker glass card over a dimmed body, so its text reads over any content.
    dialog_card = 0x17171d, 0.94;
    scrim = 0x000000, 0.45;
    ground = 0x000000, 0.28;
    panel = 0xffffff, 0.06;
    panel_hover = 0xffffff, 0.11;
    rim_top = 0xffffff, 0.18;
    rim_bottom = 0xffffff, 0.04;
    hairline = 0xffffff, 0.10;
    ink = 0xcdd6f4, 1.0;
    muted = 0xa6adc8, 1.0;
    selection = 0x5b7cff, 0.32;
    action = 0x4a6ef5, 1.0;
    focus = 0x90b8ff, 1.0;
    danger = 0xf38ba8, 1.0;
    // The pill (Alex's border-beam reference): dark translucent glass, a top-lit rim, a coloured beam round the edge.
    pill_body = 0x101014, 0.42;
    pill_rim_top = 0xffffff, 0.32;
    pill_rim_bottom = 0xffffff, 0.06;
    pill_sheen = 0xffffff, 0.09;
    pill_shadow = 0x000000, 0.35;
    pill_chip = 0xffffff, 0.06;
    pill_text = 0xe4e6ee, 1.0;
    pill_hint = 0x9a9cab, 1.0;
    // The stage label's colour, as PR #9's pill.
    phase_listen = 0xbcd9ea, 1.0;
    phase_process = 0xd0c4e8, 1.0;
    phase_final = 0xd3d8e8, 1.0;
    phase_insert = 0xc4dfd9, 1.0;
    phase_status = 0xbbc4d5, 1.0;
    beam_blue = 0x3b82f6, 1.0;
    beam_violet = 0xd946ef, 1.0;
    beam_amber = 0xf5a623, 1.0;
    wave_lo = 0x60a5fa, 1.0;
    wave_hi = 0xc084fc, 1.0;
}

/// A window's root as glass: Windows blurs the desktop behind it (transparent window, `windows-system-material`)
/// under a smoky tint; headless renders and older Windows show the tint alone.
pub fn glass_window(root: El) -> El {
    root.fill(window_tint())
        .system_material_with(SystemMaterial::Glass, MaterialParams::new().luminosity_opacity(0.45).tint_opacity(0.1).saturation(1.5))
}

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

/// How the selected tab's chip and lens fly: a slight overshoot that ends at 0.38 s. A spring's long tail kept
/// the lens flying (drawn above the label, so blurring it) for about a second after it had arrived.
pub const GLIDE: Curve = Curve::tween(0.38, Easing::OVERSHOOT);

pub const R_WINDOW: f32 = 12.0;
pub const R_CARD: f32 = 10.0;
pub const R_CONTROL: f32 = 8.0;

pub const FAMILIES: (&str, &str) = ("Reddit Sans", "JetBrains Mono");

pub fn title() -> TextStyle {
    TextStyle::new(16.0, 600.0)
}
pub fn body() -> TextStyle {
    TextStyle::new(14.5, 400.0)
}
pub fn meta() -> TextStyle {
    TextStyle::new(12.0, 400.0)
}
pub fn button() -> TextStyle {
    TextStyle::new(13.5, 500.0)
}
pub fn pill_label() -> TextStyle {
    TextStyle::new(10.5, 500.0)
}
pub fn pill_font() -> TextStyle {
    TextStyle::new(13.5, 400.0) // Segoe UI 10 pt in the tkinter pill
}

pub fn mix(a: Color, b: Color, t: f32) -> Color {
    Color { r: a.r + (b.r - a.r) * t, g: a.g + (b.g - a.g) * t, b: a.b + (b.b - a.b) * t, a: a.a + (b.a - a.a) * t }
}

#[cfg(test)]
mod tests {
    #[test]
    fn colours_are_linearised_from_srgb() {
        let c = super::beam_blue(); // 0x3b82f6
        assert!((c.r - 0.0437).abs() < 0.0005 && (c.b - 0.9216).abs() < 0.001 && c.a == 1.0);
        assert_eq!(super::pill_rim_top().r, 1.0);
    }
}
