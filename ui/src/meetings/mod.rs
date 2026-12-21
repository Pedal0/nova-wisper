//! The Réunions window. src/wisper/meetings/manager/ keeps the whole meeting lifecycle (recording, transcription, consent and
//! approval dialogs); this window shows what it publishes and sends back clicks and the summary as typed.

mod action;
mod after_turn;
mod apply;
mod constants;
mod dialogs;
mod meeting_row;
mod meetings;
mod meter;
mod on_close;
mod poll;
mod sample;
mod segment_row;
mod summary;
mod tabs;
#[cfg(test)]
mod tests;
mod transcript;
mod typed;
mod view;
mod with_dialog;

pub use after_turn::after_turn;
pub use constants::PREVIEW_SCENES;
pub use meetings::Meetings;
pub use on_close::on_close;
pub use poll::poll;
pub use view::view;
