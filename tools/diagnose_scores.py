"""
tools/diagnose_scores.py
========================
Prints the pairwise cosine similarity between all person centroids in the DB.

Run from project root:
    python tools/diagnose_scores.py

How to read the output:
  - Diagonal = 1.000 (always, same centroid vs itself)
  - Same physical person who got split into person_1/person_2:
      their cross-score will be HIGH  (e.g. 0.78) — you should merge them
  - Different physical persons:
      their cross-score should be LOW (e.g. 0.20) — good, they're well separated

Use this output to calibrate SIMILARITY_THRESHOLD in enrolment.py:
  - Set threshold just BELOW the lowest same-person score you observe
  - Set threshold just ABOVE the highest different-person score you observe
  - A good target range is  0.65 – 0.72  for buffalo_l
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from memory.database import load_memory, compute_centroids, get_person_metadata
from face.cluster import cosine_similarity
from face.pose import ALL_POSES


def main():
    embeddings, labels, metadata = load_memory()

    if not labels:
        print("Database is empty.")
        return

    persons  = sorted(set(labels))
    centroids = compute_centroids(embeddings, labels)

    print(f"\n{'─'*60}")
    print(f"  Persons in DB: {len(persons)}")
    print(f"  Total embeddings: {len(embeddings)}")
    print(f"{'─'*60}\n")

    # Per-person summary
    for pid in persons:
        person_meta = get_person_metadata(pid, labels, metadata)
        angles = {m.get("angle") for m in person_meta} & ALL_POSES
        count  = labels.count(pid)
        angle_str = ", ".join(sorted(angles)) or "none"
        print(f"  {pid:<16}  {count:>3} embeddings  angles=[{angle_str}]")

    # Pairwise similarity matrix
    print(f"\n{'─'*60}")
    print("  Pairwise centroid similarity matrix\n")

    col_w = 10
    header = " " * 18 + "".join(f"{p[:col_w]:>{col_w}}" for p in persons)
    print(header)

    for pid_a in persons:
        row = f"  {pid_a:<16}"
        for pid_b in persons:
            sim = cosine_similarity(
                np.array(centroids[pid_a], dtype="float32"),
                np.array(centroids[pid_b], dtype="float32"),
            )
            # Highlight suspicious same-person splits
            flag = ""
            if pid_a != pid_b and sim > 0.60:
                flag = " !"   # likely same person
            row += f"{sim:>{col_w}.3f}{flag}"
        print(row)

    print(f"\n  '!' = similarity > 0.60 — likely the same physical person.")
    print(f"  Recommended action: run  python tools/merge_persons.py")
    print(f"\n  Current SIMILARITY_THRESHOLD in enrolment.py: 0.68")
    print(f"  Adjust it so same-person scores are ABOVE it")
    print(f"  and different-person scores are BELOW it.\n")


if __name__ == "__main__":
    main()
