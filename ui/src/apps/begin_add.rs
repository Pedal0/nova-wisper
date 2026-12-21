use std::path::Path;

use rune::TextEdit;

use crate::win_icons::exe_description;

use super::adding::Adding;
use super::apps::Apps;

impl Apps {
    /// After the file picker: the name comes from the file (Task 7 reads its description).
    pub fn begin_add(&mut self, path: &str) {
        let file = Path::new(path);
        let stem = file.file_stem().and_then(|s| s.to_str()).unwrap_or_default().to_string();
        let is_link = file.extension().and_then(|e| e.to_str()).is_some_and(|e| e.eq_ignore_ascii_case("lnk"));
        let exe = if is_link { format!("{stem}.exe") } else { file.file_name().and_then(|s| s.to_str()).unwrap_or_default().to_string() };
        // The version resource names it best ("Discord"); the file name is the fallback.
        let mut name = TextEdit::new(exe_description(file).unwrap_or(stem));
        name.focused = true;
        self.adding = Some(Adding { path: path.to_string(), exe, name });
    }
}
