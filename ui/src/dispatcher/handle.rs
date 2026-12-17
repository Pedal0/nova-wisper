use crate::protocol::In;
use crate::{pill, tray};

use super::Dispatcher;

impl Dispatcher {
    pub(crate) fn handle(&mut self, msg: In) {
        match msg {
            In::PillShow | In::PillHide | In::PillText { .. } | In::PillFlash { .. } | In::PillConfig { .. } | In::PillPhase { .. } => {
                pill::send(&self.pill, msg)
            }
            In::Tray(state) => {
                if let Some(tray) = &self.tray {
                    if state.recording != self.recording {
                        self.recording = state.recording;
                        let _ = tray.set_icon(tray::icon(state.recording));
                        tray.set_tooltip(if state.recording { "Nova — enregistrement en cours" } else { "Nova" });
                    }
                    tray.set_menu(tray::menu(&state));
                }
            }
            In::Notes { items, open } => {
                self.notes.update(move |s, _| s.set_items(items));
                if open {
                    self.notes.open();
                    self.notes.focus();
                }
            }
            In::Apps(state) => {
                let open = state.open;
                self.apps.update(move |s, _| s.set_state(state));
                if open {
                    self.apps.open();
                    self.apps.focus();
                }
            }
            In::Settings(state) => {
                let open = state.open;
                self.settings.update(move |s, _| s.set_state(state));
                if open {
                    self.settings.open();
                    self.settings.focus();
                }
            }
            In::Meetings(state) => {
                let open = state.open;
                self.meetings.update(move |s, _| s.apply(state));
                if open {
                    self.meetings.open();
                    self.meetings.focus();
                }
            }
            // The stdin loop stops on Quit before it gets here; no wildcard, so a new message must be routed.
            In::Quit => {}
        }
    }
}
