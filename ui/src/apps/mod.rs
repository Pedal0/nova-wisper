//! The Applications window: apps "nova ouvre …" can launch. Python owns launcher.json; the command
//! assistant's server, model and key are edited in Paramètres (Assistant tab), which a button opens.

mod add_row;
mod adding;
mod app_icon;
mod app_row;
mod apps;
mod begin_add;
mod constants;
mod default;
mod finish_add;
mod mono;
mod sample;
mod set_state;
#[cfg(test)]
mod tests;
mod view;

pub use apps::Apps;
pub use constants::PREVIEW_SCENES;
pub use view::view;
