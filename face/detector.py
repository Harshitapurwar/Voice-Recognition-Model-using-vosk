from insightface.app import FaceAnalysis


class FaceDetector:
    def __init__(self, ctx_id: int = -1):
        self.app = FaceAnalysis(name="buffalo_l")
        self.app.prepare(ctx_id=ctx_id, det_size=(640, 640))

    def detect(self, frame):
        return self.app.get(frame)