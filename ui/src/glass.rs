use rune::{App, AppSpec};

use crate::lens;

/// A Nova window: transparent, so its glass root can show Windows' blur of the desktop behind it.
pub(crate) fn glass<S: 'static>(spec: AppSpec<S>) -> App<S> {
    App::new(spec).window_options(rune::WindowOptions { transparent: true, ..Default::default() }).compositor(lens::Glass::default())
}
