//! The Notes window: notes dictated with "nova note …", newest first; Python owns notes.json.

mod begin_edit;
mod card;
mod constants;
mod default;
mod finish_edit;
mod notes;
mod sample;
mod set_items;
#[cfg(test)]
mod tests;
mod view;

pub use constants::PREVIEW_SCENES;
pub use notes::Notes;
pub use view::view;
