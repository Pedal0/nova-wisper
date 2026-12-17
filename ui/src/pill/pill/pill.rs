use std::collections::VecDeque;

use rune::OverlayHandle;

use crate::pill::phase::Phase;

pub struct Pill {
    /// Where the pill is heading (shown or hidden); the native overlay hides after the fade.
    pub visible: bool,
    pub width: f32,
    pub(crate) native: bool,
    pub(crate) t: f32,
    pub(super) last: f64,
    pub(super) target: Vec<char>,
    pub(super) shown: usize,
    pub(super) next_char_at: f64,
    pub(super) hide_at: Option<f64>,
    pub(crate) clock: f64,
    pub phase: Phase,
    pub(super) phase_at: f64,
    /// Stages that arrived while the current one still has to stay.
    pub(super) queue: VecDeque<(Phase, Option<String>)>,
    pub handle: Option<OverlayHandle<Pill>>,
}
