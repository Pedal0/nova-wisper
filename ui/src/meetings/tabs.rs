use rune::{El, row, text};

use crate::protocol::{Out, emit};
use crate::theme;

use super::meetings::Meetings;

/// Glass bubbles: a blue drop slides to the selected one (`at`, in tabs), merging into
/// each on its way.
pub(super) fn tabs(s: &Meetings, at: f32) -> El {
    row().gap(8.0).children(["Transcription et intervenants", "Compte rendu"].into_iter().enumerate().map(|(i, title)| {
        let selected = s.state.tab == i;
        let tab = row().h(30.0).px(14.0).center_y().radius(15.0).role("tab").label(title)
            .child(crate::lens::bubble(i, at, 15.0))
            .child(text(title).key("label").font(theme::button()).color(if selected { theme::ink() } else { theme::muted() }))
            .on_press_tx(move |s: &mut Meetings, _| {
                s.state.tab = i;
                emit(&Out::MeetingTab { index: i });
            });
        if selected { tab } else { tab.hover_fill(theme::panel_hover()) }
    }))
}
