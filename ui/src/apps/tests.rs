use crate::protocol::Out;

use super::apps::Apps;

#[test]
fn picking_a_file_prefills_the_name() {
    let mut apps = Apps::default();
    apps.begin_add(r"C:\Program Files\Discord\Discord.exe");
    let adding = apps.adding.as_ref().unwrap();
    assert_eq!((adding.name.text.as_str(), adding.exe.as_str()), ("Discord", "Discord.exe"));
    apps.begin_add(r"C:\Users\me\Desktop\Spotify.lnk");
    assert_eq!(apps.adding.as_ref().unwrap().exe, "Spotify.exe");
}

#[test]
fn confirming_an_add_emits_it() {
    let mut apps = Apps::default();
    apps.begin_add(r"C:\Apps\Code.exe");
    apps.adding.as_mut().unwrap().name.text = " VS Code ".into();
    assert_eq!(
        apps.finish_add(),
        Some(Out::AppAdd { name: "VS Code".into(), path: r"C:\Apps\Code.exe".into(), exe: "Code.exe".into() })
    );
    assert!(apps.adding.is_none());
}
