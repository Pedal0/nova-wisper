from wisper.engines.assets.constants import COHERE_MODELS

# Tray "Model" entries: key -> label. Keys are "parakeet" or a Cohere variant.
MODELS = [("parakeet", "Parakeet (rapide, léger)")] + [(v, f"Cohere Transcribe {v}") for v in COHERE_MODELS]
