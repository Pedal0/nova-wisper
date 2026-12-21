use crate::protocol::Out;

use super::apps::Apps;

impl Apps {
    pub fn finish_add(&mut self) -> Option<Out> {
        let adding = self.adding.take()?;
        let name = adding.name.text.trim().to_string();
        (!name.is_empty()).then_some(Out::AppAdd { name, path: adding.path, exe: adding.exe })
    }
}
