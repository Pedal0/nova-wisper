/// Where the dictation is, shown as a label over the text.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum Phase {
    #[default]
    Listening,
    Preview,
    Processing,
    Final,
    Inserting,
    Inserted,
    Status,
}
