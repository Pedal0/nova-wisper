//! Design tokens from the approved mockups (docs/superpowers/specs/2026-12-08-rune-ui-design.md).
#![allow(dead_code)] // the windows use the rest in the next tasks

use rune::{Color, TextStyle};

const fn rgba(r: u8, g: u8, b: u8, a: f32) -> Color {
    Color { r: r as f32 / 255.0, g: g as f32 / 255.0, b: b as f32 / 255.0, a }
}

pub const GROUND: Color = rgba(13, 17, 20, 0.74);
pub const SURFACE: Color = rgba(255, 255, 255, 0.055);
pub const SURFACE_HOVER: Color = rgba(255, 255, 255, 0.09);
pub const HAIRLINE: Color = rgba(255, 255, 255, 0.09);
pub const INK: Color = rgba(0xe9, 0xee, 0xec, 1.0);
pub const MUTED: Color = rgba(0x8f, 0xa0, 0x9c, 1.0);
pub const ACTION: Color = rgba(0x0e, 0x7c, 0x86, 1.0);
pub const FOCUS: Color = rgba(0x5c, 0xc9, 0xc0, 1.0);
pub const DANGER: Color = rgba(0xff, 0x8a, 0x80, 1.0);

pub const PILL_GLASS: Color = rgba(12, 14, 22, 0.42);
pub const PILL_RIM: Color = rgba(255, 255, 255, 0.30);
pub const PILL_SHEEN: Color = rgba(255, 255, 255, 0.18);
pub const CLEAR: Color = rgba(255, 255, 255, 0.0);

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
pub fn pill_text() -> TextStyle {
    TextStyle::new(14.0, 500.0)
}
