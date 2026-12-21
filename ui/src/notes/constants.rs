use super::notes::Notes;
use super::sample::sample;

pub(super) const HINT: &str = "Dis « nova note » puis ton texte.";

pub const PREVIEW_SCENES: &[(&str, fn(&mut Notes))] = &[
    ("notes-sample", |s| {
        *s = sample();
        s.hovered = Some("a".into());
    }),
    ("notes-empty", |s| *s = Notes::default()),
    ("notes-editing", |s| {
        *s = sample();
        s.begin_edit("b");
    }),
];
