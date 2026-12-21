//! The Réunions window's dialogs, drawn as glass cards over its body; the toolbar stays usable (Stop recording
//! included). src/wisper/meetings/manager/ decides everything: each button sends the dialog's answer back and Python checks it
//! (consent before recording, an explicit Envoyer before any API request).

mod actions;
mod answer_button;
mod approve;
mod choices;
mod confirm;
mod device;
mod draft;
mod edit;
mod export_button;
mod follow;
mod import_button;
mod input;
mod label;
mod message;
mod name;
mod overlay;
mod page;
mod preflight;
mod prose;
mod reply;
#[cfg(test)]
mod tests;
mod toggle;
mod translate;
mod translation;

pub use draft::Draft;
pub use export_button::export_button;
pub use import_button::import_button;
pub use overlay::overlay;
