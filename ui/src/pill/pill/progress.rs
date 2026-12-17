use super::Pill;

impl Pill {
    #[cfg(test)]
    pub fn progress(&self) -> f32 {
        self.t
    }
}
