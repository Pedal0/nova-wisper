use rune::{Curve, Easing};

/// How the selected tab's chip and lens fly: a slight overshoot that ends at 0.38 s. A spring's long tail kept
/// the lens flying (drawn above the label, so blurring it) for about a second after it had arrived.
pub const GLIDE: Curve = Curve::tween(0.38, Easing::OVERSHOOT);

pub const R_WINDOW: f32 = 12.0;
pub const R_CARD: f32 = 10.0;
pub const R_CONTROL: f32 = 8.0;

pub const FAMILIES: (&str, &str) = ("Reddit Sans", "JetBrains Mono");
