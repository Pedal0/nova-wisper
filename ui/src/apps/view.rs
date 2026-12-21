use rune::{Cx, El, FileDialogOptions, ScrollSpec, col, row, text};

use crate::protocol::{Out, emit};
use crate::theme;
use crate::widgets::button;

use super::add_row::add_row;
use super::app_row::app_row;
use super::apps::Apps;

pub fn view(s: &Apps, cx: &mut Cx<Apps>) -> El {
    let acrylic = cx.window_backdrop().is_active();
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
        list = list.child(add_row(adding, acrylic));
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
    theme::glass_window(col().w_full().h_full(), acrylic)
        .child(header)
        // The faded edges show that more apps are hidden above or below.
        .child(body.scroll(ScrollSpec { stick_bottom: false }).scroll_edge_fade(24.0).grow(1.0).min_h(0.0))
        .child(footer)
}
