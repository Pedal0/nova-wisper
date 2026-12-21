use rune::Color;

use super::srgb::srgb;

macro_rules! colors {
    ($($(#[$doc:meta])* $name:ident = $hex:literal, $a:expr;)*) => {
        $($(#[$doc])* pub fn $name() -> Color {
            srgb(($hex >> 16) as u8, ($hex >> 8 & 0xff) as u8, ($hex & 0xff) as u8, $a)
        })*
    };
}

colors! {
    // Windows as glass (Alex's references): a light slate tint over Windows' live blur,
    // lighter glass cards with a top-lit rim, dark translucent fields; text and the one action colour keep PR #8's
    // palette. Without the blur the window is slate under a mesh-gradient wallpaper (`lens::backdrop`).
    window_tint = 0x1c2230, 0.2;
    slate = 0x1c2230, 1.0;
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
