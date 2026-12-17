use rune::{Align, AppHandle, OverlayHandle, OverlaySpec, ScreenEdge};

use super::constants::{HEIGHT, RISE};
use super::pill::Pill;
use super::poll::poll;
use super::view::view;

/// The pill overlay: its rest position is 80 px above the bottom edge like the tkinter pill; the extra
/// 40 px below hold the rise.
pub fn pill_overlay(host: &AppHandle<()>) -> OverlayHandle<Pill> {
    let handle = host.overlay(|| {
        let mut spec = OverlaySpec::new("nova-pill", (220.0, HEIGHT + RISE), view);
        spec.edge = ScreenEdge::Bottom;
        spec.margin = 80.0 - RISE;
        spec.align = Align::Center;
        (spec.options(Default::default()).poll(poll), Pill::default())
    });
    let me = handle.clone();
    handle.update(move |s, _| s.handle = Some(me));
    handle
}
