use super::Phase;

impl Phase {
    pub fn label(self) -> &'static str {
        match self {
            Phase::Listening => "Écoute",
            Phase::Preview => "Aperçu provisoire",
            Phase::Processing => "Traitement",
            Phase::Final => "Texte final",
            Phase::Inserting => "Insertion",
            Phase::Inserted => "Terminé",
            Phase::Status => "Nova",
        }
    }
}
