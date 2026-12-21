use crate::theme;

pub(super) fn mono() -> rune::TextStyle {
    theme::meta().family(rune::tok::Family::Mono)
}
