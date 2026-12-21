use super::Pill;

impl Pill {
    /// Bars and text show once the drop has nearly become the pill, as in tkinter.
    pub fn formed(&self) -> bool {
        self.t > 0.85
    }
}
