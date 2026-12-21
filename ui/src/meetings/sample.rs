use crate::protocol::{MeetingsState, Segment};

use super::meetings::Meetings;

pub(super) fn sample() -> Meetings {
    let mut s = Meetings::default();
    let line = |id: &str, when: &str, speaker: &str, text: &str| Segment { id: id.into(), when: when.into(), speaker: speaker.into(), text: text.into() };
    let item = |id: &str, title: &str, state: &str| crate::protocol::MeetingItem { id: id.into(), title: title.into(), state: state.into() };
    s.apply(MeetingsState {
        open: true,
        status: "Réunion enregistrée".into(),
        items: vec![item("a", "Point hebdo produit", "Prête"), item("b", "Revue budget T1", "À transcrire"), item("c", "Réunion 08/12/2026 14:00", "Interrompue")],
        selected: Some("a".into()),
        segment: Some("s2".into()),
        segments: Some(vec![
            line("s1", "00:00:03 micro", "Alex", "Bonjour à tous, on commence par le point sur la nouvelle interface."),
            line("s2", "00:00:11 PC", "Camille", "La pastille est prête, il reste la fenêtre des réunions et le build."),
            line("s3", "00:00:24 micro", "Alex", "Parfait. On vise une version testable pour vendredi."),
        ]),
        summary: Some("Objet : Point hebdo produit\n\nDécisions\n- Version testable vendredi.\n\nActions\n- Camille : terminer la fenêtre des réunions.".into()),
        ..Default::default()
    });
    s
}
