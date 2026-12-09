//! nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

mod pill;
mod protocol;
mod theme;
mod tray;

use std::io::BufRead;

use rune::{App, AppSpec, OverlayHandle, WindowSpec, el};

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
}

impl Dispatcher {
    fn handle(&mut self, msg: In) {
        match msg {
            In::PillShow | In::PillHide | In::PillText { .. } | In::PillFlash { .. } => pill::send(&self.pill, msg),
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
            _ => {}
        }
    }
}

fn spec<S>(title: &'static str, size: (f32, f32), init: fn() -> S, view: fn(&S, &mut rune::Cx<S>) -> rune::El) -> AppSpec<S> {
    AppSpec { fonts: FONTS, families: theme::FAMILIES, ..AppSpec::new(title, size, init, view) }
}

fn main() {
    let tooling = std::env::args().any(|a| TOOLING_FLAGS.contains(&a.as_str()));
    rune::run_windows(move |_displays| -> Vec<rune::AnyWindowSpec> {
        if tooling {
            let preview = AppSpec { scenes: pill::PREVIEW_SCENES, ..spec("Nova pill", (420.0, 110.0), pill::preview_init, pill::preview_view) };
            return vec![WindowSpec::new("nova-pill", preview).into()];
        }
        let host = App::new(spec("Nova", (1.0, 1.0), || (), |_, _| el())).windowless();
        let mut dispatcher = Dispatcher { pill: pill::pill_overlay(&host.handle()), tray: tray::create(), recording: false };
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
        vec![WindowSpec::from_app("host", host).into()]
    });
}
