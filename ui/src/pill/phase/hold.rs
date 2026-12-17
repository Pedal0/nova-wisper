use super::Phase;

impl Phase {
    /// The least time a stage stays before the next queued one shows (PR #9: 220, 400 and 280 ms).
    pub(crate) fn hold(self) -> f64 {
        match self {
            Phase::Processing => 0.22,
            Phase::Final => 0.40,
            Phase::Inserting => 0.28,
            _ => 0.0,
        }
    }
}
