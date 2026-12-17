//! The Réunions window. meetings.py keeps the whole meeting lifecycle (recording, transcription, consent and
//! approval dialogs); this window shows what it publishes and sends back clicks and the summary as typed.

use rune::{Cx, El, ScrollSpec, TextEdit, col, el, row, text, text_input};

use crate::protocol::{MeetingsState, Out, Segment, emit};
use crate::theme;
use crate::widgets::button;

#[derive(Default)]
pub struct Meetings {
    pub state: MeetingsState,
    pub segments: Vec<Segment>,
    pub summary: TextEdit,
    /// The summary as Python last knew it; a difference after a turn is the user's typing.
    sent: String,
    /// The meeting whose text is in the editor: a click selects another before Python swaps the text.
    summary_for: Option<String>,
    /// What is typed or chosen in the open dialog.
    pub draft: crate::dialogs::Draft,
}

impl Meetings {
    pub fn apply(&mut self, mut state: MeetingsState) {
        if let Some(segments) = state.segments.take() {
            self.segments = segments;
        }
        if let Some(summary) = state.summary.take() {
            self.summary_for = state.selected.clone();
            self.sent = summary.clone();
            self.summary = TextEdit::new(summary);
        }
        self.state = state;
        self.draft.follow(self.state.dialog.as_ref());
    }

    /// After each turn: the typed summary goes to Python, tagged with its meeting.
    pub fn typed(&mut self) -> Option<Out> {
        let id = self.summary_for.clone()?;
        if self.state.readonly || self.summary.text == self.sent {
            return None;
        }
        self.sent = self.summary.text.clone();
        Some(Out::MeetingSummary { id, text: self.sent.clone() })
    }
}

/// Runs after every turn (`App::turn_scope`).
pub fn after_turn(s: &mut Meetings) {
    if let Some(out) = s.typed() {
        emit(&out);
    }
}

pub fn on_close(_: &mut Meetings, _: &mut rune::Tx) {
    emit(&Out::MeetingAction { id: "hide".into() });
}

fn action(label: &str, id: &'static str, primary: bool) -> El {
    button(label, primary, move |_: &mut Meetings, _| emit(&Out::MeetingAction { id: id.into() }))
}

