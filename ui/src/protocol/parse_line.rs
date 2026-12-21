use super::in_msg::In;

/// A line Nova sent, or `None` for anything unreadable: a bad line is skipped, never fatal.
pub fn parse_line(line: &str) -> Option<In> {
    serde_json::from_str(line).ok()
}
