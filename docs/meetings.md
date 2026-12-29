# Réunions et paramètres

Depuis l’icône Nova : **Paramètres**, **Enregistrer une réunion**, **Réunions enregistrées**.

## Installation

```powershell
uv sync --extra cohere --extra meetings --extra dev
uv run python scripts/download_model.py --model 2.0
uv run python scripts/download_meeting_models.py
uv run --extra cohere --extra meetings python -m wisper.app
```

Le démarrage, l’enregistrement et la transcription ne déclenchent aucun téléchargement. Seul le build télécharge ce qui manque : le modèle de dictée choisi (Nano par défaut) et les voix. Les assets de voix sont vérifiés par SHA-256 avant utilisation : diarisation NVIDIA Nemotron 3 Diarization (OpenMDW 1.1, environ 400 Mo), empreintes vocales 3D-Speaker ERes2Net VoxCeleb (Apache-2.0). Après une mise à jour de Nova, relancer `download_meeting_models.py` : il ne télécharge que ce qui manque, et sans ces modèles la transcription continue sans attribution. Les licences accompagnent les modèles dans `models/meeting-speakers`. Les modèles ASR conservent leurs licences d’origine (voir [Cohere](cohere.md)).

Pour un proxy d’entreprise, utiliser `HTTPS_PROXY` et un bundle CA approuvé via `SSL_CERT_FILE`. La vérification TLS reste activée.

## Enregistrer

La langue est **détectée automatiquement**, pour la dictée comme pour les réunions.
La transcription conserve la langue parlée, sans traduction et sans choix dans
Paramètres. Les anciennes valeurs `language: fr` ou `meeting_language: en` sont
automatiquement remplacées par `auto` au chargement de la configuration.

1. Choisir le micro et la **sortie Windows réellement utilisée** par Teams, Jabber ou le lecteur vidéo. Le choix vide correspond au périphérique par défaut au démarrage de la capture.
2. Tester les niveaux, informer les participants, puis démarrer.
3. Nova charge les modèles dès le démarrage et traite les fichiers de **10 secondes pendant la capture**, dans un processus séparé. La fenêtre affiche durée, niveaux micro/PC, progression du traitement et transcription au fil de l’eau.
4. Arrêter depuis la fenêtre ou le menu de l’icône. Nova ferme le dernier fichier et laisse le même moteur terminer la fin et les éventuels lots en attente, **sans retranscrire les passages terminés**.
5. **Annuler le traitement** conserve les passages déjà traités et laisse l’enregistrement continuer. Après l’arrêt, **Reprendre la transcription** reprend les checkpoints. Une erreur du moteur est affichée et ne coupe pas la capture.

Le loopback capture tout le mix de cette sortie, notifications comprises. Il ne suit pas automatiquement un changement de casque/sortie. Après un changement de périphérique, arrêter et démarrer une nouvelle réunion. Une déconnexion signalée par le pilote, une saturation de la file audio ou une erreur disque arrête proprement la session avec un message. Une sortie silencieuse peut ne fournir aucun échantillon ; ce cas est indiqué dans la réunion.

Le bouton Muet de Teams ne coupe pas le micro de Nova. Un casque limite le retour des haut-parleurs. Les pistes originales sont séparées, en PCM16 mono 16 kHz (environ 230 Mo par heure pour les deux pistes), dans des WAV bornés à 10 secondes. Seuls les lots fermés sont transcrits. Chaque piste est transcrite en continu, comme la dictée : un passage traverse les fichiers, les pauses courtes et les changements de voix, et n’est coupé qu’en fin de phrase, grâce aux horodatages de mots de Transcribe (torchaudio). La phrase encore ouverte à la fin d’un lot est retranscrite avec l’audio qui suit ; une pause de 2 secondes la termine. Chaque phrase prend ensuite la voix qui en prononce la plus grande part, même quand deux personnes parlent ensemble. Seule la parole repérée par la diarisation, avec les pauses de moins de 2 secondes qui la séparent, est transcrite. Sans horodatages, un passage est gardé entier, jusqu’à 25 secondes. Le traitement utilise du mono 16 kHz. Les trous d’horloge restent des silences, sans recoller des périodes éloignées.

