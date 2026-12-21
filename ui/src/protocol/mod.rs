//! Messages between Nova (Python) and this UI: UTF-8 JSON, one object per line.

mod app_entry;
mod apps_state;
mod choice;
mod dialog;
mod emit;
mod field;
mod in_msg;
mod meeting_item;
mod meetings_state;
mod model_entry;
mod note;
mod out_msg;
mod parse_line;
mod section;
mod segment;
mod settings_state;
mod status;
#[cfg(test)]
mod tests;
mod tray_state;
mod value;

pub use app_entry::AppEntry;
pub use apps_state::AppsState;
pub use choice::Choice;
pub use dialog::Dialog;
pub use emit::emit;
pub use field::Field;
pub use in_msg::In;
pub use meeting_item::MeetingItem;
pub use meetings_state::MeetingsState;
pub use model_entry::ModelEntry;
pub use note::Note;
pub use out_msg::Out;
pub use parse_line::parse_line;
pub use section::Section;
pub use segment::Segment;
pub use settings_state::SettingsState;
pub use status::Status;
pub use tray_state::TrayState;
pub use value::Value;
