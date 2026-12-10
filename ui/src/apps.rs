//! The Applications window: apps "nova ouvre …" can launch, and the command assistant's settings.
//! Python owns launcher.json; the API key never comes here (`has_key` only).

use std::collections::HashMap;
use std::path::Path;

use rune::{Cx, El, FileDialogOptions, Pixels, ScrollSpec, TextEdit, col, el, row, text, text_input};

use crate::notes::{TRASH, button, icon_button};
use crate::protocol::{AppEntry, AppsState, Llm, Out, Status, emit};
use crate::theme;
use crate::win_icons::{exe_description, exe_icon_rgba};

pub struct Adding {
    pub path: String,
    pub exe: String,
    pub name: TextEdit,
}

pub struct Apps {
    pub items: Vec<AppEntry>,
    pub llm: Llm,
    pub status: Option<Status>,
    pub adding: Option<Adding>,
    pub editing_llm: bool,
    pub base_url: TextEdit,
    pub model: TextEdit,
    pub api_key: TextEdit,
    hovered: Option<String>,
    /// Real icons by path, read once from each executable.
    icons: HashMap<String, Option<Pixels>>,
}

impl Default for Apps {
    fn default() -> Self {
        Self {
            items: Vec::new(),
            llm: Llm { base_url: String::new(), model: String::new(), has_key: false },
            status: None,
            adding: None,
            editing_llm: false,
            base_url: TextEdit::new(""),
            model: TextEdit::new(""),
            api_key: TextEdit::new(""),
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
        self.llm = state.llm;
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

    pub fn begin_llm_edit(&mut self) {
        self.base_url = TextEdit::new(self.llm.base_url.clone());
        self.model = TextEdit::new(self.llm.model.clone());
        self.api_key = TextEdit::new("");
        self.editing_llm = true;
    }

    /// The key travels only when the user typed a new one; otherwise Python keeps the stored key.
    pub fn finish_llm_edit(&mut self) -> Out {
        self.editing_llm = false;
        let key = self.api_key.text.trim().to_string();
        Out::LlmSave {
            base_url: self.base_url.text.trim().to_string(),
            model: self.model.text.trim().to_string(),
            api_key: (!key.is_empty()).then_some(key),
        }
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

fn field(label: &'static str, edit: &TextEdit, placeholder: &str, secure: bool, route: fn(&mut Apps) -> &mut TextEdit) -> El {
    let mut input = text_input(edit, theme::meta().family(rune::tok::Family::Mono)).single_line().on_edit(route)
        .placeholder(placeholder.to_string(), theme::muted())
        .px(10.0).py(6.0).radius(theme::R_CONTROL).fill(theme::ground()).color(theme::ink());
    if secure {
        input = input.secure();
    }
    row().w_full().gap(10.0).center_y()
        .child(text(label).font(theme::meta()).color(theme::muted()).w(84.0))
        .child(input.grow(1.0))
}

fn assistant(s: &Apps) -> El {
    let label = text("ASSISTANT DE COMMANDES").font(theme::meta()).color(theme::muted());
    if s.editing_llm {
        let key_hint = if s.llm.has_key { "inchangée" } else { "aucune" };
        return col().w_full().px(8.0).gap(8.0).child(label)
            .child(col().w_full().padding(12.0).gap(8.0).radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
                .child(field("Serveur", &s.base_url, "http://localhost:11434/v1", false, |s| &mut s.base_url))
                .child(field("Clé API", &s.api_key, key_hint, true, |s| &mut s.api_key))
                .child(field("Modèle", &s.model, "qwen3:8b", false, |s| &mut s.model))
                .child(row().gap(8.0).justify_end()
                    .child(button("Annuler", false, |s: &mut Apps, _| s.editing_llm = false))
                    .child(button("Enregistrer les réglages", true, |s: &mut Apps, _| emit(&s.finish_llm_edit())))));
    }
    let host = s.llm.base_url.split("://").nth(1).unwrap_or(&s.llm.base_url).split('/').next().unwrap_or_default().to_string();
    let model = if s.llm.model.is_empty() { "Non configuré".to_string() } else { s.llm.model.clone() };
    col().w_full().px(8.0).gap(8.0).child(label)
        .child(row().w_full().padding(12.0).gap(12.0).center_y().radius(theme::R_CARD).fill(theme::panel()).border_gradient(1.0, theme::rim_top(), theme::rim_bottom())
            .child(col().grow(1.0).min_w(0.0)
                .child(text(model).font(theme::meta().family(rune::tok::Family::Mono)).color(theme::ink()))
                .child(text(host).font(theme::meta()).color(theme::muted())))
            .child(button("Modifier", false, |s: &mut Apps, _| s.begin_llm_edit())))
}

pub fn view(s: &Apps, _: &mut Cx<Apps>) -> El {
    let header = row().w_full().px(16.0).pt(14.0).pb(10.0).gap(8.0).center_y()
        .child(text("Applications").font(theme::title()).color(theme::ink()))
        .child(text(s.items.len().to_string()).font(theme::meta()).color(theme::muted()));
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
    body = body.child(assistant(s));
    theme::glass_window(col().w_full().h_full())
        .child(header)
        .child(body.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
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
        llm: Llm { base_url: "http://localhost:11434/v1".into(), model: "qwen3:8b".into(), has_key: true },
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
            llm: Llm { base_url: "http://localhost:11434/v1".into(), model: "qwen3:8b".into(), has_key: false },
            open: true,
            status: None,
        });
    }),
    ("apps-assistant-open", |s| {
        *s = sample();
        s.begin_llm_edit();
    }),
    ("apps-adding", |s| {
        *s = sample();
        s.begin_add(r"C:\Program Files\Steam\steam.exe");
    }),
];


#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::{AppEntry, Llm, Out};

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

    #[test]
    fn the_key_is_sent_only_when_a_new_one_is_typed() {
        let mut apps = Apps::default();
        apps.set_state(AppsState {
            items: vec![AppEntry { name: "Discord".into(), path: "d.exe".into(), exe: None }],
            llm: Llm { base_url: "http://localhost:11434/v1".into(), model: "qwen3:8b".into(), has_key: true },
            open: false,
            status: None,
        });
        apps.begin_llm_edit();
        assert_eq!(apps.finish_llm_edit(), Out::LlmSave { base_url: "http://localhost:11434/v1".into(), model: "qwen3:8b".into(), api_key: None });
        apps.begin_llm_edit();
        apps.api_key.text = "nouvelle-cle".into();
        assert!(matches!(apps.finish_llm_edit(), Out::LlmSave { api_key: Some(k), .. } if k == "nouvelle-cle"));
    }
}
