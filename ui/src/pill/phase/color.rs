use rune::Color;

use crate::theme;

use super::Phase;

impl Phase {
    pub(crate) fn color(self) -> Color {
        match self {
            Phase::Listening | Phase::Preview => theme::phase_listen(),
            Phase::Processing => theme::phase_process(),
            Phase::Final => theme::phase_final(),
            Phase::Inserting | Phase::Inserted => theme::phase_insert(),
            Phase::Status => theme::phase_status(),
        }
    }
}
