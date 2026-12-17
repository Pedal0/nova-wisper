use rune::{El, MaterialParams, SystemMaterial};

use super::colors::window_tint;

/// A window's root as glass: Windows blurs the desktop behind it (transparent window, `windows-system-material`)
/// under a smoky tint; headless renders and older Windows show the tint alone.
pub fn glass_window(root: El) -> El {
    root.fill(window_tint())
        .system_material_with(SystemMaterial::Glass, MaterialParams::new().luminosity_opacity(0.45).tint_opacity(0.1).saturation(1.5))
}
