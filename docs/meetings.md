# Réunions et paramètres

Depuis l’icône Nova : **Paramètres**, **Enregistrer une réunion**, **Réunions enregistrées**.

## Installation

```powershell
uv sync --extra cohere --extra meetings --extra dev
uv run python scripts/download_model.py --model 2.0
uv run python scripts/download_meeting_models.py
uv run --extra cohere --extra meetings python -m wisper.app
```

Les téléchargements sont explicites. Le démarrage, l’enregistrement et la transcription n’en déclenchent aucun. Les assets de voix sont vérifiés par SHA-256 avant utilisation : segmentation pyannote 3.0 INT8 (MIT), embeddings 3D-Speaker ERes2Net VoxCeleb (Apache-2.0). Les licences accompagnent les modèles dans `models/meeting-speakers`. Les modèles ASR conservent leurs licences d’origine (voir [Cohere](cohere.md)).

Pour un proxy d’entreprise, utiliser `HTTPS_PROXY` et un bundle CA approuvé via `SSL_CERT_FILE`. La vérification TLS reste activée.

## Enregistrer

1. Choisir le micro et la **sortie Windows réellement utilisée** par Teams, Jabber ou le lecteur vidéo. Le choix vide correspond au périphérique par défaut au démarrage de la capture.
2. Tester les niveaux, informer les participants, puis démarrer.
3. La fenêtre affiche durée et niveaux micro/PC. Arrêter depuis la fenêtre ou le menu de l’icône.
4. Nova finalise les pistes puis lance la transcription locale. **Annuler le traitement** conserve les passages déjà traités ; **Reprendre la transcription** reprend les checkpoints.

Le loopback capture tout le mix de cette sortie, notifications comprises. Il ne suit pas automatiquement un changement de casque/sortie. Après un changement de périphérique, arrêter et démarrer une nouvelle réunion. Une déconnexion signalée par le pilote, une saturation de la file audio ou une erreur disque arrête proprement la session avec un message. Une sortie silencieuse peut ne fournir aucun échantillon ; ce cas est indiqué dans la réunion.

Le bouton Muet de Teams ne coupe pas le micro de Nova. Un casque limite le retour des haut-parleurs. Les pistes originales sont séparées, en PCM16 au format natif du périphérique, dans des WAV bornés à 60 secondes. Le traitement utilise du mono 16 kHz avec contexte autour des frontières. Les trous d’horloge restent des silences, sans recoller des périodes éloignées.

La dictée est suspendue pendant la capture et son traitement. Son processus modèle est arrêté pour libérer la RAM. Ensuite, son état Listening/pause est conservé ; le modèle se recharge à la prochaine dictée. Notes et App Launcher restent accessibles.

## Corriger les intervenants

Les timestamps sont ceux des **segments**, pas un alignement mot à mot. Sélectionner un passage pour l’écouter, corriger son texte ou changer son attribution. Le bouton **Nouvel intervenant** sépare une voix ; la case de fusion réattribue tous ses passages. Les corrections gardent leur historique dans le document local.

Un texte corrigé manuellement est conservé à la reprise ; changer seulement son attribution laisse sa transcription en attente. Fusionner ou séparer une voix recalcule ses références locales à partir des passages fiables réattribués.

**Nommer / mémoriser la voix** renomme l’intervenant. Une confirmation distincte permet d’enregistrer sa voix pour les réunions suivantes. Il faut au moins trois secondes cumulées de passages fiables (chacun d’au moins 1,5 seconde), sans chevauchement ni écho identifié. Les profils se renomment et s’effacent dans **Paramètres → Voix**.

La reconnaissance est une proposition corrigeable. Les seuils de similarité sont conservateurs mais ne constituent pas une probabilité d’identité ; ils demandent une validation sur les voix et micros réels. Un changement de microphone, une voix courte ou plusieurs personnes parlant ensemble peuvent empêcher une correspondance. Les passages mélangés restent « Voix à identifier ». Si les modèles de diarisation manquent ou échouent, la transcription continue sans attribution.

Un écho probable est signalé seulement si le texte et la forme d’onde concordent entre micro et PC à des instants proches. Il est exclu de la synthèse, reste visible et peut être réintégré depuis **Corriger / attribuer**. Cette détection prudente n’élimine pas tous les échos.

La décision de réintégrer un écho reste prioritaire lors des reprises du traitement.

## Compte rendu Outlook

Dans **Paramètres → Compte rendu**, renseigner URL compatible OpenAI (`https://…/v1`), modèle et éventuellement clé. Une API locale peut utiliser `http://localhost:…/v1` sans clé. La clé est protégée par DPAPI pour l’utilisateur Windows courant, séparément du YAML.

La sauvegarde lie la clé à l’URL ; un échec du YAML restaure le secret précédent. Une incohérence URL/clé bloque son utilisation. Les anciens secrets DPAPI sont liés à leur URL lors du prochain enregistrement des paramètres. L’aperçu de génération capture ensemble la configuration et la clé.

