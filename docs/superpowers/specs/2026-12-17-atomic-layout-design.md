# Nova : arborescence atomique pour les agents

## Intention

Un agent (Claude Code, Codex ou un autre harness) doit trouver où modifier ou ajouter une fonctionnalité en
lisant seulement des README, puis lire un fichier court et le comprendre tout de suite. Le but est de
consommer peu de tokens et de ne pas errer dans le code.

Règle choisie par l'utilisateur : **une petite fonction par fichier**, rangée dans des sous-dossiers, avec un
README à chaque niveau qui décrit ce qu'il contient.

## Objectifs

- Chaque fichier Python contient une seule fonction, une seule méthode ou une seule classe.
- Chaque dossier a un `README.md` : une ligne par fichier ou sous-dossier, au format
  « nom — ce que ça fait ». Pas de code dans les README.
- Un fichier d'entrée à la racine (`AGENTS.md`, importé par `CLAUDE.md`) dit par où commencer et rappelle
  les règles.
- Des tests font respecter les règles, pour que la structure ne se dégrade pas au fil des ajouts.
- Le code Rust de l'interface (`ui/src`) suit la même règle, avec les exceptions imposées par le langage.

## Non-objectifs

- Aucun changement de comportement, de texte visible, de protocole JSON entre Python et Rune, ni de format
  de fichiers (`config.yaml`, `notes.json`, `launcher.json`, documents de réunion).
- Le build tkinter (`--tk`) est conservé : c'est le recours pour les PC qui n'ont pas Rust ou sur lesquels
  l'interface Rune ne démarre pas. Son code est découpé comme le reste.
- Les fichiers de test ne sont pas découpés : ils gardent leur organisation par fonctionnalité. Seuls leurs
  imports et leurs cibles de patch suivent le déplacement du code.
- Les dettes existantes repérées pendant l'analyse ne sont pas corrigées ici : 8 fichiers de test absents de
  la liste CI, table du protocole périmée dans la spec Rune, `__version__` (0.1.0) différent de
  `pyproject.toml` (0.2.0).

## Anti-objectifs

Le travail est raté, même s'il « marche », si :

- le build PyInstaller perd Cohere ou une dépendance sans erreur à la compilation ;
- un test est supprimé, affaibli ou contourné pour passer ;
- des modules de compatibilité ré-exportent les anciens chemins : deux chemins pour la même fonction
  égarent les agents ;
- des fichiers d'une ligne de logique se multiplient avec plus d'imports que de code, là où une exception
  documentée ci-dessous s'applique.

## Approches considérées

1. **Une responsabilité par fichier** (30 à 150 lignes, fonctionnalités en dossiers, README par dossier).
   Moins de fichiers et des flux lisibles en une seule lecture. Recommandée par l'assistant, écartée par
   l'utilisateur : il veut des fichiers les plus courts possible.
2. **README seuls**, sans déplacer le code. Gain rapide, sans risque, mais les gros fichiers restent
   (`meetings.py` fait 1 422 lignes).
3. **Une fonction par fichier, classes assemblées.** Choisie par l'utilisateur. Chaque méthode vit dans
   son fichier ; le fichier de la classe ne fait qu'assembler ses méthodes. L'état partagé (`self`) ne
   change pas, et les tests qui patchent une méthode sur la classe continuent de marcher.

## Règles Python

### Fichiers

- Un fichier = une définition de premier niveau (`def` ou `class`). Le fichier porte le nom exact de la
  définition : `on_press.py` contient `def on_press`, `_tick_partial.py` contient `def _tick_partial`.
  Une classe va dans un fichier au nom de la classe en snake_case : `orchestrator.py` contient
  `class Orchestrator`.
- Une fonction imbriquée (closure) reste dans sa fonction parente. Seules les fonctions de premier niveau
  et les méthodes ont leur propre fichier.
- Visée : 40 lignes au plus par fichier. Ce n'est pas une limite dure : une fonction plus longue n'est pas
  réécrite pour tenir, puisque le comportement ne doit pas changer.
- Les constantes d'un dossier sont regroupées dans `constants.py` (couleurs, regex, libellés, tables de
  réglages).