Le moteur ASR et les modèles de voix restent chargés entre les lots pour éviter de payer leur chargement à chaque fois. Le processus est libéré à la fin du traitement. Le délai après arrêt dépend du dernier lot (au plus 10 secondes d’audio par piste), du retard affiché et de la vitesse du PC : une machine plus lente que le débit audio peut accumuler du travail. **Transcribe 2.0 est le modèle de réunion par défaut** ; le choix du modèle dans Paramètres est respecté.

La dictée est suspendue pendant la capture et son traitement. Son processus modèle est arrêté pour libérer la RAM. Ensuite, son état Listening/pause est conservé ; le modèle se précharge en arrière-plan si la dictée est active. Notes et App Launcher restent accessibles.

## Importer une réunion existante

Dans **Réunions enregistrées → Importer une réunion…**, choisir un fichier local :

- **Transcription Teams : VTT ou DOCX**, ainsi que SRT et TXT (UTF-8 ou UTF-16). Les noms et horodatages reconnus sont conservés. Pour un TXT, `Alice: texte` identifie l’intervenante ; les exports Word Teams `Alice 0:03` sont également reconnus. Sans horodatage, le passage est indiqué comme tel. La transcription est immédiatement prête, sans charger le modèle ASR.
- **Enregistrement : MP4, M4A, MP3, WAV, FLAC, OGG, WMA, WebM ou MKV**. PyAV décode la première piste audio en flux, en WAV mono PCM16 à 16 kHz par lots de 10 secondes (environ 110 Mio par heure), puis Nova lance la diarisation et la transcription locales avec le modèle de réunion, **2.0 par défaut**. La vidéo n’est pas chargée en mémoire pour être transcrite.

L’import s’exécute en arrière-plan avec progression. **Annuler le traitement** interrompt l’import et nettoie ses fichiers temporaires. Une fois l’import audio terminé, l’annulation de la transcription conserve les passages traités ; **Reprendre la transcription** reprend normalement. Le fichier d’origine reste à son emplacement et n’est jamais modifié, y compris lors de la suppression de la réunion importée.

Ouvrir **Compte rendu → Générer…**, relire puis confirmer chaque requête. Sur un enregistrement importé, la préparation du CR peut démarrer pendant la transcription. Corrections, noms des intervenants, copie Outlook et export HTML fonctionnent comme pour une réunion enregistrée dans Nova. Une transcription seule n’a pas d’audio à écouter ni de voix à mémoriser.

La date d’import n’est pas présentée comme la date de réunion : le CR indique une date non précisée dans sa langue, à corriger lors de la relecture. Le texte importé est conservé dans sa langue ; l’audio importé utilise la même détection automatique que la capture. L’import ne contacte aucune API ; la génération du CR et sa traduction facultative envoient uniquement le texte confirmé à la destination configurée. Les fichiers protégés ou sans piste audio sont signalés comme non importables.

## Corriger les intervenants

Les timestamps sont ceux des **segments**, pas un alignement mot à mot. Sélectionner un passage pour l’écouter, corriger son texte ou changer son attribution. Le bouton **Nouvel intervenant** sépare une voix ; la case de fusion réattribue tous ses passages. Les corrections gardent leur historique dans le document local.

Un texte corrigé manuellement est conservé à la reprise ; changer seulement son attribution laisse sa transcription en attente. Fusionner ou séparer une voix recalcule ses références locales à partir des passages fiables réattribués.

**Nommer / mémoriser la voix** renomme l’intervenant. Une confirmation distincte permet d’enregistrer sa voix pour les réunions suivantes. Il faut au moins trois secondes cumulées de passages fiables (chacun d’au moins 1,5 seconde), sans chevauchement ni écho identifié.

La reconnaissance est une proposition corrigeable. Les seuils de similarité sont conservateurs mais ne constituent pas une probabilité d’identité ; ils demandent une validation sur les voix et micros réels. Un changement de microphone, une voix courte ou plusieurs personnes parlant ensemble peuvent empêcher une correspondance.

Deux modèles se complètent, sur le processeur dans les deux cas :

- **La diarisation** suit jusqu’à 8 voix par piste, du début à la fin de la réunion. Sa mémoire est gardée dans `voices.pt`, dans le dossier de la réunion : une reprise continue avec les mêmes intervenants.
- **Les empreintes vocales** comparent les voix entre elles, sur les extraits d’au moins 1,5 seconde où une personne parle seule. Deux intervenants qui se ressemblent (le même sur le micro et sur la sortie PC, par exemple) sont réunis. À l’inverse, deux extraits qui se ressemblent entre eux mais pas à leur intervenant en créent un nouveau et récupèrent leurs passages : c’est ainsi qu’une neuvième personne est trouvée. Un extrait isolé, rire ou écho, ne crée personne. À chaque extrait, un intervenant sans nom est aussi comparé aux voix mémorisées.