Depuis une transcription terminée : **Générer…**, relire destination et texte, confirmer l’envoi. Les longues réunions sont découpées puis résumées ; chaque requête supplémentaire présente son contenu et demande confirmation. Les redirections HTTP sont refusées. Une annulation ou une erreur réseau conserve le compte rendu précédent.

Le mail contient : date et résumé général, participants, contexte, décisions, actions avec responsables et échéances. Les décisions/actions doivent citer des IDs de passages existants ; les champs absents sont affichés « Non précisé ». Les références structurées restent dans `meeting.json`. Relire le résultat : le contrôle du schéma ne garantit pas l’exactitude du raisonnement du modèle.

Corriger le texte, puis **Copier pour Outlook** : Nova fournit simultanément `CF_HTML` et du texte Unicode. **Exporter HTML…** produit un fichier local avec les mêmes sections et un tableau d’actions. Nova n’envoie aucun mail.

## Stockage et paramètres

- Réunions : `%LOCALAPPDATA%\Nova\meetings` (modifiable dans Paramètres).
- Profils : `%LOCALAPPDATA%\Nova\voices.json` ; clé : `summary-key.dpapi`.
- `NOVA_DATA_DIR` remplace le dossier de données, notamment pour les tests.
- Effacer une réunion supprime ses WAV, transcription et compte rendu, sans effacer les profils confirmés. Effacer un profil empêche sa réutilisation future, sans modifier les transcriptions passées.
- Les WAV actifs ont des en-têtes mis à jour et les JSON sont remplacés atomiquement. Au prochain démarrage, une session interrompue redevient récupérable. Une coupure matérielle ou un disque défaillant peut néanmoins perdre les derniers buffers.
- Une sauvegarde finale refusée peut être réessayée. Une suppression garde le manifeste tant qu’un fichier audio résiste à l’effacement. Un document invalide est signalé dans les logs et laissé sur disque sans bloquer les autres réunions.
- Réunions/API et niveau des logs : prochaine utilisation. Moteur de dictée, raccourci, micro de dictée et overlay : **redémarrer Nova**.
- Le build conserve la configuration existante et en fait une copie `.yaml.bak`. Les données de réunion sont hors du dossier de build.

## Vérifications et limites

Tests automatisés : rotation/récupération WAV, fenêtres horodatées, absence de perte sur une sauvegarde refusée, interruption du processus modèle, reprise de transcription, marge d’identité, réattribution avant enrollment, validation des réponses API, consentement/annulation, échappement HTML et offsets UTF-8, migration de configuration et DPAPI Windows.

Sur le PC de référence, une capture réelle a produit simultanément les pistes micro Intel (48 kHz, quatre canaux) et loopback Realtek (48 kHz, deux canaux), avec arrêt propre. Les fenêtres Tk et la persistance des corrections ont été exercées. Les essais synthétiques valident le chemin technique, pas la qualité en réunion réelle.

Un essai hors ligne de 26 secondes avec deux voix synthétiques et rotation WAV forcée à 12 secondes a terminé en environ 64 secondes avec Transcribe 2.0, à 8,2 Gio de RAM au pic. Les deux voix sont distinguées ; de courts passages restent inconnus et une voix peut être sur-segmentée en plusieurs intervenants à fusionner manuellement.

Une simulation disque accélérée de 15 minutes a écrit les deux pistes natives dans 30 WAV (494 Mio), avec une croissance RSS mesurée de 3,5 Mio. Elle vérifie le stockage borné, pas la stabilité d’un pilote audio pendant 15 minutes réelles. Un profil créé sur la première voix synthétique a reconnu un extrait distinct de la même voix (similarité 0,88), et rejeté l’autre voix (0,38).

Le nettoyage mémoire lit seulement la plage WAV nécessaire à un passage, mélange les canaux directement en mono et charge les documents d’historique un par un. La fenêtre Réunions masquée cesse de relire périodiquement tout l’historique. Les optimisations et l’essai FP16 sont détaillés dans [le guide Cohere](cohere.md#memory-cleanup-2026-12-08).

Voir aussi la [cartographie SVG](architecture.svg) et le [rapport d’audit avec le comparatif avant/après](audit-2026-12-08.md).

À valider sur une réunion consentie : Teams/Jabber, casque Bluetooth et changement de sortie, réunions longues de 15–60 minutes, voix connues/inconnues en conditions acoustiques réelles, collage dans Outlook classique et nouvel Outlook. Transcribe 2.0 peut occuper plusieurs Go et être plus lent que la durée enregistrée sur CPU ; `meeting_model: nano` réduit la charge.

Build Windows :

```powershell
uv run --extra cohere --extra meetings --extra dev python scripts/build.py
dist\Nova\Nova.exe --check-audio chemin\extrait-16khz-mono.wav
dist\Nova\Nova.exe --check-meeting chemin\dossier-reunion-de-test
```

Quitter Nova avant de remplacer son package. `--check-meeting` modifie le dossier indiqué : utiliser une copie de test, fermée dans l’interface.
