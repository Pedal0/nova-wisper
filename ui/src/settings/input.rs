use rune::{El, TextEdit, text_input};

use crate::theme;

use super::settings::Settings;

pub(super) fn input(edit: &TextEdit, route: impl for<'a> Fn(&'a mut Settings) -> &'a mut TextEdit + 'static) -> El {
    text_input(edit, theme::meta()).single_line().on_edit(route)
        .px(10.0).py(6.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink()).grow(1.0)
}