Un passage corrigé à la main garde son intervenant. Deux intervenants à qui vous avez donné des noms différents ne sont jamais réunis. Si les modèles de diarisation manquent ou lèvent une erreur Python, la transcription continue sans attribution. Un plantage natif peut interrompre le processus de traitement ; la capture et les checkpoints déjà écrits sont conservés.

Un écho probable est signalé seulement si le texte et la forme d’onde concordent entre micro et PC à des instants proches. Il est exclu de la synthèse, reste visible et peut être réintégré depuis **Corriger / attribuer**. Cette détection prudente n’élimine pas tous les échos.

La décision de réintégrer un écho reste prioritaire lors des reprises du traitement.

## Compte rendu Outlook

Dans **Paramètres → Compte rendu**, renseigner URL compatible OpenAI (`https://…/v1`), modèle et éventuellement clé. Une API locale peut utiliser `http://localhost:…/v1` sans clé. La clé est protégée par DPAPI pour l’utilisateur Windows courant, séparément du YAML.

La sauvegarde lie la clé à l’URL ; un échec du YAML restaure le secret précédent. Une incohérence URL/clé bloque son utilisation. Les anciens secrets DPAPI sont liés à leur URL lors du prochain enregistrement des paramètres. L’aperçu de génération capture ensemble la configuration et la clé.

Au démarrage, cocher **Préparer le CR en continu** (précoché si l’API est configurée), ou cliquer **Générer…** pendant la réunion. Dès que des tranches de **2 minutes** sont transcrites, Nova prépare leurs résumés et les consolide en brouillon visible dans l’onglet Compte rendu. Chaque requête présente sa destination, son modèle et son contenu et attend confirmation ; cette fenêtre laisse les commandes d’enregistrement accessibles. Refuser une requête arrête uniquement la préparation du CR.

À la fin, Nova réutilise les sections et consolidations déjà validées : seuls la dernière tranche et les regroupements manquants demandent des requêtes. Le CR final remplace le brouillon lorsque toute la transcription est prête. Pour minimiser l’attente après la réunion, confirmer les requêtes proposées pendant son déroulement ; la dernière consolidation dépend encore du délai de l’API et de sa confirmation.

**Générer…** fonctionne aussi après la réunion. Les réponses validées sont sauvegardées localement et réutilisées après une annulation ou une erreur réseau. Corriger le texte, modifier la liste des intervenants ou changer la destination/le modèle invalide les entrées concernées. Tous les intervenants connus sont fournis à l’API : le responsable d’une action peut parler dans une autre tranche. Les redirections HTTP sont refusées. Une annulation ou une erreur réseau conserve le compte rendu final précédent et les sections déjà préparées.

Le CR est rédigé dans la **langue dominante de la transcription**, détectée par le modèle de synthèse à partir des paroles. Aucun choix de langue n’est demandé. Le texte, les titres de sections, les colonnes et les mentions de champs absents suivent cette langue, y compris dans le brouillon, la copie Outlook et l’export HTML. Une réunion anglaise produit donc un CR anglais. Les anciens CR restent lisibles ; les anciennes requêtes mises en cache avec une consigne de français imposé ne sont pas réutilisées.

Le mail contient : date et résumé général, participants, contexte, décisions, actions avec responsables et échéances. Les décisions/actions doivent citer des IDs de passages existants ; les champs absents sont signalés dans la langue du CR. Les références structurées restent dans `meeting.json`. Relire le résultat : le contrôle du schéma ne garantit pas l’exactitude du raisonnement du modèle ni de sa détection de langue.

Corriger le texte, puis **Copier pour Outlook** : Nova fournit simultanément `CF_HTML` et du texte Unicode. **Exporter HTML…** produit un fichier local avec les mêmes sections et un tableau d’actions. Nova n’envoie aucun mail.

### Traduire le document terminé

