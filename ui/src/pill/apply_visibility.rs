use super::pill::Pill;

pub fn apply_visibility(s: &Pill, visible: bool) {
    if let Some(handle) = &s.handle {
        if visible { handle.show() } else { handle.hide() }
    }
}
