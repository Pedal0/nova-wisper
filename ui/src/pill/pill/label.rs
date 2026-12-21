use super::Pill;

impl Pill {
    pub fn label(&self) -> String {
        self.target[..self.shown].iter().collect()
    }
}