1. Terminer le CR et ses corrections, puis cliquer **Traduire le CR…**.
2. Choisir ou saisir la langue cible. Cette commande utilise la même API que le CR.
3. Relire et confirmer chaque requête ; un document long est découpé en sections.
4. La traduction s’ouvre dans une fenêtre en lecture seule, avec **Copier pour Outlook** et **Exporter HTML…**.

La traduction utilise le **texte corrigé du CR**, sans remplacer l’original. La dernière
traduction est conservée séparément dans `meeting.json`, avec une copie du texte source.
Elle peut être rouverte depuis **Traduire le CR…**, sans nouvel appel API. Si l’original
a changé, cette version antérieure est signalée. Une nouvelle traduction réussie remplace
la précédente ; une annulation ou une erreur conserve la précédente et l’original.

## Stockage et paramètres

- Réunions : `%LOCALAPPDATA%\Nova\meetings` (modifiable dans Paramètres).
- Profils : `%LOCALAPPDATA%\Nova\voices.json` ; clé : `summary-key.dpapi`.
- `NOVA_DATA_DIR` remplace le dossier de données, notamment pour les tests.
- Effacer une réunion supprime ses WAV, transcription, compte rendu et traduction, sans effacer les profils confirmés. Effacer un profil empêche sa réutilisation future, sans modifier les transcriptions passées.
- Les WAV actifs ont des en-têtes mis à jour et les JSON sont remplacés atomiquement. `capture.json` appartient au thread de capture ; `meeting.json` au traitement ; `minutes-cache.json` conserve les réponses API et le brouillon ; `voices.pt`, la mémoire des voix de la réunion. Cette séparation évite qu’une sauvegarde de capture écrase la transcription ou le CR en cours. Au prochain démarrage, une session interrompue redevient récupérable. Une coupure matérielle ou un disque défaillant peut néanmoins perdre les derniers buffers.
- Une sauvegarde finale refusée peut être réessayée. Une suppression garde le manifeste tant qu’un fichier audio résiste à l’effacement. Un document invalide est signalé dans les logs et laissé sur disque sans bloquer les autres réunions.
- Réunions/API et niveau des logs : prochaine utilisation. Moteur de dictée, raccourci, micro de dictée et overlay : **redémarrer Nova**.
- Le build conserve la configuration existante et en fait une copie `.yaml.bak`. Les données de réunion sont hors du dossier de build.

## Vérifications et limites

Suite complète après import, langue automatique, traduction et contournement Sherpa :
**201 tests réussis** (Windows, 9 décembre 2026). Les tests couvrent aussi la traduction
du CR corrigé, sa sauvegarde séparée, le refus/l’annulation des requêtes, la réouverture
d’une traduction antérieure et la copie/export HTML avec titres localisés.

La détection automatique a aussi été exercée avec les vrais modèles locaux : **Nano
en mode clean** et **Transcribe 2.0 en mode verbatim** ont conservé intégralement les
phrases anglaises et françaises de deux extraits synthétiques de 10,26 s et 11,15 s,
sans langue imposée ni traduction. Les connexions Python étaient bloquées ; le micro
physique et l’API de compte rendu ne font pas partie de ce contrôle.

L’essai d’endurance d’une heure du 9 décembre 2026 **a échoué après 12 min 28 s**.
Windows signale une violation d’accès `0xc0000005` dans le module natif Sherpa,
pendant l’identification des voix du lot 560–570 s. Dernier avancement complet :
560 secondes ; retard : 187 secondes ; pic RSS échantillonné : 8 612 Mio.
Le passage conservé reproduit le plantage en appelant seulement `diarizer.process`,
sans charger Transcribe 2.0. Compléter ses fenêtres de 10 secondes avec du silence
évite le plantage sur cet extrait ; les horodatages restent bornés à l’audio d’origine.
Depuis le passage à Nemotron 3, la diarisation n’utilise plus Sherpa : ce plantage ne la
concerne plus. Seules les empreintes vocales y restent. La stabilité du traitement complet
d’une heure reste non validée.

Avec ce contournement, le rejeu des **150 lots conservés sur les deux pistes**
(747,69 secondes de capture) termine sans plantage : 248 segments, **444,5 secondes**
de traitement et **431,5 Mio de RSS au pic**. Ce contrôle exerce la diarisation et
les embeddings natifs, sans le modèle Transcribe chargé. Deux passages ont produit
le diagnostic Sherpa « No speakers found » ; le processus a poursuivi normalement.
Le résultat ne remplace pas un nouvel essai complet d’une heure avec Transcribe 2.0.

