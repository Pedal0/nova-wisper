use rune_fx::{Fx, FxLayer, LensParams, MeshGradientParams, Shape, Stops, rgb};

use super::constants::{BACKDROP, DROP, DROP_TINT, GLASS, WALLPAPER};

/// The rune-fx layer for an effect slot of `kind` with its `effect_data`, shaped like the slot; `None` for a
/// kind this compositor does not draw.
pub(super) fn layer(kind: u32, data: [f32; 4], shape: Shape, t: f32) -> Option<FxLayer> {
    let fx = match kind {
        BACKDROP => {
            // Still (no speed, no drift): a window at rest draws nothing new.
            let p = MeshGradientParams { colors: Stops::hex(&WALLPAPER), speed: 0.0, drift: 0.0, ..MeshGradientParams::dusk() };
            return Some(Fx::fill(p).on(shape).at(0.0).seed(1));
        }
        GLASS | DROP => Fx::lens(LensParams {
            // The second shape smooth-unions into the glass: the drop stretching out of its bubble.
            second: (data[2] > 0.0).then(|| Shape::circle(data[0], data[1], data[2])),
            frost: data[3],
            bevel: 14.0,
            depth: 18.0,
            dispersion: 0.16,
            magnification: 1.04,
            union_k: 26.0,
            tint: rgb(if kind == DROP { DROP_TINT } else { 0x262e3e }),
            tint_amount: if kind == DROP { 0.32 } else { 0.18 },
            veil: 0.22,
            ..Default::default()
        }),
        _ => return None,
    };
    Some(fx.on(shape).at(t))
}
