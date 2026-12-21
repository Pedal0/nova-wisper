SECTIONS = {
    "Général": [("hotkey", "Raccourci de dictée"), ("microphone_device", "Micro de dictée (nom sounddevice, vide = défaut)"),
                 ("log_level", "Niveau des journaux")],
    "Dictée": [("backend", "Moteur"), ("cohere_model", "Modèle Cohere"),
                ("transcript_mode", "Mode du texte"), ("live_preview", "Afficher l’aperçu"),
                ("partial_interval_sec", "Intervalle de l’aperçu (s)"), ("realtime_typing", "Découper en phrases"),
                ("silence_sec", "Durée du silence, sans aperçu (s)"), ("silence_threshold", "Seuil du silence, sans aperçu"),
                ("max_chunk_sec", "Durée maximale d’une phrase (s)"), ("inject_min_chars", "Minimum de caractères"),
                ("overlay_width", "Largeur de l’overlay (px)"), ("fallback_to_parakeet", "Repli local Parakeet")],
    "Réunions": [("meeting_microphone", "Microphone (vide = défaut Windows)"),
                  ("meeting_output", "Son PC : sortie à enregistrer"), ("meeting_directory", "Dossier des réunions (vide = profil utilisateur)"),
                  ("meeting_model", "Modèle de transcription")],
    "Modèles": [("device", "Calcul"), ("num_threads", "Threads CPU"), ("model_dir", "Dossier Parakeet"),
                ("cohere_model_dir", "Dossier Cohere dictée (vide = automatique)")],
    "Compte rendu": [("summary_base_url", "URL API compatible OpenAI (…/v1)"), ("summary_model", "Identifiant du modèle"),
                     ("summary_timeout", "Délai maximal par requête (s)")],
}
CHOICES = {"backend": ("cohere", "parakeet"), "cohere_model": ("nano", "2.0"), "meeting_model": ("2.0", "nano"),
           "device": ("cpu", "cuda"), "transcript_mode": ("clean", "verbatim"), "log_level": ("DEBUG", "INFO", "WARNING", "ERROR")}
LABELS = {key: label for fields in SECTIONS.values() for key, label in fields}
NOTES = {
    "Dictée": "La langue est détectée automatiquement. Le texte reste dans la langue parlée, sans traduction.",
    "Réunions": "Les périphériques se choisissent aussi dans Enregistrer une réunion.\n"
                "Transcription locale pendant la réunion, par lots de 10 secondes. "
                "Langue détectée automatiquement, sans traduction. Dictée suspendue pendant la réunion et son traitement.",
    "Compte rendu": "Le CR est rédigé automatiquement dans la langue dominante de la transcription.\n"
                    "Le bouton Générer présente le texte et la destination avant envoi. "
                    "Une API locale peut fonctionner sans clé. Les données vocales restent sur le PC.\n"
                    "Le réseau utilise les paramètres de proxy Windows / les variables HTTP_PROXY et HTTPS_PROXY.",
    "Assistant": "Comprend « nova ouvre … » / « nova ferme … » et choisit l’application. HTTPS obligatoire, "
                 "sauf pour un serveur local (Ollama, LM Studio…), qui accepte n’importe quelle clé.",
}
# Stored in launcher.json by the App Launcher, not in config.yaml.
ASSISTANT = [("assistant_base_url", "URL API compatible OpenAI (…/v1)", "base_url"), ("assistant_model", "Identifiant du modèle", "model")]
SAVED = "Enregistré. Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova."
