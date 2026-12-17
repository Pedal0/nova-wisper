//! The Applications window: apps "nova ouvre …" can launch. Python owns launcher.json; the command
//! assistant's server, model and key are edited in Paramètres (Assistant tab), which a button opens.

use std::collections::HashMap;
use std::path::Path;

use rune::{Cx, El, FileDialogOptions, Pixels, ScrollSpec, TextEdit, col, el, row, text, text_input};

use crate::protocol::{AppEntry, AppsState, Out, Status, emit};
use crate::theme;
use crate::widgets::constants::TRASH;
use crate::widgets::{button, icon_button};
use crate::win_icons::{exe_description, exe_icon_rgba};

pub struct Adding {
    pub path: String,
    pub exe: String,
    pub name: TextEdit,
}

pub struct Apps {
    pub items: Vec<AppEntry>,
    pub status: Option<Status>,
    pub adding: Option<Adding>,
    hovered: Option<String>,
    /// Real icons by path, read once from each executable.
    icons: HashMap<String, Option<Pixels>>,
}

impl Default for Apps {
    fn default() -> Self {
        Self {
            items: Vec::new(),
            status: None,
            adding: None,
            hovered: None,
            icons: HashMap::new(),
        }
    }
}

impl Apps {
    pub fn set_state(&mut self, state: AppsState) {
        for app in &state.items {
            self.icons.entry(app.path.clone()).or_insert_with(|| {
                exe_icon_rgba(Path::new(&app.path), 32).map(|(w, h, rgba)| Pixels::from_rgba(w, h, rgba))
            });
        }
        self.items = state.items;
        self.status = state.status;
    }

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

    pub fn finish_add(&mut self) -> Option<Out> {
        let adding = self.adding.take()?;
        let name = adding.name.text.trim().to_string();
        (!name.is_empty()).then_some(Out::AppAdd { name, path: adding.path, exe: adding.exe })
    }
}

fn mono() -> rune::TextStyle {
    theme::meta().family(rune::tok::Family::Mono)
}

/// The app's real icon, or its initial on a tile when the file has none.
fn app_icon(name: &str, icon: Option<&Pixels>) -> El {
    if let Some(pixels) = icon {
        return el().size(24.0, 24.0).pixels(pixels);
    }
    let initial = name.chars().next().map(|c| c.to_uppercase().to_string()).unwrap_or_default();
    el().size(24.0, 24.0).radius(6.0).fill(theme::selection()).center()
        .child(text(initial).font(theme::button()).color(theme::ink()))
}

fn app_row(s: &Apps, app: &AppEntry) -> El {
    let name = app.name.clone();
    let hovered = s.hovered.as_deref() == Some(app.name.as_str());
    let mut line = row().key(format!("app-{name}")).w_full().h(44.0).pl(10.0).pr(6.0).gap(12.0).center_y()
        .radius(theme::R_CARD).hover_fill(theme::panel())
        .child(app_icon(&app.name, s.icons.get(&app.path).and_then(Option::as_ref)))
        .child(col().grow(1.0).min_w(0.0)
            .child(text(app.name.clone()).font(theme::body()).color(theme::ink()))
            .child(text(app.path.clone()).font(mono()).color(theme::muted()).truncate()));
    if hovered {
        let remove = name.clone();
        line = line.child(icon_button(&TRASH, "Retirer", true, move |_: &mut Apps, _| emit(&Out::AppRemove { name: remove.clone() })));
    }
    line.on_hover_change(move |s: &mut Apps, on, _| {
        if on {
            s.hovered = Some(name.clone());
        } else if s.hovered.as_deref() == Some(name.as_str()) {
            s.hovered = None;
        }
    })
}

