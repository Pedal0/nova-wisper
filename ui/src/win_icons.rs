//! An executable's real icon and its "FileDescription", read through Win32 for the Applications window.

use std::path::Path;

#[cfg(windows)]
fn wide(path: &Path) -> Vec<u16> {
    use std::os::windows::ffi::OsStrExt;
    path.as_os_str().encode_wide().chain([0]).collect()
}

/// The file's shell icon drawn at `size` px, straight-alpha RGBA; `None` on any failure.
#[cfg(windows)]
pub fn exe_icon_rgba(path: &Path, size: u32) -> Option<(u32, u32, Vec<u8>)> {
    use std::ffi::c_void;
    use windows::Win32::Graphics::Gdi::{
        BI_RGB, BITMAPINFO, BITMAPINFOHEADER, CreateCompatibleDC, CreateDIBSection, DIB_RGB_COLORS, DeleteDC, DeleteObject,
        GetDC, ReleaseDC, SelectObject,
    };
    use windows::Win32::Storage::FileSystem::FILE_FLAGS_AND_ATTRIBUTES;
    use windows::Win32::UI::Shell::{SHFILEINFOW, SHGFI_ICON, SHGFI_LARGEICON, SHGetFileInfoW};
    use windows::Win32::UI::WindowsAndMessaging::{DI_NORMAL, DestroyIcon, DrawIconEx};
    use windows::core::PCWSTR;

    if !path.is_file() {
        return None;
    }
    let name = wide(path);
    // SAFETY: every handle created here is checked and released before returning; `bits` points at
    // the DIB section's size*size*4 bytes, read while the section is alive.
    unsafe {
        let mut info = SHFILEINFOW::default();
        let found = SHGetFileInfoW(
            PCWSTR(name.as_ptr()),
            FILE_FLAGS_AND_ATTRIBUTES(0),
            Some(&mut info),
            std::mem::size_of::<SHFILEINFOW>() as u32,
            SHGFI_ICON | SHGFI_LARGEICON,
        );
        if found == 0 || info.hIcon.is_invalid() {
            return None;
        }
        let side = size as i32;
        let header = BITMAPINFOHEADER {
            biSize: std::mem::size_of::<BITMAPINFOHEADER>() as u32,
            biWidth: side,
            biHeight: -side,
            biPlanes: 1,
            biBitCount: 32,
            biCompression: BI_RGB.0,
            ..Default::default()
        };
        let bmi = BITMAPINFO { bmiHeader: header, ..Default::default() };
        let screen = GetDC(None);
        let dc = CreateCompatibleDC(Some(screen));
        let mut bits: *mut c_void = std::ptr::null_mut();
        let result = match CreateDIBSection(Some(dc), &bmi, DIB_RGB_COLORS, &mut bits, None, 0) {
            Ok(dib) if !bits.is_null() => {
                let previous = SelectObject(dc, dib.into());
                let drawn = DrawIconEx(dc, 0, 0, info.hIcon, side, side, 0, None, DI_NORMAL).is_ok();
                let bgra = std::slice::from_raw_parts(bits as *const u8, (size * size * 4) as usize).to_vec();
                SelectObject(dc, previous);
                let _ = DeleteObject(dib.into());
                drawn.then(|| (size, size, to_rgba(bgra)))
            }
            _ => None,
        };
        let _ = DeleteDC(dc);
        ReleaseDC(None, screen);
        let _ = DestroyIcon(info.hIcon);
        result
    }
}

/// GDI's premultiplied BGRA to straight RGBA; legacy icons without alpha become opaque.
fn to_rgba(mut px: Vec<u8>) -> Vec<u8> {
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

/// The version resource's FileDescription ("Discord", "Bloc-notes"), trimmed; `None` when absent.
#[cfg(windows)]
pub fn exe_description(path: &Path) -> Option<String> {
    use std::ffi::c_void;
    use windows::Win32::Storage::FileSystem::{GetFileVersionInfoSizeW, GetFileVersionInfoW, VerQueryValueW};
    use windows::core::PCWSTR;

    if !path.is_file() {
        return None;
    }
    let name = wide(path);
    // SAFETY: VerQueryValueW returns pointers into `data`, which outlives every read below.
    unsafe {
        let size = GetFileVersionInfoSizeW(PCWSTR(name.as_ptr()), None);
        if size == 0 {
            return None;
        }
        let mut data = vec![0u8; size as usize];
        GetFileVersionInfoW(PCWSTR(name.as_ptr()), None, size, data.as_mut_ptr() as *mut c_void).ok()?;
        let query = |key: &str| -> Option<(*const u16, usize)> {
            let key: Vec<u16> = key.encode_utf16().chain([0]).collect();
            let mut ptr: *mut c_void = std::ptr::null_mut();
            let mut len = 0u32;
            let ok = VerQueryValueW(data.as_ptr() as *const c_void, PCWSTR(key.as_ptr()), &mut ptr, &mut len).as_bool();
            (ok && !ptr.is_null() && len > 0).then_some((ptr as *const u16, len as usize))
        };
        let (translation, _) = query(r"\VarFileInfo\Translation")?;
        let (lang, codepage) = (*translation, *translation.add(1));
        let (text, len) = query(&format!(r"\StringFileInfo\{lang:04x}{codepage:04x}\FileDescription"))?;
        let value = String::from_utf16_lossy(std::slice::from_raw_parts(text, len));
        let value = value.trim_end_matches('\0').trim().to_string();
        (!value.is_empty()).then_some(value)
    }
}

#[cfg(not(windows))]
pub fn exe_icon_rgba(_: &Path, _: u32) -> Option<(u32, u32, Vec<u8>)> {
    None
}

#[cfg(not(windows))]
pub fn exe_description(_: &Path) -> Option<String> {
    None
}

#[cfg(all(test, windows))]
mod tests {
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
}
