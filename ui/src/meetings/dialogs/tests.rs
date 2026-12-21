use rune::TextEdit;

use crate::protocol::Dialog;

use super::draft::Draft;

fn dialog(id: &str, kind: &str) -> Dialog {
    Dialog { id: id.into(), kind: kind.into(), name: "Alex".into(), microphone: "Micro A".into(), live_minutes: true,
             duplicate: true, ..Dialog::default() }
}

#[test]
fn a_draft_survives_refreshes_and_resets_for_a_new_dialog() {
    let mut draft = Draft::default();
    draft.follow(Some(&dialog("a", "preflight")));
    assert_eq!((draft.microphone.as_str(), draft.live_minutes, draft.informed), ("Micro A", true, false));
    draft.informed = true;
    draft.title = TextEdit::new("Point hebdo");
    draft.follow(Some(&dialog("a", "preflight"))); // Python refreshed the levels
    assert!(draft.informed && draft.title.text == "Point hebdo");
    draft.follow(Some(&dialog("b", "name")));
    assert!(!draft.informed && draft.name.text == "Alex" && !draft.include);
    draft.follow(None);
    assert!(draft.id.is_empty());
}
