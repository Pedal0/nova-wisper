use crate::pill::constants::{APPEAR, TYPE_STEP};

use super::Pill;

impl Pill {
    /// Advances typing, the flash timer and the fade; `Some(false)` once a fade-out has finished.
    pub fn tick(&mut self, now: f64) -> Option<bool> {
        self.clock = now;
        self.advance(now);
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
}
