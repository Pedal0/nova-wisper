use rune::AppSpec;

use crate::constants::FONTS;
use crate::theme;

pub(crate) fn spec<S>(title: &'static str, size: (f32, f32), init: fn() -> S, view: fn(&S, &mut rune::Cx<S>) -> rune::El) -> AppSpec<S> {
    AppSpec { fonts: FONTS, families: theme::FAMILIES, ..AppSpec::new(title, size, init, view) }
}
