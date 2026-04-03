

"""
memory/enrolment.py — Enrolment & recognition logic
"""

import os
import time
import cv2
import numpy as np

from memory.database import (
    find_best_match,
    load_all_embeddings,
    register_person,
    add_embedding,
    update_visit,
    get_person,
    get_angles_for_person,
    count_embeddings_for_person,
    get_all_persons,
)

from face.pose import ALL_POSES

SIMILARITY_THRESHOLD = 0.70
NEW_PERSON_COOLDOWN_SEC = 2.0

CAPTURE_DIR = "captures"

_last_new_person_time = 0

_emb_cache = None
_pid_cache = None
_cache_dirty = True


# -------------------------------------------------
# Cache helpers
# -------------------------------------------------

def _invalidate_cache():
    global _cache_dirty
    _cache_dirty = True


def _get_cache():

    global _emb_cache, _pid_cache, _cache_dirty

    if _cache_dirty or _emb_cache is None:
        _emb_cache, _pid_cache, _ = load_all_embeddings()
        _cache_dirty = False

    return _emb_cache, _pid_cache


# -------------------------------------------------
# Save captured image
# -------------------------------------------------

def _save_capture(frame, person_id, angle):

    if frame is None:
        return ""

    if not isinstance(frame, np.ndarray):
        return ""

    if frame.size == 0:
        return ""

    try:
        folder = os.path.join(CAPTURE_DIR, person_id)
        os.makedirs(folder, exist_ok=True)

        ts = int(time.time() * 1000)
        path = os.path.join(folder, f"{angle}_{ts}.jpg")

        success = cv2.imwrite(path, frame)

        if not success:
            print("[capture] failed to write image")

        return path

    except Exception as e:
        print("[capture error]", e)
        return ""


# -------------------------------------------------
# Main enrolment function
# -------------------------------------------------

def enroll_face(
    embedding,
    frame=None,
    angle="unknown",
    blur_score=0.0,
    name=None
):

    global _last_new_person_time

    emb_cache, pid_cache = _get_cache()

    matched_id, score = find_best_match(
        embedding,
        threshold=SIMILARITY_THRESHOLD,
        embeddings=emb_cache,
        person_ids=pid_cache
    )

    # ---------------------------------------------
    # Known person
    # ---------------------------------------------

    if matched_id is not None:

        person_id = matched_id
        is_new = False

        seen_angles = get_angles_for_person(person_id)

        if angle not in seen_angles:
            stored = add_embedding(
                person_id,
                angle,
                embedding,
                blur_score
    )
        else:
            stored = False

        if stored:

            if frame is not None:
                _save_capture(frame, person_id, angle)

            _invalidate_cache()

        update_visit(person_id)

        remaining = ALL_POSES - seen_angles

        return person_id, is_new, score, remaining


    # ---------------------------------------------
    # Cooldown guard
    # ---------------------------------------------

    now = time.time()

    if now - _last_new_person_time < NEW_PERSON_COOLDOWN_SEC:

        persons = get_all_persons()

        if persons:

            last_id = persons[-1]["person_id"]

            seen_angles = get_angles_for_person(last_id)

            return last_id, False, score, ALL_POSES - seen_angles


    # ---------------------------------------------
    # Create new person
    # ---------------------------------------------

    _last_new_person_time = now

    if name:
        person_id = name
    else:
        persons = get_all_persons()
        next_num = len(persons) + 1
        person_id = f"person_{next_num}"

    register_person(person_id)

    add_embedding(
        person_id,
        angle,
        embedding,
        blur_score
    )

    if frame is not None:
        _save_capture(frame, person_id, angle)

    _invalidate_cache()

    print(f"[NEW PERSON] {person_id} score={score:.3f}")

    remaining = ALL_POSES - {angle}

    return person_id, True, score, remaining


# -------------------------------------------------
# Cache reset
# -------------------------------------------------

def reset_cache():

    _invalidate_cache()