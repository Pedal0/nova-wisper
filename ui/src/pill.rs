//! The dictation pill: smoked transparent glass at the bottom centre, never focused.

use std::f32::consts::PI;
use std::time::{Duration, Instant};
use std::sync::OnceLock;

use rune::{Align, AppHandle, Color, Cx, El, OverlayHandle, OverlaySpec, ScreenEdge, Tx, el, row, text};

use crate::protocol::In;
use crate::theme;

const TYPE_STEP: f64 = 0.026; // seconds per typed character, as the tkinter pill
const FRAME: Duration = Duration::from_millis(33);
const BAR_FREQS: [f32; 5] = [1.00, 1.35, 0.75, 1.60, 0.90];
const BAR_PHASES: [f32; 5] = [0.00, 0.52, 1.15, 1.87, 2.44];

/// Seconds since the UI started: one clock for the stdin thread and the overlay's poll.
pub fn now() -> f64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_secs_f64()
}

#[derive(Default)]
pub struct Pill {
    pub visible: bool,
    target: Vec<char>,
    shown: usize,
    next_char_at: f64,
    hide_at: Option<f64>,
    clock: f64,
    pub handle: Option<OverlayHandle<Pill>>,
}

impl Pill {
    /// Applies one message; `Some(visible)` asks the caller to show or hide the native overlay.
    pub fn apply(&mut self, msg: &In, now: f64) -> Option<bool> {
        match msg {
            In::PillShow => {
                self.hide_at = None;
                self.set_visible(true)
            }
            In::PillHide => {
                self.hide_at = None;
                self.set_text("", now);
                self.set_visible(false)
            }
            In::PillText { text } => {
                self.hide_at = None;
                self.set_text(text, now);
                None
            }
            In::PillFlash { text, ms } => {
                self.set_text(text, now);
                self.hide_at = Some(now + *ms as f64 / 1000.0);
                self.set_visible(true)
            }
            _ => None,
        }
    }

    /// Advances typing and the flash timer; `Some(false)` when a flash just ran out.
    pub fn tick(&mut self, now: f64) -> Option<bool> {
        self.clock = now;
        while self.shown < self.target.len() && now >= self.next_char_at {
            self.shown += 1;
            self.next_char_at += TYPE_STEP;
        }
        match self.hide_at {
            Some(at) if now >= at => {
                self.hide_at = None;
                self.set_text("", now);
                self.set_visible(false)
            }
            _ => None,
        }
    }

    pub fn label(&self) -> String {
        self.target[..self.shown].iter().collect()
    }

    fn set_visible(&mut self, visible: bool) -> Option<bool> {
        let changed = self.visible != visible;
        self.visible = visible;
        changed.then_some(visible)
    }

    /// Retypes only what changed: a shortened correction is cut, a longer one keeps the common prefix.
    fn set_text(&mut self, text: &str, now: f64) {
        let new: Vec<char> = text.chars().collect();
        let common = self.target[..self.shown].iter().zip(&new).take_while(|(a, b)| a == b).count();
        self.target = new;
        self.shown = common;
        self.next_char_at = now + TYPE_STEP;
    }

    fn bar_heights(&self) -> [f32; 5] {
        let t = self.clock as f32;
        std::array::from_fn(|i| {
            let wave = 0.6 * (0.5 + 0.5 * (t * BAR_FREQS[i] * 5.0 + BAR_PHASES[i]).sin())
                + 0.4 * (t * BAR_FREQS[i] * 2.3 + BAR_PHASES[i] * 0.7).sin().abs();
            4.0 + 14.0 * wave
        })
    }
}

/// The capsule; the root stays unfilled so the overlay's corners are transparent.
pub fn view(s: &Pill, _: &mut Cx<Pill>) -> El {
    let bars = row()
        .gap(3.0)
        .center_y()
        .h(22.0)
        .children(s.bar_heights().into_iter().map(|h| el().size(3.0, h).radius(1.5).fill(Color::WHITE)));
    let capsule = row()
        .w_full()
        .h_full()
        .radius(27.0)
        .px(20.0)
        .gap(12.0)
        .center_y()
        .fill(theme::PILL_GLASS)
        .linear_gradient(PI, [(0.0, theme::PILL_SHEEN), (0.5, theme::CLEAR), (1.0, theme::CLEAR)])
        .border(1.0, theme::PILL_RIM)
        .child(bars)
        .child(text(s.label()).font(theme::pill_text()).color(Color::WHITE).truncate().grow(1.0));
    el().w_full().h_full().child(capsule)
}