- Les `__init__.py` sont vides. Les imports visent toujours le fichier de la définition :
  `from wisper.dictation.orchestrator.orchestrator import Orchestrator`.

### Classes assemblées

Le fichier de la classe importe chaque méthode puis l'attache dans le corps de la classe :

```python
from wisper.dictation.orchestrator.on_press import on_press
from wisper.dictation.orchestrator.on_release import on_release


class Orchestrator:
    """State machine: IDLE → CAPTURE → FINALISE → INJECT → IDLE."""

    on_press = on_press
    on_release = on_release
```

- `__init__`, les `@property` et les `@staticmethod` suivent la même règle : `__init__.py` est réservé aux
  paquets, donc le constructeur va dans `init.py` (`def __init__`), attaché par `__init__ = __init__`.
  Une propriété s'attache avec `name = property(name)`.
- Un fichier de méthode n'importe jamais le fichier de sa classe (pas de cycle).
- Une méthode définie hors du corps de la classe ne peut pas utiliser `super()` sans argument ni les
  attributs à double soulignement (`self.__x`, renommés par Python). Le code actuel n'en utilise aucun ;
  le test de structure les interdit. Vérifié : assemblage, `property`, `mock.patch.object` sur la classe et
  pickle fonctionnent avec ce modèle.
- Quand une classe a plus d'une douzaine de méthodes, ses fichiers sont groupés en sous-dossiers par
  rôle (par exemple `storage/`, `tk_view/`, `rune/`, `recording/`), chacun avec son README.

### Exceptions (restent en un seul fichier)

- Les petites classes dont toutes les méthodes font 5 lignes ou moins et dont le fichier tient en
  40 lignes : les doublures de widgets de `meetings.py` (`_Var`, `_Tree`, `_Text`, `_Book`, `_Button`,
  `_Window`), les structures `ctypes` (`_Blob`, `_BitmapHeader`, `_Blend`).
- La dataclass `Config` et sa validation `__post_init__`.
- `src/wisper/app.py`, point d'entrée (voir plus bas).

Chaque exception est listée dans le test de structure, avec sa raison en commentaire.

### Imports et patchs

- Un import aujourd'hui placé dans une fonction y reste. Ces imports évitent de charger torch, sherpa,
  tkinter, pyaudiowpatch ou av au démarrage, et plusieurs tests en dépendent : un import remonté en haut de
  fichier rendrait des patchs de test sans effet, sans qu'aucun test n'échoue.
- Un test patche le nom là où il est lu. Si `main` lit `ModelProcess` depuis
  `wisper/startup/main.py`, le patch vise `wisper.startup.main.ModelProcess`. Quand un nom patché est lu
  par plusieurs fichiers après le découpage, le test reçoit un patch par fichier lecteur : un patch oublié
  ne fait rien et ne fait échouer aucun test. Cas connus : `time` dans la fixture de
  `test_overlay_motion.py`, `meeting_summary._request`, `settings.load_api_key`, `app._root`. Le plan
  liste, pour chaque étape, les patchs concernés et leurs nouveaux chemins.
- Les noms privés importés par les tests (`_call_llm`, `_request`, `_between`, `_serve`…) gardent leur nom.

### Points sensibles

- **Point d'entrée.** `src/wisper/app.py` reste à sa place : `Nova.spec`, `NovaDebug.spec`,
  `pyproject.toml` (`wisper.app:main`) et la commande de dev `python src/wisper/app.py` le visent. Il ne
  contient que `mp.freeze_support()` sous `__main__`, l'import de `main` et son appel. Il reste léger :
  les processus enfants lancés en mode spawn le ré-exécutent.
- **`app.main`.** Ses 340 lignes de fonctions imbriquées partageant des variables `nonlocal` deviennent une
  classe (`NovaApp`) dont l'état (`listening`, `paused`, `meeting_active`, `quitting`, `resource_lock`,
  `cfg`) est sur `self` et dont chaque fonction imbriquée devient une méthode. Les tests de `test_app.py`
  qui appellent ces fonctions via les arguments capturés reçoivent des méthodes liées.
- **Hook PyInstaller.** `hooks/hook-wisper.cohere_transcriber.py` ne s'exécute que si le module
  `wisper.cohere_transcriber` existe. Il est renommé d'après le paquet qui contient le transcripteur Cohere
  (`hook-wisper.engines.cohere.py`), et un test vérifie que chaque hook nomme un module importable.
