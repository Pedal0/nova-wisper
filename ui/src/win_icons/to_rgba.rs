/// GDI's premultiplied BGRA to straight RGBA; legacy icons without alpha become opaque.
pub(super) fn to_rgba(mut px: Vec<u8>) -> Vec<u8> {
    let has_alpha = px.chunks(4).any(|p| p[3] != 0);
    for p in px.chunks_mut(4) {
        p.swap(0, 2);
        if !has_alpha {
            p[3] = if p[0] | p[1] | p[2] != 0 { 255 } else { 0 };
        } else if p[3] != 0 && p[3] != 255 {
            let alpha = p[3] as u32;
            for c in &mut p[..3] {
                *c = ((*c as u32 * 255) / alpha).min(255) as u8;
            }
        }
    }
    px
}
