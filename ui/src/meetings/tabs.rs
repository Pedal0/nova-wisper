use rune::{El, row, text};

use crate::protocol::{Out, emit};
use crate::theme;

use super::meetings::Meetings;

pub(super) fn tabs(s: &Meetings) -> El {
    row().gap(4.0).children(["Transcription et intervenants", "Compte rendu"].into_iter().enumerate().map(|(i, title)| {
        let selected = s.state.tab == i;
        let tab = row().h(30.0).px(12.0).center_y().radius(theme::R_CONTROL).role("tab").label(title)
            .children(selected.then(|| theme::indicator("meetings-tab", theme::R_CONTROL, theme::panel_hover())))
            .children(selected.then(|| crate::lens::lens("meetings-tab-lens", theme::R_CONTROL)))
            .child(text(title).key("label").font(theme::button()).color(if selected { theme::ink() } else { theme::muted() }))
            .on_press_tx(move |s: &mut Meetings, _| {
                s.state.tab = i;
                emit(&Out::MeetingTab { index: i });
            });
        if selected { tab } else { tab.hover_fill(theme::panel_hover()) }
    }))
}