Ces nouvelles fonctions ne sont pas encore intégrées à l’EXE installé ; l’API réelle
de CR/traduction reste à qualifier faute d’URL et de modèle configurés.

Import long vérifié avec PyAV 19.0.2 : **une heure de WAV stéréo 48 kHz** (691 Mo)
convertie en 360 lots mono 16 kHz en **17,8 secondes**. RSS échantillonnée : 46,3 →
50,8 Mio, soit **4,5 Mio de croissance**. Les 57 600 000 échantillons de sortie ont
été vérifiés. Annulation, nettoyage des temporaires et intégrité SHA-256 du fichier
source validés. Cette mesure couvre le décodage/import, pas la transcription de l’heure.

Tests automatisés : rotation/récupération WAV, transcription avant l’arrêt, absence de retraitement des lots et vidage du dernier lot, sauvegardes concurrentes capture/transcription, reprise et corrections, réutilisation/invalidation des sections de CR, confirmation sans bloquer l’arrêt, fenêtres horodatées, absence de perte sur une sauvegarde refusée, interruption du processus modèle, marge d’identité, réattribution avant enrollment, validation des réponses API, consentement/annulation, échappement HTML et offsets UTF-8, migration de configuration et DPAPI Windows.

Validation du traitement continu (9 décembre 2026) : **166 tests réussis**, démarrage/paramètres/historique/pause/reprise/fermeture de l’interface vérifiés. Un essai synthétique à écriture accélérée avec **Transcribe 2.0 sur CPU** a transcrit un premier lot de 10 secondes (6 secondes de parole) avant l’arrêt, puis les 4 secondes finales de parole en **14,6 secondes après arrêt**, sans retraiter le premier passage. Le premier lot était prêt en 51,5 secondes, chargement initial compris ; RSS échantillonnée pendant cette première phase : 8 486 Mio. Un seul processus modèle, deux passages finaux, aucun avertissement. Ce test valide le pipeline incrémental, pas le débit soutenu d’une longue réunion réelle. L’API cible et le package EXE installé n’ont pas été requalifiés pour cette modification.

Sur le PC de référence, une capture réelle a produit simultanément les pistes micro Intel (48 kHz, quatre canaux) et loopback Realtek (48 kHz, deux canaux), avec arrêt propre. Les fenêtres Tk et la persistance des corrections ont été exercées. Les essais synthétiques valident le chemin technique, pas la qualité en réunion réelle.

Un essai hors ligne de 26 secondes avec deux voix synthétiques et rotation WAV forcée à 12 secondes a terminé en environ 64 secondes avec Transcribe 2.0, à 8,2 Gio de RAM au pic. Les deux voix sont distinguées ; de courts passages restent inconnus et une voix peut être sur-segmentée en plusieurs intervenants à fusionner manuellement.

Diarisation Nemotron 3 (29 décembre 2026) : environ 85 secondes de processeur pour 10 minutes de piste, empreintes vocales comprises, contre 18 auparavant, et environ 250 Mo de RAM en plus. Une réunion réelle de 33 minutes, rejouée comme un enregistrement en direct 5 fois plus rapide, est prête 3 secondes après l’arrêt (4 threads, modèle Nano). Par rapport à avant, son texte perd 0,4 % des mots, en change 1,3 % et en gagne 1,3 %. Une annulation suivie d’une reprise donne les mêmes intervenants qu’un traitement d’une traite. Les seuils de ressemblance viennent de cette seule réunion : ils restent à confirmer sur d’autres voix et d’autres micros.

Capture mono 16 kHz (17 décembre 2026) : chaque piste est convertie par le thread disque, pas par le callback audio. Les canaux sont moyennés comme à la lecture, puis PyAV rééchantillonne en gardant son état d’un bloc à l’autre : pas de clic aux bords des blocs ni des fichiers, et les débuts de fichiers restent exacts. 30 minutes synthétiques (micro 48 kHz stéréo, loopback 96 kHz 8 canaux) : 3 110 Mo natifs deviennent **115,2 Mo**, convertis environ 600 fois plus vite que le temps réel. Une capture réelle de 10 secondes avec ces deux formats a écrit 32 ko/s par piste. Les réunions enregistrées avant gardent leur format natif : elles s’ouvrent, s’écoutent et se retraitent comme avant.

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
