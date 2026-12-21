use super::Phase;

impl Phase {
    pub(crate) fn named(name: &str) -> Option<Phase> {
        match name {
            "processing" => Some(Phase::Processing),
            "final" => Some(Phase::Final),
            "inserting" => Some(Phase::Inserting),
            "inserted" => Some(Phase::Inserted),
            _ => None,
        }
    }
}
