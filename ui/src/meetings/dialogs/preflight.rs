use rune::{El, col, el, text};
use serde_json::json;

use crate::meetings::Meetings;
use crate::protocol::Dialog;
use crate::theme;
use crate::widgets::button;

use super::actions::actions;
use super::answer_button::answer_button;
use super::choices::choices;
use super::device::device;
use super::input::input;
use super::label::label;
use super::reply::reply;
use super::toggle::toggle;

pub(super) fn preflight(s: &Meetings, d: &Dialog) -> El {
    let devices = |list: &[String]| list.iter().map(|n| (n.clone(), device(n))).collect::<Vec<_>>();
    col().w_full().gap(8.0)
        .child(label("Titre"))
        .child(input(&s.draft.title, |s| &mut s.draft.title).placeholder("Réunion du jour".to_string(), theme::muted()))
        .child(label("Microphone"))
        .child(choices(devices(&d.microphones), &s.draft.microphone, |s, v| s.draft.microphone = v))
        .child(label("Son PC (sortie de Teams / Jabber)"))
        .child(choices(devices(&d.outputs), &s.draft.output, |s, v| s.draft.output = v))
        .child(text(d.status.clone()).font(theme::meta()).color(theme::focus()).wrap().w_full())
        .child(text(d.text.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full())
        .child(toggle("Les participants sont informés de l’enregistrement.", s.draft.informed, |s| s.draft.informed = !s.draft.informed))
        .child(toggle("Préparer le CR en continu (chaque envoi de texte à confirmer)", s.draft.live_minutes,
                      |s| s.draft.live_minutes = !s.draft.live_minutes))
        .child(actions(vec![
            button("Tester les niveaux (5 s)", false, |s: &mut Meetings, _| {
                let d = &s.draft;
                reply(&d.id, json!({"action": "probe", "microphone": d.microphone, "output": d.output}));
            }),
            el().grow(1.0),
            answer_button("Annuler", false, json!({"action": "cancel"})),
            button("Démarrer l’enregistrement", true, |s: &mut Meetings, _| {
                let d = &s.draft;
                reply(&d.id, json!({"action": "start", "title": d.title.text.trim(), "microphone": d.microphone,
                                    "output": d.output, "informed": d.informed, "live_minutes": d.live_minutes}));
            }),
        ]))
}
