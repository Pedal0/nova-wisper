//! The dictation pill, as the original tkinter one (overlay.py): a navy capsule at the bottom centre that
//! grows from a drop, rises 40 px into place, shows blue bars and keeps the last words of the text.

use std::time::{Duration, Instant};
use std::sync::OnceLock;

use rune::{Align, AppHandle, Color, Cx, El, OverlayHandle, OverlaySpec, ScreenEdge, Tx, el, row, text};

use crate::protocol::In;
use crate::theme;

const TYPE_STEP: f64 = 0.026; // seconds per typed character
const APPEAR: f64 = 0.336; // drop to pill, as 21 tkinter ticks of 16 ms
const FRAME: Duration = Duration::from_millis(16);
const BAR_FREQS: [f32; 5] = [1.00, 1.35, 0.75, 1.60, 0.90];
const BAR_PHASES: [f32; 5] = [0.00, 0.52, 1.15, 1.87, 2.44];
pub const HEIGHT: f32 = 58.0;
const PAD: f32 = 5.0;
const RISE: f32 = 40.0;

/// Seconds since the UI started: one clock for the stdin thread and the overlay's poll.
pub fn now() -> f64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_secs_f64()
}

/// The capsule's width while it grows: a drop (82 % of its height) widening on a smoothstep.
pub fn shape_width(t: f32, pill_w: f32, pill_h: f32) -> f32 {
    let ts = t * t * (3.0 - 2.0 * t);
    let drop = pill_h * 0.82;
    drop + ts * (pill_w - drop)
}

pub struct Pill {
    /// Where the pill is heading (shown or hidden); the native overlay hides after the fade.
    pub visible: bool,
    pub width: f32,
    native: bool,
    t: f32,
    last: f64,
    target: Vec<char>,
    shown: usize,
    next_char_at: f64,
    hide_at: Option<f64>,
    clock: f64,
    pub handle: Option<OverlayHandle<Pill>>,
}

impl Default for Pill {
    fn default() -> Self {
        Self {
            visible: false, width: 220.0, native: false, t: 0.0, last: 0.0, target: Vec::new(), shown: 0,
            next_char_at: 0.0, hide_at: None, clock: 0.0, handle: None,
        }
    }
}

impl Pill {
    /// Applies one message; `Some(true)` asks the caller to show the native overlay.
    pub fn apply(&mut self, msg: &In, now: f64) -> Option<bool> {
        match msg {
            In::PillShow => {
                self.hide_at = None;
                self.appear(now)
            }
            In::PillHide => {
                self.hide_at = None;
                self.visible = false;
                None
            }
            In::PillText { text } => {
                self.hide_at = None;
                self.set_text(text, now);
                None
            }
            In::PillFlash { text, ms } => {
                self.set_text(text, now);
                self.hide_at = Some(now + *ms as f64 / 1000.0);
                self.appear(now)
            }
            In::PillConfig { width } => {
                self.width = *width;
                None
            }
            _ => None,
        }
    }

    /// Advances typing, the flash timer and the fade; `Some(false)` once a fade-out has finished.
    pub fn tick(&mut self, now: f64) -> Option<bool> {
        self.clock = now;
        let step = ((now - self.last).max(0.0) / APPEAR) as f32;
        self.last = now;
        while self.shown < self.target.len() && now >= self.next_char_at {
            self.shown += 1;
            self.next_char_at += TYPE_STEP;
        }
        if self.hide_at.is_some_and(|at| now >= at) {
            self.hide_at = None;
            self.visible = false;
        }
        self.t = if self.visible { (self.t + step).min(1.0) } else { (self.t - step).max(0.0) };
        if !self.visible && self.t == 0.0 && self.native {
            self.native = false;
            self.set_text("", now);
            return Some(false);
        }
        None
    }

    #[cfg(test)]
    pub fn progress(&self) -> f32 {
        self.t
    }

    /// Bars and text show once the drop has nearly become the pill, as in tkinter.
    pub fn formed(&self) -> bool {
        self.t > 0.85
    }

    pub fn label(&self) -> String {
        self.target[..self.shown].iter().collect()
    }

    /// Shown for dictation with nothing heard yet; a flash always brings its own text.
    pub fn listening(&self) -> bool {
        self.target.is_empty()
    }

