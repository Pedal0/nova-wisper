use rune::{El, FileDialogOptions, col, el};
use serde_json::json;

use crate::meetings::Meetings;
use crate::protocol::Dialog;
use crate::widgets::button;

use super::actions::actions;
use super::answer_button::answer_button;
use super::label::label;
use super::page::page;
use super::reply::reply;

pub(super) fn translation(d: &Dialog) -> El {
    col().w_full().gap(10.0)
        .child(label(&d.text))
        .child(page(&d.body, 280.0, false))
        .child(actions(vec![
            answer_button("Copier pour Outlook", false, json!({"action": "copy"})),
            button("Exporter HTML…", false, |s: &mut Meetings, tx| {
                let id = s.draft.id.clone();
                let options = FileDialogOptions { title: "Exporter la traduction".into(), file_name: Some("traduction.html".into()),
                                                  ..FileDialogOptions::new().filter("Traduction HTML", &["html"]) };
                tx.save_file(options, move |_: &mut Meetings, result, _| {
                    if let Ok(Some(path)) = result {
                        reply(&id, json!({"action": "export", "path": path.to_string_lossy()}));
                    }
                });
            }),
            el().grow(1.0),
            answer_button("Fermer", true, json!({"action": "close"})),
        ]))
}