- **Processus enfants.** `model_process._serve` et `meeting_worker.run_meeting` sont lancés par nom
  qualifié. Leurs nouveaux chemins sont mis à jour partout où ils sont lancés, et dans
  `test_model_process.py`.
- **Noms de dossiers.** En dev, `src/wisper` est en tête de `sys.path` : un dossier de premier niveau qui
  porte le nom d'un module standard le masquerait. `test_module_names.py` vérifie aussi les dossiers.
- **État global.** Le cache de `free_models` (`_lock`, `_catalog`, `_working`) reste un objet unique,
  dans `shared/free_models/state.py`, lu par chaque fonction du dossier. Le fixture `reset()` des tests
  continue de le vider.
- **Specs PyInstaller.** `hiddenimports=['wisper.overlay']` suit le nouveau chemin de l'overlay tkinter.

## Arborescence Python cible

```
src/wisper/
  README.md
  app.py              point d'entrée, inchangé pour les specs et la commande de dev
  startup/            main, NovaApp (l'ancien câblage de app.main), vérifications --check-*
  config/             Config, load_config, save_settings, save_config
  shared/             write_json, user_data_dir, check_api_url, open_api, free_models, api_key,
                      logging_setup, acquire_instance, html_clipboard, démarrage avec Windows
  engines/            model_assets, Parakeet, Cohere, create_transcriber, ModelProcess
  dictation/          Orchestrator, mot d'éveil et routage, AudioCapture, HotkeyListener, TextInjector
  notes/              stamp, NoteManager
  launcher/           extract_commands, call_llm, AppLauncher
  settings/           tables de réglages, model_statuses, SettingsWindow
  meetings/
    capture/          devices, TrackWriter, MeetingRecorder
    store/            documents de réunion (lecture, création, reprise, suppression, édition)
    voices/           profils vocaux et correspondance des voix
    speaker_models/   modèles de voix et leur vérification
    importing/        import VTT/DOCX/SRT/TXT et audio/vidéo
    worker/           traitement en processus enfant (diarisation, ASR, échos)
    summary/          compte rendu, traduction, rendu texte/HTML
    manager/          MeetingManager et ses doublures de widgets
  ui/
    rune/             find_ui_exe, RuneUI, RunePill, RuneTray
    tk/               overlay, halo, TrayApp, fenêtres, TkHost
```

Correspondance détaillée module par module : établie dans le plan de migration.

## Règles Rust (`ui/src`)

- Un dossier par module (`pill/`, `notes/`, `apps/`, `settings/`, `meetings/`, `protocol/`, `theme/`,
  `lens/`, `win_icons/`, `tray/`), avec `mod.rs` qui déclare les sous-modules. Les widgets partagés
  (`button`, `icon_button`, `switch`, icônes) passent dans `widgets/`. Les dialogues passent sous
  `meetings/dialogs/`, ce qui supprime le cycle `meetings` ↔ `dialogs`.
- Un fichier = une fonction, un type (struct ou enum avec son `impl Default`) ou une méthode d'un bloc
  `impl` inhérent. Les champs et fonctions privés utilisés depuis un autre fichier passent en
  `pub(crate)` ou `pub(super)`.
- Exceptions imposées par le langage ou la sûreté :
  - `enum In`, `enum Out` et le `match` exhaustif de `Dispatcher::handle` restent entiers ;
  - un bloc `impl Trait for Type` reste entier (`Compositor::render` de `lens`) ;
  - le bloc `unsafe` de `exe_icon_rgba` reste entier, sa justification de sûreté couvre tout le bloc ;
  - la macro `colors!` et ses 33 couleurs restent dans un fichier ;
  - les paires `cfg(windows)` / `cfg(not(windows))` restent ensemble ;
  - une fonction `view` reste entière même au-delà de 40 lignes, une chaîne de construction coupée en
    morceaux se lit moins bien.
- Les tests restent groupés par module dans `tests.rs` (`#[cfg(test)] mod tests;`).
- Les `include_bytes!` et `include_str!` sont relatifs au fichier : leurs chemins sont corrigés à chaque
  déplacement.

