use super::settings::Settings;

pub(super) fn sample() -> Settings {
    let mut s = Settings::default();
    s.set_state(serde_json::from_str(include_str!("settings_sample.json")).expect("the sample matches the protocol"));
    s
}
