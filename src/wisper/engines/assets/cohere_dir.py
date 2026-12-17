from wisper.engines.assets.constants import COHERE_MODELS


def cohere_dir(variant: str) -> str:
    return "models/" + COHERE_MODELS[variant][0].split("/")[1]
