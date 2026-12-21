/// The tab drop, from the bar's bubbles (tab index, rect x/y/w/h) and `at`, the drop's position in tabs (1.4 =
/// 40 % of the way from tab 1 to tab 2): the tab whose bubble holds it, and the circle (centre x, y, radius)
/// between the two bubbles' centres, a little taller than a bubble so it bulges out of the one it rests in.
/// `None` when the window has no tab bar.
pub(super) fn drop_shape(bubbles: &[(f32, [f32; 4])], at: f32) -> Option<(usize, [f32; 3])> {
    let mut bar: Vec<&(f32, [f32; 4])> = bubbles.iter().collect();
    bar.sort_by(|a, b| a.0.total_cmp(&b.0));
    let last = bar.len().checked_sub(1)?;
    let at = at.clamp(0.0, last as f32);
    let (from, to) = (at.floor() as usize, (at.floor() as usize + 1).min(last));
    let centre = |r: [f32; 4]| (r[0] + r[2] / 2.0, r[1] + r[3] / 2.0);
    let ((x0, y0), (x1, y1), f) = (centre(bar[from].1), centre(bar[to].1), at.fract());
    Some((bar[at.round() as usize].0 as usize, [x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, bar[from].1[3] * 0.55]))
}
