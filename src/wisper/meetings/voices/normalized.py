import numpy as np


def normalized(vector) -> np.ndarray:
    array = np.asarray(vector, dtype=np.float32)
    if array.ndim != 1 or not array.size or not np.isfinite(array).all() or np.linalg.norm(array) < 1e-8:
        raise ValueError("Empreinte vocale invalide")
    return array / np.linalg.norm(array)
