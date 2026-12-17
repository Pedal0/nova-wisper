use rune_fx::LensParams;

pub(super) fn params() -> LensParams {
    LensParams { bevel: 9.0, depth: 16.0, dispersion: 0.14, magnification: 1.12, frost: 0.0, ..Default::default() }
}
