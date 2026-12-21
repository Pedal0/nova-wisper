use rune::Color;

/// An sRGB colour as Rune must receive it here.
/// shortcut: Rune 554c6fd draws `Color` as linear light on this PC (double sRGB encoding, measured:
/// #171728 rendered as (85,85,110)), so the components are linearised; drop this when Rune is fixed.
pub(super) fn srgb(r: u8, g: u8, b: u8, a: f32) -> Color {
    fn lin(c: u8) -> f32 {
        let c = c as f32 / 255.0;
        if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
    }
    Color { r: lin(r), g: lin(g), b: lin(b), a }
}
