use super::constants::DROP_RATE;
use super::tab_drop::TabDrop;

impl TabDrop {
    /// Eases the drop toward tab `target` (an exponential ease at `DROP_RATE`): true while it still moves, so Rune
    /// draws another frame.
    pub fn ease(&mut self, target: usize, now: f64) -> bool {
        let dt = (now - self.last).clamp(0.0, 0.1) as f32;
        self.last = now;
        let target = target as f32;
        let at = self.at.get_or_insert(target);
        let d = target - *at;
        if d.abs() < 0.002 {
            *at = target;
            return false;
        }
        *at += d * (1.0 - (-dt * DROP_RATE).exp());
        true
    }
}
