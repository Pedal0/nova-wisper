use rune::El;

use super::colors::{slate, window_tint};

/// A window's root. With Windows' blur (`acrylic`: the window's Acrylic backdrop is on, Windows 11) a light slate
/// tint over the blurred desktop. Without it (Windows 10, headless renders) slate under a still mesh-gradient
/// wallpaper, which the liquid-glass panes bend. Call it before adding children: the wallpaper goes first.
pub fn glass_window(root: El, acrylic: bool) -> El {
    if acrylic { root.fill(window_tint()) } else { root.fill(slate()).child(crate::lens::backdrop()) }
}
