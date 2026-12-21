use crate::protocol::{AppEntry, AppsState};

use super::apps::Apps;
use super::sample::sample;

pub const PREVIEW_SCENES: &[(&str, fn(&mut Apps))] = &[
    ("apps-sample", |s| {
        *s = sample();
        s.hovered = Some("Discord".into());
    }),
    ("apps-empty", |s| *s = Apps::default()),
    ("apps-real-icons", |s| {
        let app = |name: &str, path: &str| AppEntry { name: name.into(), path: path.into(), exe: None };
        *s = Apps::default();
        s.set_state(AppsState {
            items: vec![
                app("Bloc-notes", r"C:\Windows\System32\notepad.exe"),
                app("Explorateur", r"C:\Windows\explorer.exe"),
                app("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                app("Invite de commandes", r"C:\Windows\System32\cmd.exe"),
            ],
            open: true,
            status: None,
        });
    }),
    ("apps-many", |s| {
        *s = Apps::default();
        s.set_state(AppsState {
            items: (1..=12).map(|i| AppEntry { name: format!("Application {i}"), path: format!(r"C:\Apps\app{i}.exe"), exe: None }).collect(),
            open: true,
            status: None,
        });
    }),
    ("apps-adding", |s| {
        *s = sample();
        s.begin_add(r"C:\Program Files\Steam\steam.exe");
    }),
];
