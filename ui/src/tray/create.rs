use rune::{Tray, TrayEvent, TraySpec};

use crate::protocol::{Out, emit};

use super::TrayItem;
use super::icon::icon;

/// The tray icon; until Nova's first state arrives it only offers "Quitter".
pub fn create() -> Option<Tray> {
    let tray = Tray::new(TraySpec::new("nova", "Nova", icon(false)), |event| {
        if let TrayEvent::Menu(id) = event {
            emit(&Out::Tray { id });
        }
    });
    match tray {
        Ok(tray) => {
            tray.set_tooltip("Nova");
            tray.set_menu(vec![TrayItem::action("quit", "Quitter")]);
            Some(tray)
        }
        Err(err) => {
            eprintln!("nova-ui: tray unavailable: {err:?}");
            None
        }
    }
}
