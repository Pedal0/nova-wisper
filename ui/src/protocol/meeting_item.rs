use serde::Deserialize;

#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
pub struct MeetingItem {
    pub id: String,
    pub title: String,
    pub state: String,
}
