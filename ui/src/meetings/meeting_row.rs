use rune::{El, col, text};

use crate::protocol::{Out, emit};
use crate::theme;

use super::meetings::Meetings;

pub(super) fn meeting_row(s: &Meetings, id: &str, title: &str, state: &str) -> El {
    let selected = s.state.selected.as_deref() == Some(id);
    let key = id.to_string();
    let line = col().key(format!("meeting-{id}")).w_full().px(10.0).py(7.0).radius(theme::R_CONTROL)
        .role("option").label(title.to_string())
        .child(text(title.to_string()).font(theme::body()).color(theme::ink()).truncate())
        .child(text(state.to_string()).font(theme::meta()).color(theme::muted()))
        .on_press_tx(move |s: &mut Meetings, _| {
            s.state.selected = Some(key.clone());
            emit(&Out::MeetingSelect { id: key.clone() });
        });
    if selected { line.fill(theme::selection()) } else { line.hover_fill(theme::panel_hover()) }
}
