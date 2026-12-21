//! The Paramètres window: Python sends its tabs and fields (src/wisper/settings/constants.py stays the one list of them),
//! this window edits drafts and sends them all back; Python converts, validates and answers with a status.

mod choice_label;
mod choose;
mod constants;
mod draft;
mod extras;
mod field_line;
mod finish;
mod input;
mod line;
mod poll;
mod sample;
mod segmented;
mod set_state;
mod settings;
#[cfg(test)]
mod tests;
mod text_mut;
mod toggle;
mod view;

pub use constants::PREVIEW_SCENES;
pub use poll::poll;
pub use settings::Settings;
pub use view::view;
