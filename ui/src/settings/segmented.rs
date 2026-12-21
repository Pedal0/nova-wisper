use rune::{El, row, text};

use crate::theme;

use super::choice_label::choice_label;
use super::settings::Settings;

pub(super) fn segmented(key: &str, current: &str, choices: &[String]) -> El {
    row().gap(2.0).padding(2.0).radius(theme::R_CONTROL).fill(theme::ground())
        .children(choices.iter().map(|choice| {
            let selected = choice == current;
            let (key, value) = (key.to_string(), choice.clone());
            let item = row().h(26.0).px(10.0).center_y().radius(6.0)
                .role("radio").label(choice_label(choice))
                .children(selected.then(|| theme::indicator(format!("choice-{key}"), 6.0, theme::selection())))
                .child(text(choice_label(choice)).key("label").font(theme::meta()).color(if selected { theme::ink() } else { theme::muted() }))
                .on_press_tx(move |s: &mut Settings, _| s.choose(&key, &value));
            if selected { item } else { item.hover_fill(theme::panel_hover()) }
        }))
}