## README et fichier d'entrée

- Les README sont en anglais, comme le code et le README principal. Format :

  ```
  # dictation/orchestrator

  Push-to-talk state machine: IDLE → CAPTURE → FINALISE → INJECT → IDLE.

  - `orchestrator.py` — class Orchestrator; attaches the methods below.
  - `on_press.py` — starts the microphone and the preview thread.
  - `storage/` — ...
  ```

- `AGENTS.md` à la racine : où commencer (`src/wisper/README.md` pour Python, `ui/src/README.md` pour
  l'interface), les règles ci-dessus, les commandes de test et de build. `CLAUDE.md` ne contient que
  `@AGENTS.md`, pour une seule source.
- La section « Project Structure » du README principal renvoie aux README de dossiers.

## Tests de structure (nouveaux)

- **Une définition par fichier** : chaque module de `src/wisper` (hors `__init__.py`) a au plus une
  définition de premier niveau, hors exceptions listées ; chaque `__init__.py` est vide, sauf
  `src/wisper/__init__.py` qui garde `__version__` (non-objectif : on n'y touche pas).
- **Un élément par fichier en Rust** : un test Python (la CI tourne sans cargo) compte, dans chaque `.rs`
  de `ui/src`, les éléments de premier niveau écrits en colonne 0 (`fn`, `struct`, `enum`, `impl`,
  `macro_rules!`, avec ou sans `pub`/`pub(crate)`). Au plus un par fichier, avec ces règles :
  - `mod.rs` ne contient que des `mod` et des `use` ; `main.rs` contient les `mod` du crate et `fn main` ;
  - les `const` et `static` d'un dossier vont dans `constants.rs` (icônes, `PREVIEW_SCENES`, `FONTS`,
    `TOOLING_FLAGS`, temps et tailles de la pilule) ;
  - `tests.rs` est exempté ; une méthode réservée aux tests (`Pill::progress`) va dans son propre fichier
    sous `#[cfg(test)]` ;
  - les exceptions Rust listées plus haut sont dans une liste d'autorisations du test, chacune avec sa
    raison.
- **README** : chaque dossier de `src/wisper` et de `ui/src` a un `README.md` qui cite chacun de ses
  fichiers et sous-dossiers, et ne cite pas de fichier absent.
- **Hooks PyInstaller** : chaque `hooks/hook-<module>.py` nomme un module trouvable par
  `importlib.util.find_spec`.
- **Noms** : `test_module_names.py` couvre aussi les dossiers de premier niveau.

Ces tests sont ajoutés à la liste de la CI (`.github/workflows/tests.yml`).

## Déroulement

- Branche `refactor/atomic-layout`, un commit par étape, la suite complète verte après chaque étape
  (référence : 348 réussis, 7 ignorés).
- Ordre : tests de structure ; `shared/` et `config/` (presque des feuilles du graphe d'imports :
  `config` lit `model_assets`, qui ne bouge qu'avec `engines/` ; l'ancien module existe jusque-là) ; `engines/` (avec
  le renommage du hook) ; `dictation/` ; `notes/`, `launcher/`, `settings/` ; `meetings/` ; `ui/` ;
  `startup/` et `app.py` ; specs, docs et CI ; Rust ; `AGENTS.md`.
- Pendant la migration, le test « une définition par fichier » s'applique aux dossiers déjà migrés ; à la
  fin, `src/wisper` ne contient plus que `app.py`, `__init__.py`, `README.md` et les dossiers.
- Vérification finale : la suite Python ; `cargo test` et `cargo build --release` dans `ui/` ; les deux
  builds (`scripts/build.py` et `--tk`) ; un démarrage de l'exe compilé qui charge le transcripteur Cohere,
  pour prouver que le hook a bien embarqué Transformers.
- La fusion dans `main` attend l'accord de l'utilisateur.

## Laissé au builder

- Les noms exacts des sous-dossiers de regroupement des grosses classes (`MeetingManager`, `AppLauncher`,
  `OverlayHUD`, `NoteManager`).
- Le découpage de `main` entre `startup/main.py` et les méthodes de `NovaApp`.
- La façon de démarrer l'exe compilé pour la vérification finale.
