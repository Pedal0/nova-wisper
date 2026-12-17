/// Reddit Sans (text) and JetBrains Mono (paths, addresses), SIL OFL; licences in `fonts/`.
pub(crate) const FONTS: &[&[u8]] = &[
    include_bytes!("../fonts/RedditSans-Variable.ttf"),
    include_bytes!("../fonts/JetBrainsMono-Variable.ttf"),
];

/// Rune's headless tooling flags: with one of these, preview windows replace the live UI.
pub(crate) const TOOLING_FLAGS: &[&str] =
    &["--snap", "--trace", "--tree", "--frames", "--strip", "--first-pixels", "--list-scenes", "--list-windows"];
