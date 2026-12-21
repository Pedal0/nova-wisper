use super::tab_drop::TabDrop;

impl TabDrop {
    /// Where the view draws the drop: on `tab` before the first frame, or when Windows' animations are off.
    pub fn shown(&self, tab: usize, reduced_motion: bool) -> f32 {
        if reduced_motion { tab as f32 } else { self.at.unwrap_or(tab as f32) }
    }
}
