use rune::{El, FileDialogOptions};

use crate::meetings::Meetings;
use crate::protocol::{Out, emit};
use crate::widgets::button;

/// The minutes' HTML export: the native save dialog, then the destination to Python.
pub fn export_button() -> El {
    button("Exporter HTML…", false, |_: &mut Meetings, tx| {
        let options = FileDialogOptions { title: "Exporter le compte rendu".into(), file_name: Some("compte-rendu.html".into()),
                                          ..FileDialogOptions::new().filter("Mail HTML", &["html"]) };
        tx.save_file(options, |_: &mut Meetings, result, _| {
            if let Ok(Some(path)) = result {
                emit(&Out::MeetingExport { path: path.to_string_lossy().into_owned() });
            }
        });
    })
}
