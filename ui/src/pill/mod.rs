//! The dictation pill: grows from a drop at the bottom centre and rises into place (the original tkinter
//! pill), glass with a coloured beam (Alex's reference), and a label over the text naming the dictation's
//! stage, paced so each one reads (PR #9's staged pill).

mod apply_visibility;
mod beam;
mod beam_color;
mod constants;
mod now;
mod phase;
mod pill;
mod pill_overlay;
mod poll;
mod preview;
mod preview_init;
mod preview_view;
mod send;
mod shape_width;
#[cfg(test)]
mod tests;
mod view;

pub use constants::PREVIEW_SCENES;
pub use pill::Pill;
pub use pill_overlay::pill_overlay;
pub use preview_init::preview_init;
pub use preview_view::preview_view;
pub use send::send;
