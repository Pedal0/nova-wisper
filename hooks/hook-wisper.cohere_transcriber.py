"""Transformers resolves model/processor classes and their source files lazily."""
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata, is_module_satisfies

if is_module_satisfies("transformers"):
    datas = collect_data_files("transformers", include_py_files=True)
    # Imported by Transformers even when downloadable Hub kernels are disabled.
    datas += collect_data_files("kernels")
    datas += copy_metadata("transformers", recursive=True)
    hiddenimports = collect_submodules("transformers.models.cohere_asr_v2")
    hiddenimports += collect_submodules("transformers.models.cohere_asr")
    hiddenimports += ["transformers.tokenization_utils_tokenizers", "librosa"]
