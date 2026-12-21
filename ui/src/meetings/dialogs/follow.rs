use rune::TextEdit;

use crate::protocol::Dialog;

use super::draft::Draft;

impl Draft {
    pub fn follow(&mut self, dialog: Option<&Dialog>) {
        match dialog {
            None => *self = Draft::default(),
            Some(d) if d.id != self.id => {
                *self = Draft {
                    id: d.id.clone(),
                    name: TextEdit::new(d.name.clone()),
                    text: TextEdit::new(if d.kind == "edit" { d.text.clone() } else { String::new() }),
                    microphone: d.microphone.clone(),
                    output: d.output.clone(),
                    speaker: d.speaker.clone(),
                    live_minutes: d.live_minutes,
                    include: !d.duplicate,
                    ..Draft::default()
                }
            }
            Some(_) => {}
        }
    }
}
