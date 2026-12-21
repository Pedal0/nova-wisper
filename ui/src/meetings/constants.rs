use rune::TextEdit;

use super::meetings::Meetings;
use super::sample::sample;
use super::with_dialog::with_dialog;

pub const PREVIEW_SCENES: &[(&str, fn(&mut Meetings))] = &[
    ("meetings-transcript", |s| *s = sample()),
    ("meetings-summary", |s| {
        *s = sample();
        s.state.tab = 1;
        s.state.summary_status = "Compte rendu prêt à relire et à copier dans Outlook.".into();
    }),
    ("meetings-recording", |s| {
        *s = sample();
        s.state.recording = true;
        s.state.status = "Enregistrement en cours · 00:12:41 · 182.4 Go libres · Dictée suspendue\nTraité jusqu’à 00:12:30 · Lot 75".into();
        s.state.levels = [("microphone".to_string(), 62.0), ("system".to_string(), 35.0)].into_iter().collect();
    }),
    ("meetings-empty", |s| *s = Meetings::default()),
    ("meetings-long-summary", |s| {
        *s = sample();
        s.state.tab = 1;
        let long = (1..=40).map(|n| format!("Ligne {n} du compte rendu : une décision ou une action assez longue pour revenir à la ligne dans le cadre."))
            .collect::<Vec<_>>().join("\n");
        s.summary = TextEdit::new(long);
    }),
    ("meetings-preflight", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "p".into(), kind: "preflight".into(), title: "Enregistrer une réunion".into(),
            microphones: vec!["".into(), "Micro (Shure MV7)".into(), "Micro du casque".into()],
            outputs: vec!["".into(), "Casque (Teams)".into()], microphone: "Micro (Shure MV7)".into(),
            status: "182.4 Go disponibles · C:\\Users\\me\\AppData\\Local\\Nova\\meetings".into(),
            text: "Le son de la sortie choisie et le micro seront enregistrés séparément. Le bouton Muet de Teams ne coupe pas le micro de Nova.".into(),
            live_minutes: true, ..Default::default()
        });
    }),
    ("meetings-approve", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "a".into(), kind: "approve".into(), title: "Confirmer la requête de compte rendu".into(),
            text: "Destination : http://localhost:11434/v1\nModèle : qwen3.5:4b\nLe CR sera rédigé dans la langue dominante de la transcription.".into(),
            body: "{\"title\": \"Point hebdo produit\", \"transcript\": \"[s1] 3.0s Alex: Bonjour à tous, on commence par le point sur la nouvelle interface.\"}".into(),
            stop: "Arrêter la préparation du CR".into(), ..Default::default()
        });
    }),
    ("meetings-edit", |s| {
        *s = sample();
        with_dialog(s, crate::protocol::Dialog {
            id: "e".into(), kind: "edit".into(), title: "Corriger le passage".into(),
            text: "La pastille est prête, il reste la fenêtre des réunions et le build.".into(),
            speakers: vec![crate::protocol::Choice { key: "S1".into(), label: "Alex — S1".into() },
                           crate::protocol::Choice { key: "S2".into(), label: "Camille — S2".into() }],
            speaker: "S2".into(), ..Default::default()
        });
    }),
];
