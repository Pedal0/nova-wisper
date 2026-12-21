use crate::protocol::{AppEntry, AppsState, Status};

use super::apps::Apps;

pub(super) fn sample() -> Apps {
    let app = |name: &str, path: &str| AppEntry { name: name.into(), path: path.into(), exe: None };
    let mut apps = Apps::default();
    apps.set_state(AppsState {
        items: vec![
            app("Discord", r"C:\Users\me\AppData\Local\Discord\Update.exe"),
            app("Spotify", r"C:\Users\me\AppData\Roaming\Spotify\Spotify.exe"),
            app("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            app("VS Code", r"C:\Users\me\AppData\Local\Programs\Microsoft VS Code\Code.exe"),
        ],
        open: true,
        status: Some(Status { text: "« Discord » ajoutée.".into(), ok: true }),
    });
    apps
}
