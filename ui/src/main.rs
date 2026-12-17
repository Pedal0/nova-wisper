//! nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

mod apps;
mod dialogs;
mod lens;
mod meetings;
mod notes;
mod pill;
mod protocol;
mod settings;
mod theme;
mod tray;
mod widgets;
mod win_icons;

use std::io::BufRead;

use rune::{App, AppHandle, AppSpec, ColorScheme, OverlayHandle, WindowSpec, el};

use protocol::{In, Out, emit, parse_line};

/// Reddit Sans (text) and JetBrains Mono (paths, addresses), SIL OFL; licences in `fonts/`.
const FONTS: &[&[u8]] = &[
    include_bytes!("../fonts/RedditSans-Variable.ttf"),
    include_bytes!("../fonts/JetBrainsMono-Variable.ttf"),
];

/// Rune's headless tooling flags: with one of these, preview windows replace the live UI.
const TOOLING_FLAGS: &[&str] =
    &["--snap", "--trace", "--tree", "--frames", "--strip", "--first-pixels", "--list-scenes", "--list-windows"];

/// What the stdin thread drives.
struct Dispatcher {
    pill: OverlayHandle<pill::Pill>,
    tray: Option<rune::Tray>,
    recording: bool,
    notes: AppHandle<notes::Notes>,
    apps: AppHandle<apps::Apps>,
    settings: AppHandle<settings::Settings>,
    meetings: AppHandle<meetings::Meetings>,
}

impl Dispatcher {
    fn handle(&mut self, msg: In) {
        match msg {
            In::PillShow | In::PillHide | In::PillText { .. } | In::PillFlash { .. } | In::PillConfig { .. } | In::PillPhase { .. } => {
                pill::send(&self.pill, msg)
            }
            In::Tray(state) => {
                if let Some(tray) = &self.tray {
                    if state.recording != self.recording {
                        self.recording = state.recording;
                        let _ = tray.set_icon(tray::icon(state.recording));
                        tray.set_tooltip(if state.recording { "Nova — enregistrement en cours" } else { "Nova" });
                    }
                    tray.set_menu(tray::menu(&state));
                }
            }
            In::Notes { items, open } => {
                self.notes.update(move |s, _| s.set_items(items));
                if open {
                    self.notes.open();
                    self.notes.focus();
                }
            }
            In::Apps(state) => {
                let open = state.open;
                self.apps.update(move |s, _| s.set_state(state));
                if open {
                    self.apps.open();
                    self.apps.focus();
                }
            }
            In::Settings(state) => {
                let open = state.open;
                self.settings.update(move |s, _| s.set_state(state));
                if open {
                    self.settings.open();
                    self.settings.focus();
                }
            }
            In::Meetings(state) => {
                let open = state.open;
                self.meetings.update(move |s, _| s.apply(state));
                if open {
                    self.meetings.open();
                    self.meetings.focus();
                }
            }
            // The stdin loop stops on Quit before it gets here; no wildcard, so a new message must be routed.
            In::Quit => {}
        }
    }
}

/// A Nova window: transparent, so its glass root can show Windows' blur of the desktop behind it.
fn glass<S: 'static>(spec: AppSpec<S>) -> App<S> {
    App::new(spec).window_options(rune::WindowOptions { transparent: true, ..Default::default() }).compositor(lens::Glass::default())
}

fn spec<S>(title: &'static str, size: (f32, f32), init: fn() -> S, view: fn(&S, &mut rune::Cx<S>) -> rune::El) -> AppSpec<S> {
    AppSpec { fonts: FONTS, families: theme::FAMILIES, ..AppSpec::new(title, size, init, view) }
}

fn main() {
    let tooling = std::env::args().any(|a| TOOLING_FLAGS.contains(&a.as_str()));
    rune::run_windows(move |_displays| -> Vec<rune::AnyWindowSpec> {
        if tooling {
            let preview = AppSpec { scenes: pill::PREVIEW_SCENES, ..spec("Nova pill", (500.0, 120.0), pill::preview_init, pill::preview_view) };
            let notes = AppSpec { scenes: notes::PREVIEW_SCENES, ..spec("Notes", (360.0, 480.0), notes::Notes::default, notes::view) };
            let settings = AppSpec { scenes: settings::PREVIEW_SCENES, ..spec("Paramètres", (640.0, 600.0), settings::Settings::default, settings::view) };
            let meetings = AppSpec { scenes: meetings::PREVIEW_SCENES, ..spec("Réunions", (1040.0, 700.0), meetings::Meetings::default, meetings::view) };
            let apps = AppSpec { scenes: apps::PREVIEW_SCENES, ..spec("Applications", (400.0, 560.0), apps::Apps::default, apps::view) };
            return vec![WindowSpec::new("nova-pill", preview).into(), WindowSpec::new("notes", notes).into(), WindowSpec::new("apps", apps).into(), WindowSpec::from_app("settings", glass(settings)).into(), WindowSpec::from_app("meetings", glass(meetings)).into()];
        }
        let host = App::new(spec("Nova", (1.0, 1.0), || (), |_, _| el())).windowless();
        // Windows start hidden; Nova opens them (tray clicks, "nova note …").
        let notes_app = glass(spec("Notes", (360.0, 480.0), notes::Notes::default, notes::view)).windowless();
        let notes = notes_app.handle();
        notes.set_color_scheme(ColorScheme::Dark);
        let apps_app = glass(spec("Applications", (400.0, 560.0), apps::Apps::default, apps::view)).windowless();
        let apps = apps_app.handle();
        apps.set_color_scheme(ColorScheme::Dark);
        let settings_app = glass(spec("Paramètres", (640.0, 600.0), settings::Settings::default, settings::view)).windowless();
        let settings = settings_app.handle();
        settings.set_color_scheme(ColorScheme::Dark);
        let meetings_app = glass(spec("Réunions", (1040.0, 700.0), meetings::Meetings::default, meetings::view))
            .windowless()
            .on_close(meetings::on_close)
            .turn_scope(|_| {}, meetings::after_turn);
        let meetings = meetings_app.handle();
        meetings.set_color_scheme(ColorScheme::Dark);
        let mut dispatcher = Dispatcher { pill: pill::pill_overlay(&host.handle()), tray: tray::create(), recording: false, notes, apps, settings, meetings };
        let quit = host.handle();
        std::thread::spawn(move || {
            for line in std::io::stdin().lock().lines() {
                // A read error means the pipe is gone (Nova exited): stop like on EOF.
                let Ok(line) = line else { break };
                match parse_line(&line) {
                    Some(In::Quit) => break,
                    Some(msg) => dispatcher.handle(msg),
                    None => {}
                }
            }
            quit.quit();
        });
        emit(&Out::Ready);
        vec![WindowSpec::from_app("host", host).into(), WindowSpec::from_app("notes", notes_app).into(), WindowSpec::from_app("apps", apps_app).into(), WindowSpec::from_app("settings", settings_app).into(), WindowSpec::from_app("meetings", meetings_app).into()]
    });
}

