import numpy as np


class FaceEmbedder:
    def __init__(self, app):
        self.app = app

    def get_embedding(self, frame, face):
        embedding = getattr(face, "embedding", None)
        if embedding is None:
            return None
        embedding = np.array(embedding, dtype="float32")
        norm = np.linalg.norm(embedding)
        if norm == 0:
            return None
        return embedding / norm