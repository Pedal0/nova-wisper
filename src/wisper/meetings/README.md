# meetings — meeting features, grouped by role

Meeting features of Nova, grouped by role.

- `manager/` — the MeetingManager that runs meetings and drives both review windows.
- `store/` — meeting documents on disk.
- `voices/` — voice prints and saved speaker profiles.
- `speaker_models/` — pinned speaker ONNX assets and their validation.
- `capture/` — audio device listing and the two-track recorder.
- `importing/` — local transcript and audio/video imports.
- `worker/` — incremental speaker turns and ASR in a disposable process.
- `summary/` — structured minutes sent to the configured API.
