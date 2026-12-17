use crate::protocol::In;

use super::pill::Pill;

pub(super) fn preview(text: &str, until: f64) -> Pill {
    let mut pill = Pill::default();
    pill.apply(&In::PillShow, 0.0);
    pill.apply(&In::PillText { text: text.into() }, 0.0);
    pill.tick(until);
    pill
}
