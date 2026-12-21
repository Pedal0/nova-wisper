use rune::compose::{Compositor, Frame};
use rune::render::{EffectPhase, EffectSite, KIND_EFFECT};
use rune_fx::{FxFrame, FxLayer, FxOptions, FxRenderer, FxSlot, Shape};

use super::cache::Cache;
use super::constants::{BUBBLE, DROP, GLASS};
use super::drop_shape::drop_shape;
use super::layer::layer;

/// The windows' compositor: Rune draws the window as usual and every effect slot (wallpaper, glass pane, tab
/// bubble) gets its rune-fx pass. The tab drop is a circle merged into the bubble nearest to it: sliding from
/// tab to tab it stretches out of one bubble and into the next.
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
        let kind_of = |n: usize| f.rt.marks.get(n).copied().unwrap_or(0) & 0xff;
        let effects = || f.rt.instances.iter().enumerate().filter(|(_, i)| i.params[1] == KIND_EFFECT);
        let bubbles: Vec<(f32, [f32; 4])> =
            effects().filter(|(n, _)| kind_of(*n) == BUBBLE).map(|(_, i)| (i.uv[0], i.rect.map(|v| v / i.params[3]))).collect();
        let drop = effects().find(|(n, _)| kind_of(*n) == BUBBLE).and_then(|(_, i)| drop_shape(&bubbles, i.uv[1]));
        for (n, i) in effects() {
            let (kind, data) = match (kind_of(n), drop) {
                (BUBBLE, Some((tab, [x, y, r]))) if i.uv[0] as usize == tab => (DROP, [x, y, r, i.uv[3]]),
                (BUBBLE, _) => (GLASS, [0.0, 0.0, 0.0, i.uv[3]]),
                (kind, _) => (kind, i.uv),
            };
            let k = i.params[3];
            let [x, y, w, h] = i.rect.map(|v| v / k);
            let r = i.radii.iter().fold(0.0f32, |a, v| a.max(v.abs())) / k;
            let Some(l) = layer(kind, data, Shape::rounded(x, y, w, h, r), t) else { continue };
            at.push(n as u32);
            layers.push(l);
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
