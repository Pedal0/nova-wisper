/// A tab bar's glass drop: where it is, in tabs (`None` until the first frame, so a window opens with the drop
/// on its tab), and the time of the last step.
#[derive(Default, Clone, Copy, Debug)]
pub struct TabDrop {
    pub at: Option<f32>,
    pub(super) last: f64,
}
