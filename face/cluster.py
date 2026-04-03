import numpy as np

CLUSTER_THRESHOLD = 0.55


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


def find_best_match(
    embedding: np.ndarray,
    centroids: dict,
    threshold: float = CLUSTER_THRESHOLD,
) -> tuple:
    best_person = None
    best_score = 0.0
    for person_id, centroid in centroids.items():
        score = cosine_similarity(embedding, centroid)
        if score > best_score:
            best_score = score
            best_person = person_id
    if best_score >= threshold:
        return best_person, best_score
    return None, best_score