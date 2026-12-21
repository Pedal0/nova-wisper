use std::io::Write;

use super::out_msg::Out;

/// Writes one event line and flushes, under the stdout lock so lines never interleave.
pub fn emit(out: &Out) {
    let Ok(line) = serde_json::to_string(out) else { return };
    // Events follow a click here; let Nova bring the tkinter dialog it may open (consent, approval) to the front.
    #[cfg(windows)]
    // SAFETY: a plain Win32 call without pointers; failure only means Windows keeps its foreground rules.
    unsafe {
        let _ = windows::Win32::UI::WindowsAndMessaging::AllowSetForegroundWindow(windows::Win32::UI::WindowsAndMessaging::ASFW_ANY);
    }
    let mut stdout = std::io::stdout().lock();
    let _ = writeln!(stdout, "{line}");
    let _ = stdout.flush();
}
