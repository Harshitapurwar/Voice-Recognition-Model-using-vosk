

"""
face/quality.py — Production Face Quality Filter
"""

import cv2
import numpy as np


# ─────────────────────────────────────────────
# Quality thresholds
# ─────────────────────────────────────────────

BLUR_THRESHOLD = 120
MIN_FACE_SIZE  = 80
MIN_DET_SCORE  = 0.75

MIN_ASPECT_RATIO = 0.65
MAX_ASPECT_RATIO = 1.6

CROP_MARGIN = 0.10


# ─────────────────────────────────────────────
# Face crop with margin
# ─────────────────────────────────────────────

def crop_face(frame, face):

    x1,y1,x2,y2 = map(int,face.bbox)

    w = x2-x1
    h = y2-y1

    mx = int(w*CROP_MARGIN)
    my = int(h*CROP_MARGIN)

    x1 = max(0,x1-mx)
    y1 = max(0,y1-my)
    x2 = min(frame.shape[1],x2+mx)
    y2 = min(frame.shape[0],y2+my)

    if x2<=x1 or y2<=y1:
        return None

    return frame[y1:y2,x1:x2]


# ─────────────────────────────────────────────
# Blur detection
# ─────────────────────────────────────────────

def is_blurry(img,threshold=BLUR_THRESHOLD):

    if img is None or img.size==0:
        return True

    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)

    score=cv2.Laplacian(gray,cv2.CV_64F).var()

    return score<threshold


# ─────────────────────────────────────────────
# Size check
# ─────────────────────────────────────────────

def is_too_small(face):

    x1,y1,x2,y2 = face.bbox

    return (x2-x1)<MIN_FACE_SIZE or (y2-y1)<MIN_FACE_SIZE


# ─────────────────────────────────────────────
# Detection confidence
# ─────────────────────────────────────────────

def is_low_confidence(face,threshold=MIN_DET_SCORE):

    return float(face.det_score)<threshold


# ─────────────────────────────────────────────
# Aspect ratio check
# ─────────────────────────────────────────────

def bad_aspect_ratio(face):

    x1,y1,x2,y2 = face.bbox

    w = x2-x1
    h = y2-y1

    if h==0:
        return True

    ratio=w/h

    return ratio<MIN_ASPECT_RATIO or ratio>MAX_ASPECT_RATIO


# ─────────────────────────────────────────────
# Main quality gate
# ─────────────────────────────────────────────

def face_is_usable(frame,face):

    if is_too_small(face):
        return False,"face too small"

    if is_low_confidence(face):
        return False,"low confidence"

    if bad_aspect_ratio(face):
        return False,"bad aspect"

    crop = crop_face(frame,face)

    if crop is None:
        return False,"invalid bbox"

    if is_blurry(crop):
        return False,"blurry"

    return True,""