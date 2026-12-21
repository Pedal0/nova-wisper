use rune::{El, FileDialogOptions};

use crate::meetings::Meetings;
use crate::protocol::{Out, emit};
use crate::widgets::button;

/// The toolbar's import: the native file dialog, then the path to Python.
pub fn import_button(types: &[String]) -> El {
    let types = types.to_vec();
    button("Importer une réunion…", false, move |_: &mut Meetings, tx| {
        let extensions: Vec<&str> = types.iter().map(String::as_str).collect();
        let options = FileDialogOptions { title: "Importer une transcription ou un enregistrement de réunion".into(),
                                          ..FileDialogOptions::new().filter("Réunions", &extensions) };
        tx.open_file(options, |_: &mut Meetings, result, _| {
            if let Ok(Some(path)) = result {
                emit(&Out::MeetingImport { path: path.to_string_lossy().into_owned() });
            }
        });
    })
}