/// Overlay poll: typing, the flash timer and the bars, at about 30 fps while shown, idle otherwise.
pub fn poll(s: &mut Pill, _: f64, tx: &mut Tx) -> bool {
    if let Some(visible) = s.tick(now()) {
        apply_visibility(s, visible);
    }
    if s.visible {
        tx.wake_after(FRAME);
    }
    s.visible
}

pub fn apply_visibility(s: &Pill, visible: bool) {
    if let Some(handle) = &s.handle {
        if visible { handle.show() } else { handle.hide() }
    }
}

/// The pill overlay, hosted by the windowless app; 80 pt above the bottom edge like the tkinter pill.
pub fn pill_overlay(host: &AppHandle<()>) -> OverlayHandle<Pill> {
    let handle = host.overlay(|| {
        let mut spec = OverlaySpec::new("nova-pill", (330.0, 54.0), view);
        spec.edge = ScreenEdge::Bottom;
        spec.margin = 80.0;
        spec.align = Align::Center;
        (spec.options(Default::default()).poll(poll), Pill::default())
    });
    let me = handle.clone();
    handle.update(move |s, _| s.handle = Some(me));
    handle
}

/// Applies a pill message from the stdin thread.
pub fn send(pill: &OverlayHandle<Pill>, msg: In) {
    pill.update(move |s, tx| {
        if let Some(visible) = s.apply(&msg, now()) {
            apply_visibility(s, visible);
        }
        tx.wake_after(FRAME);
    });
}

/// Headless preview (`--window nova-pill --snap`): the pill over red and white stripes.
pub fn preview_view(s: &Pill, cx: &mut Cx<Pill>) -> El {
    let stripes = row().w_full().h_full().children((0..21).map(|i| {
        el().w(20.0).h_full().fill(if i % 2 == 0 { Color { r: 1.0, g: 0.0, b: 0.0, a: 1.0 } } else { Color::WHITE })
    }));
    el().w_full()
        .h_full()
        .child(stripes)
        .child(el().size(330.0, 54.0).pin(Some(45.0), Some(28.0), None, None).child(view(s, cx)))
}

pub fn preview_init() -> Pill {
    let mut pill = Pill::default();
    pill.apply(&In::PillText { text: "Bonjour, ceci est un test de dictée".into() }, 0.0);
    pill.visible = true;
    pill.tick(100.0);
    pill
}

pub const PREVIEW_SCENES: &[(&str, fn(&mut Pill))] = &[
    ("pill-text", |s| *s = preview_init()),
    ("pill-long", |s| {
        s.apply(
            &In::PillText {
                text: "Aujourd'hui je teste la nouvelle version de Nova, il faut vérifier la ponctuation, les accents et la vitesse de transcription".into(),
            },
            0.0,
        );
        s.visible = true;
        s.tick(100.0);
    }),
];

#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::In;

    fn text(s: &str) -> In {
        In::PillText { text: s.into() }
    }

    #[test]
    fn flash_hide_is_cancelled_by_text() {
        let mut pill = Pill::default();
        assert_eq!(pill.apply(&In::PillFlash { text: "Nova en pause".into(), ms: 100 }, 0.0), Some(true));
        pill.apply(&text("Bonjour"), 0.05);
        assert_eq!(pill.tick(0.2), None);
        assert!(pill.visible);
    }

    #[test]
    fn flash_hides_after_its_duration() {
        let mut pill = Pill::default();
        pill.apply(&In::PillFlash { text: "Nova prête".into(), ms: 100 }, 0.0);
        assert_eq!(pill.tick(0.05), None);
        assert_eq!(pill.tick(0.11), Some(false));
        assert!(!pill.visible);
    }

    #[test]
    fn text_is_typed_one_char_per_26_ms() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        pill.apply(&text("abc"), 0.0);
        assert_eq!(pill.label(), "");
        pill.tick(0.027);
        assert_eq!(pill.label(), "a");
        pill.tick(1.0);
        assert_eq!(pill.label(), "abc");
    }

    #[test]
    fn a_correction_keeps_the_common_prefix() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        pill.apply(&text("Bonjour à tous"), 0.0);
        pill.tick(10.0);
        pill.apply(&text("Bonjour à toi"), 10.0);
        assert_eq!(pill.label(), "Bonjour à to");
        pill.apply(&text("Bonjour"), 10.0);
        assert_eq!(pill.label(), "Bonjour");
    }

    #[test]
    fn hide_clears_the_text() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        pill.apply(&text("Bonjour"), 0.0);
        assert_eq!(pill.apply(&In::PillHide, 1.0), Some(false));
        assert_eq!(pill.label(), "");
    }
}
