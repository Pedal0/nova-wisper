pub(super) fn device(name: &str) -> String {
    if name.is_empty() { "Par défaut (Windows)".into() } else { name.to_string() }
}
