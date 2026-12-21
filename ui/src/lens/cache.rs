use rune::compose::DeviceKey;
use rune::wgpu;
use rune_fx::FxRenderer;

pub(super) struct Cache {
    pub(super) device_key: DeviceKey,
    pub(super) format: wgpu::TextureFormat,
    pub(super) fx: FxRenderer,
    pub(super) compiled: usize,
}
