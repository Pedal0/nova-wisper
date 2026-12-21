/// Labels for the values src/wisper/settings/ stores in English.
pub(super) fn choice_label(value: &str) -> String {
    match value {
        "cohere" => "Cohere",
        "parakeet" => "Parakeet",
        "nano" => "Nano",
        "clean" => "Nettoyé",
        "verbatim" => "Verbatim",
        "cpu" => "CPU",
        "cuda" => "CUDA (GPU)",
        other => other,
    }
    .to_string()
}
