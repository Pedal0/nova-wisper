use std::time::Duration;

use crate::protocol::In;

use super::pill::Pill;
use super::preview::preview;
use super::preview_init::preview_init;

pub(super) const TYPE_STEP: f64 = 0.026; // seconds per typed character
pub(super) const APPEAR: f64 = 0.336; // drop to pill, as 21 tkinter ticks of 16 ms
pub(super) const FRAME: Duration = Duration::from_millis(16);
pub(super) const BAR_FREQS: [f32; 5] = [1.00, 1.35, 0.75, 1.60, 0.90];
pub(super) const BAR_PHASES: [f32; 5] = [0.00, 0.52, 1.15, 1.87, 2.44];
pub const HEIGHT: f32 = 64.0;
pub(super) const PAD: f32 = 5.0;
pub(super) const RISE: f32 = 40.0;

/// How long « Terminé » stays before the pill hides (PR #9: 1100 ms).
pub(super) const DONE: f64 = 1.1;

/// Seconds for the beam to run once round the edge.
pub(super) const BEAM_PERIOD: f32 = 3.5;

/// Short dashes making up the beam: enough that the colour steps blend into one gradient.
pub(super) const BEAM_DASHES: usize = 14;

pub const PREVIEW_SCENES: &[(&str, fn(&mut Pill))] = &[
    ("pill-text", |s| *s = preview_init()),
    ("pill-long", |s| *s = preview("Aujourd'hui je teste la nouvelle version de Nova, il faut vérifier la ponctuation", 10.0)),
    ("pill-drop", |s| *s = preview("", 0.12)),
    ("pill-listening", |s| *s = preview("", 10.0)),
    ("pill-processing", |s| {
        *s = preview("bonjour ceci est un test de la pastille", 10.0);
        s.apply(&In::PillPhase { phase: "processing".into(), text: None }, 10.0);
    }),
    ("pill-final", |s| {
        *s = preview("bonjour ceci est un test", 10.0);
        s.apply(&In::PillPhase { phase: "final".into(), text: Some("Bonjour, ceci est un test de la pastille.".into()) }, 10.0);
        s.tick(20.0);
    }),
    ("pill-wide", |s| {
        *s = preview("Bonjour, ceci est un test de dictée", 10.0);
        s.width = 320.0;
    }),
];
