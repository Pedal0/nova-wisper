use rune::{App, AppSpec, WindowBackdrop};

use crate::lens;

/// A Nova window: transparent with Windows' Acrylic backdrop (Windows 11), so its glass root shows the desktop
/// blurred behind it. Without the backdrop the root draws its own wallpaper instead.
pub(crate) fn glass<S: 'static>(spec: AppSpec<S>) -> App<S> {
    App::new(spec)
        .window_options(rune::WindowOptions { transparent: true, ..Default::default() })
        .window_backdrop(WindowBackdrop::Acrylic)
        .compositor(lens::Glass::default())
}