fn add_row(adding: &Adding) -> El {
    col().w_full().padding(10.0).gap(8.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
        .child(text("Nom pour la commande vocale").font(theme::meta()).color(theme::muted()))
        .child(text_input(&adding.name, theme::body()).single_line().on_edit(|s: &mut Apps| &mut s.adding.as_mut().unwrap().name)
            .px(10.0).py(7.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink()))
        .child(text(adding.path.clone()).font(mono()).color(theme::muted()).truncate())
        .child(row().gap(8.0).justify_end()
            .child(button("Annuler", false, |s: &mut Apps, _| s.adding = None))
            .child(button("Ajouter l’application", true, |s: &mut Apps, _| {
                if let Some(out) = s.finish_add() {
                    emit(&out);
                }
            })))
}

pub fn view(s: &Apps, _: &mut Cx<Apps>) -> El {
    let header = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(text("Applications").font(theme::title()).color(theme::ink()))
        .child(text(s.items.len().to_string()).font(theme::meta()).color(theme::muted()).grow(1.0))
        .child(button("Réglages de l’assistant", false, |_: &mut Apps, _| emit(&Out::SettingsOpen { tab: "Assistant".into() })));
    let mut list = col().w_full().px(8.0).gap(2.0);
    if s.items.is_empty() && s.adding.is_none() {
        list = list.child(col().padding(16.0).gap(4.0)
            .child(text("Aucune application pour l’instant.").font(theme::body()).color(theme::ink()))
            .child(text("Ajoute un .exe, puis dis « nova ouvre » suivi de son nom.").font(theme::meta()).color(theme::muted())));
    }
    list = list.children(s.items.iter().map(|a| app_row(s, a)));
    if let Some(adding) = &s.adding {
        list = list.child(add_row(adding));
    }
    let status = s.status.as_ref().map(|st| {
        row().w_full().px(16.0).pt(6.0).child(text(st.text.clone()).font(theme::meta()).color(if st.ok { theme::muted() } else { theme::danger() }))
    });
    let add = button("Ajouter une application", true, |_: &mut Apps, tx| {
        let options = FileDialogOptions { title: "Choisir une application".into(), ..FileDialogOptions::new().filter("Applications", &["exe", "lnk"]) };
        tx.open_file(options, |s: &mut Apps, result, _| {
            if let Ok(Some(path)) = result {
                s.begin_add(&path.to_string_lossy());
            }
        });
    });
    let footer = row().w_full().px(16.0).py(10.0).gap(12.0).center_y().border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text("Dis « nova ouvre Discord ».").font(theme::meta()).color(theme::muted()).grow(1.0))
        .child(add);
    let mut body = col().w_full().pb(12.0).gap(12.0).child(list);
    if let Some(status) = status {
        body = body.child(status);
    }
    theme::glass_window(col().w_full().h_full())
        .child(header)
        // The faded edges show that more apps are hidden above or below.
        .child(body.scroll(ScrollSpec { stick_bottom: false }).scroll_edge_fade(24.0).grow(1.0).min_h(0.0))
        .child(footer)
}

fn sample() -> Apps {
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


#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::Out;

    #[test]
    fn picking_a_file_prefills_the_name() {
        let mut apps = Apps::default();
        apps.begin_add(r"C:\Program Files\Discord\Discord.exe");
        let adding = apps.adding.as_ref().unwrap();
        assert_eq!((adding.name.text.as_str(), adding.exe.as_str()), ("Discord", "Discord.exe"));
        apps.begin_add(r"C:\Users\me\Desktop\Spotify.lnk");
        assert_eq!(apps.adding.as_ref().unwrap().exe, "Spotify.exe");
    }

    #[test]
    fn confirming_an_add_emits_it() {
        let mut apps = Apps::default();
        apps.begin_add(r"C:\Apps\Code.exe");
        apps.adding.as_mut().unwrap().name.text = " VS Code ".into();
        assert_eq!(
            apps.finish_add(),
            Some(Out::AppAdd { name: "VS Code".into(), path: r"C:\Apps\Code.exe".into(), exe: "Code.exe".into() })
        );
        assert!(apps.adding.is_none());
    }
}
