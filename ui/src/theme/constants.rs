use rune::{Curve, Easing};

/// How a segmented control's chip flies to the chosen value: a slight overshoot that ends at 0.38 s (a spring's
/// long tail kept it moving for about a second). Tabs use the glass drop instead (`lens::TabDrop`).
pub const GLIDE: Curve = Curve::tween(0.38, Easing::OVERSHOOT);

pub const R_WINDOW: f32 = 12.0;
pub const R_CARD: f32 = 10.0;
pub const R_CONTROL: f32 = 8.0;

pub const FAMILIES: (&str, &str) = ("Reddit Sans", "JetBrains Mono");
