use rune::{El, TextEdit, text_input};

use crate::meetings::Meetings;
use crate::theme;

pub(super) fn input(edit: &TextEdit, route: impl for<'a> Fn(&'a mut Meetings) -> &'a mut TextEdit + 'static) -> El {
    text_input(edit, theme::body()).single_line().on_edit(route)
        .w_full().px(10.0).py(7.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink())
}
