//! nova-ui: Nova's visible UI. Nova (Python) starts it and drives it over stdin/stdout.

mod protocol;

use std::io::BufRead;

use protocol::{In, Out, emit, parse_line};

/// Reddit Sans (text) and JetBrains Mono (paths, addresses), SIL OFL; licences in `fonts/`.
#[allow(dead_code)] // registered with the windows in the next tasks
const FONTS: &[&[u8]] = &[
    include_bytes!("../fonts/RedditSans-Variable.ttf"),
    include_bytes!("../fonts/JetBrainsMono-Variable.ttf"),
];

fn main() {
    emit(&Out::Ready);
    for line in std::io::stdin().lock().lines() {
        // A read error means the pipe is gone (Nova exited): stop like on EOF.
        let Ok(line) = line else { break };
        if let Some(In::Quit) = parse_line(&line) {
            break;
        }
    }
}
