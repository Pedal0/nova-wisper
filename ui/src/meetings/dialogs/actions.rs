use rune::{El, row};

pub(super) fn actions(buttons: Vec<El>) -> El {
    row().w_full().gap(8.0).pt(4.0).justify_end().children(buttons)
}
