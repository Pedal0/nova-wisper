use crate::pill::constants::TYPE_STEP;

use super::Pill;

impl Pill {
    /// Retypes only what changed: a shortened correction is cut, a longer one keeps the common prefix.
    pub(super) fn set_text(&mut self, text: &str, now: f64) {
        let new: Vec<char> = text.chars().collect();
        let common = self.target[..self.shown].iter().zip(&new).take_while(|(a, b)| a == b).count();
        self.target = new;
        self.shown = common;
        self.next_char_at = now + TYPE_STEP;
    }
}
