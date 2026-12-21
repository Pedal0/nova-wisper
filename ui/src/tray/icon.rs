use rune::TrayIcon;

/// The tkinter tray's disc, blue, or red while a meeting records; 32×32 straight RGBA.
pub fn icon(recording: bool) -> TrayIcon {
    let n = 32usize;
    let mut px = vec![0u8; n * n * 4];
    let disc = if recording { [220, 65, 65, 255] } else { [80, 140, 255, 255] };
    for y in 0..n {
        for x in 0..n {
            let (dx, dy) = (x as f32 - 15.5, y as f32 - 15.5);
            let d = (dx * dx + dy * dy).sqrt();
            let rgba = if (dx * dx + (dy + 2.0) * (dy + 2.0)).sqrt() < 5.0 {
                [255, 255, 255, 210]
            } else if d < 13.0 {
                disc
            } else {
                continue;
            };
            px[(y * n + x) * 4..][..4].copy_from_slice(&rgba);
        }
    }
    TrayIcon::rgba(32, 32, px)
}