fn meeting_row(s: &Meetings, id: &str, title: &str, state: &str) -> El {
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

fn segment_row(s: &Meetings, segment: &Segment) -> El {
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

fn tabs(s: &Meetings) -> El {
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

fn transcript(s: &Meetings) -> El {
    let list = if s.segments.is_empty() {
        col().padding(16.0).child(text("Aucun passage transcrit pour l’instant.").font(theme::body()).color(theme::muted()))
    } else {
        col().w_full().gap(2.0).children(s.segments.iter().map(|segment| segment_row(s, segment)))
    };
    col().w_full().h_full().gap(10.0)
        .child(list.scroll(ScrollSpec { stick_bottom: s.state.recording }).grow(1.0).min_h(0.0))
        .child(row().gap(8.0)
            .child(action("Écouter", "listen", false))
            .child(action("Corriger / attribuer", "edit", false))
            .child(action("Nommer / mémoriser la voix", "name", false)))
}

fn summary(s: &Meetings) -> El {
    // Document-style (Return starts a new line) and inside a scrolling frame: a long summary stays in the box.
    let field = text_input(&s.summary, theme::body()).key("summary").on_edit(|s: &mut Meetings| &mut s.summary)
        .read_only(s.state.readonly).return_inserts_newline(true)
        .placeholder("Le compte rendu apparaît ici après Générer…".to_string(), theme::muted())
        .w_full().color(theme::ink());
    let editor = col().w_full().padding(12.0).radius(theme::R_CARD).fill(theme::panel())
        .border_gradient(1.0, theme::rim_top(), theme::rim_bottom()).child(field);
    col().w_full().h_full().gap(10.0)
        .child(row().gap(8.0)
            .child(action("Générer…", "generate", true))
            .child(action("Enregistrer les corrections", "save_summary", false))
            .child(action("Copier pour Outlook", "copy", false))
            .child(crate::dialogs::export_button())
            .child(action("Traduire le CR…", "translate", false)))
        .child(editor.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
}

fn meter(label: &str, level: f32) -> El {
    row().gap(8.0).center_y()
        .child(text(label.to_string()).font(theme::meta()).color(theme::muted()))
        .child(el().w(120.0).h(6.0).radius(3.0).fill(theme::panel_hover())
            .child(el().w(120.0 * (level / 100.0).clamp(0.0, 1.0)).h(6.0).radius(3.0).fill(theme::action())))
}

pub fn view(s: &Meetings, _: &mut Cx<Meetings>) -> El {
    let record = if s.state.recording { "Arrêter l’enregistrement" } else { "Enregistrer une réunion" };
    let toolbar = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(action(record, "record", true))
        .child(crate::dialogs::import_button(&s.state.import_types))
        .child(action("Reprendre la transcription", "resume", false))
        .child(action("Annuler le traitement", "cancel", false))
        .child(el().grow(1.0))
        .child(action("Supprimer la réunion", "delete", false));
    let list = if s.state.items.is_empty() {
        col().padding(12.0).child(text("Aucune réunion enregistrée.").font(theme::meta()).color(theme::muted()))
    } else {
        col().w_full().gap(2.0).children(s.state.items.iter().map(|m| meeting_row(s, &m.id, &m.title, &m.state)))
    };
    let right = if s.state.selected.is_none() {
        col().w_full().h_full().center()
            .child(text("Choisir une réunion dans la liste.").font(theme::body()).color(theme::muted()))
    } else {
        col().w_full().h_full().gap(10.0).child(tabs(s)).child(if s.state.tab == 1 { summary(s) } else { transcript(s) }.grow(1.0).min_h(0.0))
    };
    let body = row().w_full().px(16.0).gap(14.0)
        .child(col().w(250.0).h_full().padding(6.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
            .child(list.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0)))
        .child(right.grow(1.0).min_w(0.0));
    let level = |source: &str| s.state.levels.get(source).copied().unwrap_or(0.0);
    let mut footer = col().w_full().px(16.0).py(10.0).gap(4.0).border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(s.state.status.clone()).font(theme::meta()).color(theme::ink()).wrap().w_full());
    if !s.state.summary_status.is_empty() {
        footer = footer.child(text(s.state.summary_status.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full());
    }
    if s.state.recording {
        footer = footer.child(row().gap(20.0).pt(4.0).child(meter("Micro", level("microphone"))).child(meter("Son PC", level("system"))));
    }
    // A dialog covers the body only: the toolbar (Stop recording) stays usable while it waits.
    let middle = el().w_full().grow(1.0).min_h(0.0).child(body.w_full().h_full()).children(crate::dialogs::overlay(s));
    theme::glass_window(col().w_full().h_full())
        .child(toolbar)
        .child(middle)
        .child(footer)
}

fn with_dialog(s: &mut Meetings, dialog: crate::protocol::Dialog) {
    s.state.dialog = Some(dialog);
    s.draft.follow(s.state.dialog.as_ref());
}

fn sample() -> Meetings {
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

pub const PREVIEW_SCENES: &[(&str, fn(&mut Meetings))] = &[
    ("meetings-transcript", |s| *s = sample()),
    ("meetings-summary", |s| {
        *s = sample();
        s.state.tab = 1;
        s.state.summary_status = "Compte rendu prêt à relire et à copier dans Outlook.".into();
    }),
    ("meetings-recording", |s| {
        *s = sample();
        s.state.recording = true;
        s.state.status = "Enregistrement en cours · 00:12:41 · 182.4 Go libres · Dictée suspendue\nTraité jusqu’à 00:12:30 · Lot 75".into();
        s.state.levels = [("microphone".to_string(), 62.0), ("system".to_string(), 35.0)].into_iter().collect();
    }),
    ("meetings-empty", |s| *s = Meetings::default()),
    ("meetings-long-summary", |s| {
        *s = sample();
        s.state.tab = 1;
        let long = (1..=40).map(|n| format!("Ligne {n} du compte rendu : une décision ou une action assez longue pour revenir à la ligne dans le cadre."))
            .collect::<Vec<_>>().join("\n");
        s.summary = TextEdit::new(long);
    }),
    ("meetings-preflight", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "p".into(), kind: "preflight".into(), title: "Enregistrer une réunion".into(),
            microphones: vec!["".into(), "Micro (Shure MV7)".into(), "Micro du casque".into()],
            outputs: vec!["".into(), "Casque (Teams)".into()], microphone: "Micro (Shure MV7)".into(),
            status: "182.4 Go disponibles · C:\\Users\\me\\AppData\\Local\\Nova\\meetings".into(),
            text: "Le son de la sortie choisie et le micro seront enregistrés séparément. Le bouton Muet de Teams ne coupe pas le micro de Nova.".into(),
            live_minutes: true, ..Default::default()
        });
    }),
    ("meetings-approve", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "a".into(), kind: "approve".into(), title: "Confirmer la requête de compte rendu".into(),
            text: "Destination : http://localhost:11434/v1\nModèle : qwen3.5:4b\nLe CR sera rédigé dans la langue dominante de la transcription.".into(),
            body: "{\"title\": \"Point hebdo produit\", \"transcript\": \"[s1] 3.0s Alex: Bonjour à tous, on commence par le point sur la nouvelle interface.\"}".into(),
            stop: "Arrêter la préparation du CR".into(), ..Default::default()
        });
    }),
    ("meetings-edit", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "e".into(), kind: "edit".into(), title: "Corriger le passage".into(),
            text: "La pastille est prête, il reste la fenêtre des réunions et le build.".into(),
            speakers: vec![crate::protocol::Choice { key: "S1".into(), label: "Alex — S1".into() },
                           crate::protocol::Choice { key: "S2".into(), label: "Camille — S2".into() }],
            speaker: "S2".into(), ..Default::default()
        });
    }),
];

#[cfg(test)]
mod tests {
    use super::*;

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
}
