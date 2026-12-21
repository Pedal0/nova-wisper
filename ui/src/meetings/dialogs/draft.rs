use rune::TextEdit;

/// What is typed or chosen in the open dialog: kept while Python refreshes it, reset when another opens.
#[derive(Default)]
pub struct Draft {
    pub id: String,
    pub title: TextEdit,
    pub name: TextEdit,
    pub text: TextEdit,
    pub new_speaker: TextEdit,
    pub target: TextEdit,
    pub microphone: String,
    pub output: String,
    pub speaker: String,
    pub informed: bool,
    pub live_minutes: bool,
    pub include: bool,
    pub merge: bool,
}
