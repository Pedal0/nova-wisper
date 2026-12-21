use std::path::Path;

#[cfg(windows)]
use super::to_rgba::to_rgba;
#[cfg(windows)]
use super::wide::wide;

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

#[cfg(not(windows))]
pub fn exe_icon_rgba(_: &Path, _: u32) -> Option<(u32, u32, Vec<u8>)> {
    None
}
