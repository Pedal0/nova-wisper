use std::sync::OnceLock;
use std::time::Instant;

/// Seconds since the UI started: one clock for the stdin thread and the overlay's poll.
pub fn now() -> f64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_secs_f64()
}
