use rune::{AppHandle, OverlayHandle};

use crate::{apps, meetings, notes, pill, settings};

/// What the stdin thread drives.
pub(crate) struct Dispatcher {
    pub(crate) pill: OverlayHandle<pill::Pill>,
    pub(crate) tray: Option<rune::Tray>,
    pub(crate) recording: bool,
    pub(crate) notes: AppHandle<notes::Notes>,
    pub(crate) apps: AppHandle<apps::Apps>,
    pub(crate) settings: AppHandle<settings::Settings>,
    pub(crate) meetings: AppHandle<meetings::Meetings>,
}
