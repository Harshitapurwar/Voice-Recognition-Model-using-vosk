
"""
memory/tracker.py — Production Face Tracker
"""

from collections import deque, Counter
import uuid


# ─────────────────────────────────────────────
# Identity smoothing for one track
# ─────────────────────────────────────────────

class IdentityTracker:

    def __init__(self, window=15):

        self.history = deque(maxlen=window)

    def update(self, person_id):

        self.history.append(person_id)

        counts = Counter(self.history)

        return counts.most_common(1)[0][0]

    @property
    def stable(self):

        if len(self.history) < self.history.maxlen:
            return False

        return len(set(self.history)) == 1


# ─────────────────────────────────────────────
# IOU calculation
# ─────────────────────────────────────────────

def _iou(a,b):

    ax1,ay1,ax2,ay2 = a
    bx1,by1,bx2,by2 = b

    ix1=max(ax1,bx1)
    iy1=max(ay1,by1)
    ix2=min(ax2,bx2)
    iy2=min(ay2,by2)

    inter=max(0,ix2-ix1)*max(0,iy2-iy1)

    areaA=(ax2-ax1)*(ay2-ay1)
    areaB=(bx2-bx1)*(by2-by1)

    union=areaA+areaB-inter

    if union<=0:
        return 0

    return inter/union


# ─────────────────────────────────────────────
# Track object
# ─────────────────────────────────────────────

class Track:

    def __init__(self,box,window):

        self.id=str(uuid.uuid4())

        self.box=box

        self.tracker=IdentityTracker(window)

        self.age=0

        self.missed=0


# ─────────────────────────────────────────────
# Tracker pool
# ─────────────────────────────────────────────

class FaceTrackerPool:

    def __init__(self,
                 window=15,
                 iou_threshold=0.35,
                 max_missing=20):

        self.window=window

        self.iou_threshold=iou_threshold

        self.max_missing=max_missing

        self.tracks=[]


    # ─────────────────────────────

    def update(self,box,person_id):

        track=self._match(box)

        if track is None:

            track=Track(box,self.window)

            self.tracks.append(track)

        track.box=box

        track.age+=1

        track.missed=0

        identity=track.tracker.update(person_id)

        return identity


    # ─────────────────────────────

    def expire(self):

        for t in self.tracks:
            t.missed+=1

        self.tracks=[t for t in self.tracks if t.missed<=self.max_missing]


    # ─────────────────────────────

    def _match(self,box):

        best=None
        best_score=0

        for t in self.tracks:

            score=_iou(box,t.box)

            if score>best_score:

                best_score=score
                best=t

        if best_score>=self.iou_threshold:

            return best

        return None


    # ─────────────────────────────
    # debugging helper
    # ─────────────────────────────

    def active_tracks(self):

        return len(self.tracks)