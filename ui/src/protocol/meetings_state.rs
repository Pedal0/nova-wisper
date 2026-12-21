use std::collections::BTreeMap;

use serde::Deserialize;

use super::dialog::Dialog;
use super::meeting_item::MeetingItem;
use super::segment::Segment;

/// The Réunions window, as MeetingManager (src/wisper/meetings/manager/meeting_manager/) publishes it twice a second while shown.
/// `segments` and `summary` come only when they changed (and on open), so the editor is never reset while typed in.
#[derive(Debug, Clone, PartialEq, Default, Deserialize)]
#[serde(default)]
pub struct MeetingsState {
    pub open: bool,
    pub recording: bool,
    pub busy: bool,
    pub probing: bool,
    pub status: String,
    pub summary_status: String,
    /// "microphone" / "system" → 0..100.
    pub levels: BTreeMap<String, f32>,
    pub items: Vec<MeetingItem>,
    pub selected: Option<String>,
    pub segment: Option<String>,
    pub tab: usize,
    pub summary_rev: u64,
    pub readonly: bool,
    pub segments: Option<Vec<Segment>>,
    pub summary: Option<String>,
    /// The dialog on top of MeetingManager's stack (src/wisper/meetings/manager/meeting_manager/rune/), drawn as a card over the window; Python checks every answer.
    pub dialog: Option<Dialog>,
    /// File extensions (no dot) the import accepts, for the native file dialog.
    pub import_types: Vec<String>,
}
