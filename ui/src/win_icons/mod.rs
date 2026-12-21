//! An executable's real icon and its "FileDescription", read through Win32 for the Applications window.

mod exe_description;
mod exe_icon_rgba;
#[cfg(all(test, windows))]
mod tests;
mod to_rgba;
#[cfg(windows)]
mod wide;

pub use exe_description::exe_description;
pub use exe_icon_rgba::exe_icon_rgba;
