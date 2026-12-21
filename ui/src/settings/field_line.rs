use rune::{El, el};

use crate::widgets::switch;

use super::draft::Draft;
use super::input::input;
use super::line::line;
use super::segmented::segmented;
use super::settings::Settings;

pub(super) fn field_line(s: &Settings, key: &str, label: &str, choices: &[String]) -> El {
    let control = match s.drafts.get(key) {
        Some(Draft::Bool(on)) => {
            let k = key.to_string();
            switch(*on, label, move |s: &mut Settings, _| s.toggle(&k))
        }
        Some(Draft::Choice(current)) => segmented(key, current, choices),
        Some(Draft::Text(edit)) => {
            let k = key.to_string();
            input(edit, move |s: &mut Settings| s.text_mut(&k))
        }
        None => el(),
    };
    line(label, control)
}
