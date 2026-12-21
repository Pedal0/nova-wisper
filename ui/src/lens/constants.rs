/// The window's still mesh-gradient wallpaper, drawn when Windows' blur is off (Windows 10, headless renders):
/// liquid glass can only bend what the window itself drew.
pub(super) const BACKDROP: u32 = 11;
/// A liquid-glass pane: `effect_data` = [second_x, second_y, second_r, frost].
pub(super) const GLASS: u32 = 12;
/// A tab bar's glass bubble: `effect_data` = [tab index, drop position in tabs, 0, frost]. The compositor turns
/// the bubble nearest the drop into `DROP` and the others into `GLASS`.
pub(super) const BUBBLE: u32 = 13;
/// The bubble that holds the tab drop: glass tinted blue, the drop circle merged into it (`LensParams::second`).
pub(super) const DROP: u32 = 14;
/// The drop's tint, Nova's selection blue.
pub(super) const DROP_TINT: u32 = 0x5b7cff;
/// How fast the drop eases to its tab, per second: slow enough that the merging can be seen
/// (about 1.4 s from one tab to the next).
pub(super) const DROP_RATE: f32 = 5.0;
/// The wallpaper's colours: slate, indigo, teal, amber, slate, dimmed so text stays readable.
pub(super) const WALLPAPER: [u32; 5] = [0x161b27, 0x3b3f8f, 0x1d6b63, 0x7a5524, 0x1c2230];
