use super::pill::Pill;
use super::preview::preview;

pub fn preview_init() -> Pill {
    preview("Bonjour, ceci est un test de dictée", 10.0)
}
