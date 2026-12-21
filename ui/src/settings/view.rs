use rune::{Cx, El, ScrollSpec, col, row, text};

use crate::protocol::emit;
use crate::theme;
use crate::widgets::button;

use super::constants::HINT;
use super::extras::extras;
use super::field_line::field_line;
use super::settings::Settings;

pub fn view(s: &Settings, cx: &mut Cx<Settings>) -> El {
    let acrylic = cx.window_backdrop().is_active();
    let at = s.drop.shown(s.tab, cx.is_reduced_motion());
    // Glass bubbles: a blue drop slides to the selected one, merging into each on its way.
    let tabs = row().w_full().px(12.0).pt(12.0).pb(8.0).gap(8.0)
        .children(s.sections.iter().enumerate().map(|(i, section)| {
            let selected = i == s.tab;
            let tab = row().key(format!("tab-{i}")).h(30.0).px(14.0).center_y().radius(15.0)
                .role("tab").label(section.title.clone())
                .child(crate::lens::bubble(i, at, 15.0))
                .child(text(section.title.clone()).key("label").font(theme::button()).color(if selected { theme::ink() } else { theme::muted() }))
                .on_press_tx(move |s: &mut Settings, _| s.tab = i);
            if selected { tab } else { tab.hover_fill(theme::panel_hover()) }
        }));
    let mut page = col().w_full().px(12.0).pb(12.0).gap(12.0);
    if let Some(section) = s.sections.get(s.tab) {
        let mut card = theme::card(acrylic).w_full().px(14.0).py(6.0)
            .children(section.fields.iter().map(|f| field_line(s, &f.key, &f.label, &f.choices)));
        if let Some(extra) = extras(s, &section.title) {
            card = card.child(extra.pb(8.0));
        }
        page = page.child(card);
        if !section.note.is_empty() {
            page = page.child(text(section.note.clone()).font(theme::meta()).color(theme::muted()).wrap().w_full().px(4.0));
        }
    }
    let (message, ok) = s.status.as_ref().map_or((HINT.to_string(), true), |st| (st.text.clone(), st.ok));
    let footer = row().w_full().px(16.0).py(10.0).gap(12.0).center_y().border_sides([1.0, 0.0, 0.0, 0.0], theme::hairline())
        .child(text(message).font(theme::meta()).color(if ok { theme::muted() } else { theme::danger() }).wrap().grow(1.0).min_w(0.0))
        .child(button("Enregistrer", true, |s: &mut Settings, _| emit(&s.finish())));
    theme::glass_window(col().w_full().h_full(), acrylic)
        .child(tabs)
        .child(page.scroll(ScrollSpec { stick_bottom: false }).grow(1.0).min_h(0.0))
        .child(footer)
}
