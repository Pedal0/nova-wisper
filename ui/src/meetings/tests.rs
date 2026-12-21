use rune::TextEdit;

use crate::protocol::{MeetingsState, Out};

use super::sample::sample;

#[test]
fn a_state_without_text_keeps_the_editor() {
    let mut s = sample();
    s.summary = TextEdit::new("corrigé à la main");
    s.apply(MeetingsState { selected: Some("a".into()), summary_rev: 3, ..Default::default() });
    assert_eq!(s.summary.text, "corrigé à la main");
    assert_eq!(s.segments.len(), 3);
    s.apply(MeetingsState { summary: Some("nouveau".into()), segments: Some(vec![]), ..Default::default() });
    assert_eq!((s.summary.text.as_str(), s.segments.len()), ("nouveau", 0));
}

#[test]
fn typing_is_sent_once_with_its_meeting() {
    let mut s = sample();
    assert_eq!(s.typed(), None);
    s.summary = TextEdit::new("CR corrigé");
    assert_eq!(s.typed(), Some(Out::MeetingSummary { id: "a".into(), text: "CR corrigé".into() }));
    assert_eq!(s.typed(), None);
    // Meeting b clicked, its text not arrived yet: what is typed still belongs to a.
    s.state.selected = Some("b".into());
    s.summary = TextEdit::new("CR corrigé encore");
    assert_eq!(s.typed(), Some(Out::MeetingSummary { id: "a".into(), text: "CR corrigé encore".into() }));
    s.state.readonly = true;
    s.summary = TextEdit::new("pendant le traitement");
    assert_eq!(s.typed(), None);
}
