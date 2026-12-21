use super::Pill;

impl Pill {
    pub(super) fn appear(&mut self, now: f64) -> Option<bool> {
        self.visible = true;
        self.last = now;
        (!self.native).then(|| {
            self.native = true;
            true
        })
    }
}
