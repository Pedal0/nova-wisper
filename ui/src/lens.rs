//! Liquid-glass lenses: each `El::effect(LENS)` slot becomes a rune-fx lens that refracts and magnifies what
//! Rune drew under it (tab labels), after the compositor of Rune's showreel example.

use rune::compose::{Compositor, DeviceKey, Frame};
use rune::render::{EffectPhase, EffectSite, KIND_EFFECT};
use rune::{El, Spring, wgpu};
use rune_fx::{Fx, FxFrame, FxLayer, FxOptions, FxRenderer, FxSlot, LensParams, Shape};

const LENS: u32 = 10;

/// A glass lens over the selected tab or choice, flying with the chip under it (`theme::indicator`).
/// Place it before the label: the label stays sharp on top at rest; in flight the lens draws above
/// the whole window and bends the labels it crosses.
pub fn lens(id: impl Into<String>, radius: f32) -> El {
    rune::effect(LENS)
        .effect_backdrop(true)
        .key("lens")
        .radius(radius)
        .pin(Some(0.0), Some(0.0), Some(0.0), Some(0.0))
        .matched(id)
        .matched_motion(Spring::new(0.42, 0.22))
}

fn params() -> LensParams {
    LensParams { bevel: 9.0, depth: 16.0, dispersion: 0.14, magnification: 1.12, frost: 0.0, ..Default::default() }
}

struct Cache {
    device_key: DeviceKey,
    format: wgpu::TextureFormat,
    fx: FxRenderer,
    compiled: usize,
}

/// The windows' compositor: Rune draws the window as usual and every lens slot gets its rune-fx pass.
#[derive(Default)]
pub struct Glass {
    fx: Option<Cache>,
}

impl<S: 'static> Compositor<S> for Glass {
    fn release_gpu(&mut self) {
        self.fx = None;
    }

    fn render(&mut self, f: &mut Frame<'_, S>) {
        let (device, queue, size) = (f.device, f.queue, f.size);
        let t = f.rt.t as f32;
        let mut at: Vec<u32> = Vec::new();
        let mut layers: Vec<FxLayer> = Vec::new();
        let mut placements: Vec<FxSlot> = Vec::new();
        for (n, i) in f.rt.instances.iter().enumerate() {
            if i.params[1] != KIND_EFFECT || f.rt.marks.get(n).copied().unwrap_or(0) & 0xff != LENS {
                continue;
            }
            let k = i.params[3];
            let [x, y, w, h] = i.rect.map(|v| v / k);
            let r = i.radii.iter().fold(0.0f32, |a, v| a.max(v.abs())) / k;
            at.push(n as u32);
            layers.push(Fx::lens(params()).on(Shape::rounded(x, y, w, h, r)).at(t));
            placements.push(FxSlot::default().scale(k).clip(i.clip, i.fade));
        }
        let device_key = f.device_key();
        if self.fx.as_ref().is_none_or(|c| c.device_key != device_key || c.format != f.format) {
            let cache = f.pipeline_cache();
            let fx = FxRenderer::with_pipeline_cache(device, f.format, FxOptions { dither: true }, cache.as_ref());
            self.fx = Some(Cache { device_key, format: f.format, fx, compiled: 0 });
        }
        let entry = self.fx.as_mut().expect("just created");
        let fx = &mut entry.fx;
        fx.add_format(device, f.ui.layer_format());
        fx.set_srgb_blend(f.srgb_blend());
        let frame = FxFrame { viewport: [size.0, size.1], scale: 1.0, layers: &layers, backdrop: None, sources: &[] };
        fx.prepare_with_encoder(device, queue, f.encoder, &frame, &placements);
        let clear = f.rt.clear_color();
        f.ui.prepare(device, queue, &mut f.rt.text.atlas, &f.rt.instances, size);
        f.ui.draw_with_backdrop(f.encoder, f.target, clear, &mut |phase, s: &EffectSite<'_>| {
            let Some(k) = at.iter().position(|n| *n == s.index) else { return };
            match phase {
                EffectPhase::Backdrop(enc) => {
                    if let Some(backdrop) = s.backdrop {
                        fx.blur_backdrop(device, queue, enc, backdrop, k);
                    }
                }
                EffectPhase::Draw(pass) => fx.draw_layer_in(pass, s.format, s.origin, k),
            }
        });
        let compiled = fx.compiled_pipeline_count();
        if compiled != entry.compiled {
            entry.compiled = compiled;
            f.note_pipeline_compiled();
        }
    }
}
