//! The tray icon and its native menu, rebuilt from each `tray` state Nova sends.
//! The menu is the native Windows one: it cannot take the glass look.

mod create;
mod icon;
mod menu;
#[cfg(test)]
mod tests;

pub use create::create;
pub use icon::icon;
pub use menu::menu;
pub use rune::TrayItem;
