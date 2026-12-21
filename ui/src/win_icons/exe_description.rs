use std::path::Path;

#[cfg(windows)]
use super::wide::wide;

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
pub fn exe_description(_: &Path) -> Option<String> {
    None
}
