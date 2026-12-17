/// The capsule's width while it grows: a drop (82 % of its height) widening on a smoothstep.
pub fn shape_width(t: f32, pill_w: f32, pill_h: f32) -> f32 {
    let ts = t * t * (3.0 - 2.0 * t);
    let drop = pill_h * 0.82;
    drop + ts * (pill_w - drop)
}
