//! nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

mod apps;
mod constants;
mod dispatcher;
mod glass;
mod lens;
mod meetings;
mod notes;
mod pill;
mod protocol;
mod settings;
mod spec;
mod theme;
mod tray;
mod widgets;
mod win_icons;

use std::io::BufRead;

use rune::{App, AppSpec, ColorScheme, WindowSpec, el};

use constants::TOOLING_FLAGS;
use dispatcher::Dispatcher;
use glass::glass;
use protocol::{In, Out, emit, parse_line};
use spec::spec;

fn main() {
    let tooling = std::env::args().any(|a| TOOLING_FLAGS.contains(&a.as_str()));
    rune::run_windows(move |_displays| -> Vec<rune::AnyWindowSpec> {
        if tooling {
            let preview = AppSpec { scenes: pill::PREVIEW_SCENES, ..spec("Nova pill", (500.0, 120.0), pill::preview_init, pill::preview_view) };
            let notes = AppSpec { scenes: notes::PREVIEW_SCENES, ..spec("Notes", (360.0, 480.0), notes::Notes::default, notes::view) };
            let settings = AppSpec { scenes: settings::PREVIEW_SCENES, poll: Some(settings::poll), ..spec("Paramètres", (640.0, 600.0), settings::Settings::default, settings::view) };
            let meetings = AppSpec { scenes: meetings::PREVIEW_SCENES, poll: Some(meetings::poll), ..spec("Réunions", (1040.0, 700.0), meetings::Meetings::default, meetings::view) };
            let apps = AppSpec { scenes: apps::PREVIEW_SCENES, ..spec("Applications", (400.0, 560.0), apps::Apps::default, apps::view) };
            // Each window through `glass` as in the app: without its compositor no glass is drawn.
            return vec![WindowSpec::new("nova-pill", preview).into(), WindowSpec::from_app("notes", glass(notes)).into(), WindowSpec::from_app("apps", glass(apps)).into(), WindowSpec::from_app("settings", glass(settings)).into(), WindowSpec::from_app("meetings", glass(meetings)).into()];
        }
        let host = App::new(spec("Nova", (1.0, 1.0), || (), |_, _| el())).windowless();
        // Windows start hidden; Nova opens them (tray clicks, "nova note …").
        let notes_app = glass(spec("Notes", (360.0, 480.0), notes::Notes::default, notes::view)).windowless();
        let notes = notes_app.handle();
        notes.set_color_scheme(ColorScheme::Dark);
        let apps_app = glass(spec("Applications", (400.0, 560.0), apps::Apps::default, apps::view)).windowless();
        let apps = apps_app.handle();
        apps.set_color_scheme(ColorScheme::Dark);
        // The tabbed windows poll while their tab drop slides.
        let settings_app = glass(AppSpec { poll: Some(settings::poll), ..spec("Paramètres", (640.0, 600.0), settings::Settings::default, settings::view) }).windowless();
        let settings = settings_app.handle();
        settings.set_color_scheme(ColorScheme::Dark);
        let meetings_app = glass(AppSpec { poll: Some(meetings::poll), ..spec("Réunions", (1040.0, 700.0), meetings::Meetings::default, meetings::view) })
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

