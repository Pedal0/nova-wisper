use rune::TextEdit;

pub enum Draft {
    Bool(bool),
    Choice(String),
    Text(TextEdit),
}
