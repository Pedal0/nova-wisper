"""Transformers resolves model/processor classes and their source files lazily."""
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata, is_module_satisfies

if is_module_satisfies("transformers"):
    datas = collect_data_files("transformers", include_py_files=True, excludes=["**/modular_*.py"])
    # Imported by Transformers even when downloadable Hub kernels are disabled.
    datas += collect_data_files("kernels")
    datas += copy_metadata("transformers", recursive=True)
    # Modular files generate the runtime classes; they are not inference dependencies.
    runtime_module = lambda name: ".modular_" not in name
    hiddenimports = collect_submodules("transformers.models.cohere_asr_v2", filter=runtime_module)
    hiddenimports += collect_submodules("transformers.models.cohere_asr", filter=runtime_module)
    hiddenimports += ["transformers.tokenization_utils_tokenizers"]
    # Meeting voices: the diarizer and its feature extractor, picked by name from the model's config.
    hiddenimports += collect_submodules("transformers.models.nemotron3_diarization", filter=runtime_module)
    hiddenimports += collect_submodules("transformers.models.nemotron_asr_streaming", filter=runtime_module)
    # Word times for sentence-aware dictation: Transformers only finds torchaudio, it never imports it here.
    if is_module_satisfies("torchaudio"):
        hiddenimports += ["torchaudio", "torchaudio.functional"]
        datas += copy_metadata("torchaudio")
