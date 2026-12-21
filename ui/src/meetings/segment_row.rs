use rune::{El, row, text};

use crate::protocol::{Out, Segment, emit};
use crate::theme;

use super::meetings::Meetings;

pub(super) fn segment_row(s: &Meetings, segment: &Segment) -> El {
    let selected = s.state.segment.as_deref() == Some(segment.id.as_str());
    let key = segment.id.clone();
    let line = row().key(format!("segment-{}", segment.id)).w_full().px(10.0).py(6.0).gap(12.0).radius(theme::R_CONTROL)
        .role("option").label(segment.text.clone())
        .child(text(segment.when.clone()).font(theme::meta().family(rune::tok::Family::Mono)).color(theme::muted()).w(118.0))
        .child(text(segment.speaker.clone()).font(theme::meta()).color(theme::ink()).w(120.0).truncate())
        .child(text(segment.text.clone()).font(theme::body()).color(theme::ink()).wrap().grow(1.0).min_w(0.0))
        .on_press_tx(move |s: &mut Meetings, _| {
            s.state.segment = Some(key.clone());
            emit(&Out::MeetingSegment { id: key.clone() });
        });
    if selected { line.fill(theme::selection()) } else { line.hover_fill(theme::panel_hover()) }
}