    fn appear(&mut self, now: f64) -> Option<bool> {
        self.visible = true;
        self.last = now;
        (!self.native).then(|| {
            self.native = true;
            true
        })
    }

    /// Retypes only what changed: a shortened correction is cut, a longer one keeps the common prefix.
    fn set_text(&mut self, text: &str, now: f64) {
        let new: Vec<char> = text.chars().collect();
        let common = self.target[..self.shown].iter().zip(&new).take_while(|(a, b)| a == b).count();
        self.target = new;
        self.shown = common;
        self.next_char_at = now + TYPE_STEP;
    }

    /// Half-heights 2..8 px, as `_update_bars`.
    fn bar_half_heights(&self) -> [f32; 5] {
        let t = self.clock as f32;
        std::array::from_fn(|i| {
            let wave = 0.6 * (0.5 + 0.5 * (t * BAR_FREQS[i] * 5.0 + BAR_PHASES[i]).sin())
                + 0.4 * (t * BAR_FREQS[i] * 2.3 + BAR_PHASES[i] * 0.7).sin().abs();
            2.0 + (6.0 * wave).floor()
        })
    }
}

/// Seconds for the beam to run once round the edge.
const BEAM_PERIOD: f32 = 3.5;

/// Short dashes making up the beam: enough that the colour steps blend into one gradient.
const BEAM_DASHES: usize = 14;

/// The beam's colour at `f` (0 = tail, 1 = head): blue to violet to amber, fading in at the tail and out at the head.
pub fn beam_color(f: f32) -> Color {
    let (blue, violet, amber) = (theme::beam_blue(), theme::beam_violet(), theme::beam_amber());
    let color = if f < 0.5 { theme::mix(blue, violet, f * 2.0) } else { theme::mix(violet, amber, (f - 0.5) * 2.0) };
    let fade = (f / 0.35).min(1.0) * ((1.0 - f) / 0.2).min(1.0);
    Color { a: color.a * fade * fade * (3.0 - 2.0 * fade), ..color }
}

/// The beam: a gradient of short dashes end to end, marching round the rounded edge with the clock.
fn beam(w: f32, h: f32, radius: f32, clock: f64, width: f32) -> impl Iterator<Item = El> {
    let perimeter = 2.0 * (w + h) - 8.0 * radius + 2.0 * std::f32::consts::PI * radius;
    let arc = (perimeter * 0.24).min(120.0) / BEAM_DASHES as f32;
    let head = (clock as f32 / BEAM_PERIOD).fract() * perimeter;
    (0..BEAM_DASHES).map(move |i| {
        el().size(w, h)
            .radius(radius)
            .border(width, beam_color((i as f32 + 0.5) / BEAM_DASHES as f32))
            .border_dash(arc, perimeter - arc)
            .border_dash_phase(head + i as f32 * arc)
            .pin(Some(0.0), Some(0.0), None, None)
    })
}

