use super::*;
use std::path::Path;

const NOTEPAD: &str = r"C:\Windows\System32\notepad.exe";

#[test]
fn notepad_icon_is_not_empty() {
    let (w, h, rgba) = exe_icon_rgba(Path::new(NOTEPAD), 32).expect("an icon");
    assert_eq!((w, h, rgba.len()), (32, 32, 32 * 32 * 4));
    assert!(rgba.chunks(4).any(|px| px[3] > 0));
}

#[test]
fn notepad_has_a_description() {
    assert!(!exe_description(Path::new(NOTEPAD)).unwrap_or_default().is_empty());
}

#[test]
fn a_missing_file_gives_nothing() {
    let missing = Path::new(r"C:\nope\missing.exe");
    assert!(exe_icon_rgba(missing, 32).is_none() && exe_description(missing).is_none());
}
