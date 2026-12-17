use crate::pill::constants::{BAR_FREQS, BAR_PHASES};

use super::Pill;

impl Pill {
    /// Half-heights 2..8 px, as `_update_bars`.
    pub(crate) fn bar_half_heights(&self) -> [f32; 5] {
        let t = self.clock as f32;
        std::array::from_fn(|i| {
            let wave = 0.6 * (0.5 + 0.5 * (t * BAR_FREQS[i] * 5.0 + BAR_PHASES[i]).sin())
                + 0.4 * (t * BAR_FREQS[i] * 2.3 + BAR_PHASES[i] * 0.7).sin().abs();
            2.0 + (6.0 * wave).floor()
        })
    }
}