/// The overlay: the capsule centred at the top, lowered by the rise while it appears.
pub fn view(s: &Pill, _: &mut Cx<Pill>) -> El {
    let (pill_w, pill_h) = (s.width - 2.0 * PAD, HEIGHT - 2.0 * PAD);
    let t = s.t;
    let w = shape_width(t, pill_w, pill_h);
    let radius = (w / 2.0).min(pill_h / 2.0);
    let alpha = if s.visible { 1.0 - (1.0 - t) * (1.0 - t) } else { t * t };
    let rise = RISE * (1.0 - t).powf(1.6);
    let glow = el().size(w, pill_h).blur(4.0).pin(Some(0.0), Some(0.0), None, None)
        .children(beam(w, pill_h, radius, s.clock, 4.0));
    // Glass without the backdrop (an overlay cannot read the desktop): a top-lit rim and a sheen over the top half.
    let sheen = el().size((w - 2.0).max(0.0), pill_h / 2.0).radius(radius)
        .gradient(theme::pill_sheen(), Color { a: 0.0, ..theme::pill_sheen() })
        .pin(Some(1.0), Some(1.0), None, None);
    let mut capsule = el()
        .size(w, pill_h)
        .radius(radius)
        .fill(theme::pill_body())
        // Real glass: Windows blurs the desktop behind the pill (works unfocused); a light, saturated recipe keeps it clear.
        .system_material_with(rune::SystemMaterial::Glass, rune::MaterialParams::new().luminosity_opacity(0.3).tint_opacity(0.06).saturation(1.8))
        // Coloured light diffusing inside the glass from the bottom edge, drifting slowly (clipped to the capsule).
        .radial_gradient([0.5 + 0.28 * (s.clock as f32 * 0.5).sin(), 1.1], [w * 0.42, pill_h * 0.95], [
            (0.0, Color { a: 0.42, ..theme::beam_violet() }),
            (0.45, Color { a: 0.22, ..theme::beam_blue() }),
            (1.0, Color { a: 0.0, ..theme::beam_blue() }),
        ])
        .border_gradient(1.0, theme::pill_rim_top(), theme::pill_rim_bottom())
        .shadow(2.0, 8.0, theme::pill_shadow())
        .opacity(alpha)
        .pin(Some((s.width - w) / 2.0), Some(PAD + rise), None, None)
        .child(sheen)
        .child(glow)
        .children(beam(w, pill_h, radius, s.clock, 1.5));
    if s.formed() {
        // The content fades in over the last steps of the morph.
        let fade = ((t - 0.85) / 0.15).clamp(0.0, 1.0);
        let bars = row().gap(2.0).center_y().children(s.bar_half_heights().into_iter().map(|h| {
            el().size(2.5, 1.6 * h).radius(1.25).fill(theme::mix(theme::wave_lo(), theme::wave_hi(), h / 8.0))
        }));
        let chip = row().size(pill_h - 12.0, pill_h - 12.0).radius((pill_h - 12.0) / 2.0).fill(theme::pill_chip()).center().child(bars);
        let words = if s.listening() {
            text("À l’écoute…").font(theme::pill_font()).color(theme::pill_hint())
        } else {
            text(s.label()).font(theme::pill_font()).color(theme::pill_text())
        };
        let words = words.truncate_head().w((pill_w - pill_h - 18.0).max(0.0));
        capsule = capsule.child(row().h(pill_h).pl(6.0).gap(10.0).center_y().opacity(fade).child(chip).child(words));
    }
    // The root stays unfilled so everything around the capsule is transparent.
    el().w_full().h_full().child(capsule)
}

/// Overlay poll: typing, the flash timer, the fade and the bars at 60 fps while shown, idle otherwise.
pub fn poll(s: &mut Pill, _: f64, tx: &mut Tx) -> bool {
    if let Some(visible) = s.tick(now()) {
        apply_visibility(s, visible);
    }
    if s.native {
        tx.wake_after(FRAME);
    }
    s.native
}

pub fn apply_visibility(s: &Pill, visible: bool) {
    if let Some(handle) = &s.handle {
        if visible { handle.show() } else { handle.hide() }
    }
}

/// The pill overlay: its rest position is 80 px above the bottom edge like the tkinter pill; the extra
/// 40 px below hold the rise.
pub fn pill_overlay(host: &AppHandle<()>) -> OverlayHandle<Pill> {
    let handle = host.overlay(|| {
        let mut spec = OverlaySpec::new("nova-pill", (220.0, HEIGHT + RISE), view);
        spec.edge = ScreenEdge::Bottom;
        spec.margin = 80.0 - RISE;
        spec.align = Align::Center;
        (spec.options(Default::default()).poll(poll), Pill::default())
    });
    let me = handle.clone();
    handle.update(move |s, _| s.handle = Some(me));
    handle
}

/// Applies a pill message from the stdin thread.
pub fn send(pill: &OverlayHandle<Pill>, msg: In) {
    if let In::PillConfig { width } = msg {
        pill.resize((width, HEIGHT + RISE));
    }
    pill.update(move |s, tx| {
        if let Some(visible) = s.apply(&msg, now()) {
            apply_visibility(s, visible);
        }
        tx.wake_after(FRAME);
    });
}

