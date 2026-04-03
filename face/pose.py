
"""
face/pose.py — Production Face Pose Estimation
"""

import numpy as np
from collections import deque, Counter


# ─────────────────────────────────────────────
# Pose constants
# ─────────────────────────────────────────────

ALL_POSES  = {"front","left","right","up","down"}
POSE_ORDER = ["front","left","right","up","down"]

LATERAL_RATIO   = 0.18
VERTICAL_RATIO  = 0.15
EXTREME_RATIO   = 0.45

POSE_SMOOTH_WINDOW = 5


# ─────────────────────────────────────────────
# Pose smoother
# ─────────────────────────────────────────────

class PoseSmoother:

    def __init__(self,window=POSE_SMOOTH_WINDOW):

        self.history = deque(maxlen=window)

    def update(self,pose):

        self.history.append(pose)

        counts = Counter(self.history)

        return counts.most_common(1)[0][0]


pose_smoother = PoseSmoother()


# ─────────────────────────────────────────────
# Pose estimation
# ─────────────────────────────────────────────

def estimate_pose(face):

    kps = face.kps

    left_eye  = np.array(kps[0])
    right_eye = np.array(kps[1])
    nose      = np.array(kps[2])

    eye_center = (left_eye + right_eye) / 2.0

    dx = nose[0] - eye_center[0]
    dy = nose[1] - eye_center[1]

    face_width = np.linalg.norm(left_eye - right_eye)

    if face_width <= 1:
        return "front"

    dx_ratio = dx / face_width
    dy_ratio = dy / face_width


    # extreme chin-up
    if dy_ratio > EXTREME_RATIO:
        pose = "extreme_down"

    elif dx_ratio > LATERAL_RATIO:
        pose = "right"

    elif dx_ratio < -LATERAL_RATIO:
        pose = "left"

    elif dy_ratio < -VERTICAL_RATIO:
        pose = "up"

    elif dy_ratio > VERTICAL_RATIO * 2:
        pose = "down"

    else:
        pose = "front"


    return pose_smoother.update(pose)


# ─────────────────────────────────────────────
# Pose usability
# ─────────────────────────────────────────────

def pose_is_usable(pose):

    return pose != "extreme_down"


# ─────────────────────────────────────────────
# Metadata helpers
# ─────────────────────────────────────────────

def poses_collected(metadata_list):

    return {m.get("angle","unknown") for m in metadata_list}


def needs_more_angles(metadata_list):

    return not ALL_POSES.issubset(poses_collected(metadata_list))