/// Headless preview (`--window nova-pill --snap`): the pill over red and white stripes.
pub fn preview_view(s: &Pill, cx: &mut Cx<Pill>) -> El {
    let stripes = row().w_full().h_full().children((0..17).map(|i| {
        el().w(20.0).h_full().fill(if i % 2 == 0 { Color { r: 1.0, g: 0.0, b: 0.0, a: 1.0 } } else { Color::WHITE })
    }));
    el().w_full()
        .h_full()
        .child(stripes)
        .child(el().size(s.width, HEIGHT + RISE).pin(Some(50.0), Some(10.0), None, None).child(view(s, cx)))
}

fn preview(text: &str, until: f64) -> Pill {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&In::PillText { text: text.into() }, 0.0);
    pill.tick(until);
    pill
}

pub fn preview_init() -> Pill {
    preview("Bonjour, ceci est un test de dictée", 10.0)
}

pub const PREVIEW_SCENES: &[(&str, fn(&mut Pill))] = &[
    ("pill-text", |s| *s = preview_init()),
    ("pill-long", |s| *s = preview("Aujourd'hui je teste la nouvelle version de Nova, il faut vérifier la ponctuation", 10.0)),
    ("pill-drop", |s| *s = preview("", 0.12)),
    ("pill-listening", |s| *s = preview("", 10.0)),
    ("pill-wide", |s| {
        *s = preview("Bonjour, ceci est un test de dictée", 10.0);
        s.width = 320.0;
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
    fn flash_fades_out_then_hides() {
        let mut pill = Pill::default();
        pill.apply(&In::PillFlash { text: "Nova prête".into(), ms: 1000 }, 0.0);
        // 60 fps, as the overlay polls while shown.
        let hidden_at = (1..200).map(|k| k as f64 * 0.016).find(|&now| pill.tick(now) == Some(false));
        assert!(!pill.visible);
        let hidden_at = hidden_at.expect("the pill never hid");
        assert!((hidden_at - 1.336).abs() < 0.04, "hidden at {hidden_at}");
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
    fn hide_fades_then_clears_the_text() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        pill.apply(&text("Bonjour"), 0.0);
        pill.tick(1.0);
        assert_eq!(pill.apply(&In::PillHide, 1.0), None);
        assert_eq!(pill.tick(1.2), None);
        assert_eq!(pill.tick(1.5), Some(false));
        assert_eq!(pill.label(), "");
    }

    #[test]
    fn appears_in_about_336_ms() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        pill.tick(0.168);
        assert!((pill.progress() - 0.5).abs() < 0.01 && !pill.formed());
        pill.tick(0.4);
        assert!(pill.progress() == 1.0 && pill.formed());
    }

    #[test]
    fn morph_width_eases_from_drop_to_pill() {
        let drop = 48.0 * 0.82;
        assert!((shape_width(0.0, 210.0, 48.0) - drop).abs() < 0.01);
        assert!((shape_width(0.5, 210.0, 48.0) - (drop + 0.5 * (210.0 - drop))).abs() < 0.01);
        assert_eq!(shape_width(1.0, 210.0, 48.0), 210.0);
    }

    #[test]
    fn the_beam_fades_at_both_ends_and_blends_its_colours() {
        let (tail, middle, head) = (beam_color(0.0), beam_color(0.5), beam_color(1.0));
        assert!(tail.a < 0.01 && head.a < 0.01 && middle.a > 0.99);
        assert_eq!((middle.r, middle.b), (theme::beam_violet().r, theme::beam_violet().b));
        // Neighbouring dashes differ only a little, so no step shows.
        let step = |a: Color, b: Color| (a.r - b.r).abs().max((a.g - b.g).abs()).max((a.b - b.b).abs());
        assert!((0..13).all(|i| step(beam_color(i as f32 / 14.0), beam_color((i + 1) as f32 / 14.0)) < 0.2));
    }

    #[test]
    fn listening_until_something_is_heard() {
        let mut pill = Pill::default();
        pill.apply(&In::PillShow, 0.0);
        assert!(pill.listening());
        pill.apply(&text("Bonjour"), 0.0);
        assert!(!pill.listening());
    }

    #[test]
    fn config_sets_the_width() {
        let mut pill = Pill::default();
        assert_eq!(pill.width, 220.0);
        pill.apply(&In::PillConfig { width: 260.0 }, 0.0);
        assert_eq!(pill.width, 260.0);
    }
}