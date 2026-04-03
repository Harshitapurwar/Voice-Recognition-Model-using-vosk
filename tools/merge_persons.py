"""
tools/merge_persons.py
======================
Interactive utility to merge duplicate person IDs in the database.

Run from project root:
    python tools/merge_persons.py

Use case: you ran the system and the same physical person ended up as
person_1, person_2, person_3 etc. This script lets you pick which IDs
are actually the same person and merges them into one canonical ID.

What it does:
  1. Shows all current persons with their angle coverage and visit counts
  2. You type which IDs to merge and what to call the merged result
  3. It rewrites embeddings.npy, labels.json, metadata.json, visit_stats.json
  4. It renames capture folders on disk
"""

import os
import sys
import shutil

# Allow running from project root without installing as a package
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.database import load_memory, save_memory, get_person_metadata
from memory.metadata import MetadataManager
from face.pose import ALL_POSES


def show_persons(embeddings, labels, metadata, stats):
    persons = sorted(set(labels))
    print("\n─── Current persons in database ─────────────────────────────")
    print(f"  {'ID':<18} {'Embeds':>7}  {'Angles':<30}  {'Visits':>6}")
    print("  " + "─" * 65)
    for pid in persons:
        person_meta = get_person_metadata(pid, labels, metadata)
        angles_seen = {m.get("angle") for m in person_meta} & ALL_POSES
        angle_str   = " ".join(
            f"[{p[0].upper()}]" if p in angles_seen else f" {p[0].lower()} "
            for p in ["front", "left", "right", "up", "down"]
        )
        count  = labels.count(pid)
        visits = stats.get(pid, {}).get("visits", 0)
        print(f"  {pid:<18} {count:>7}  {angle_str}  {visits:>6}v")
    print("─────────────────────────────────────────────────────────────\n")


def merge(ids_to_merge: list, target_name: str):
    embeddings, labels, metadata = load_memory()
    stats = MetadataManager()

    # Validate
    all_persons = set(labels)
    for pid in ids_to_merge:
        if pid not in all_persons:
            print(f"  ERROR: '{pid}' not found in database.")
            return False

    print(f"\n  Merging {ids_to_merge} → '{target_name}'")

    # Rewrite labels
    new_labels = [
        target_name if lbl in ids_to_merge else lbl
        for lbl in labels
    ]

    # Merge visit stats: sum visits, union angles_seen, keep earliest first_seen
    merged_stat = {
        "visits": 0,
        "first_seen": "9999-99-99",
        "last_seen":  "0000-00-00",
        "angles_seen": [],
    }
    for pid in ids_to_merge:
        s = stats.get(pid)
        if not s:
            continue
        merged_stat["visits"]      += s.get("visits", 0)
        merged_stat["first_seen"]   = min(merged_stat["first_seen"], s.get("first_seen", "9999"))
        merged_stat["last_seen"]    = max(merged_stat["last_seen"],  s.get("last_seen",  "0000"))
        for a in s.get("angles_seen", []):
            if a not in merged_stat["angles_seen"]:
                merged_stat["angles_seen"].append(a)

    # Update stats file
    for pid in ids_to_merge:
        if pid != target_name:
            stats.delete(pid)
    stats.data[target_name] = merged_stat
    stats._save()

    # Save merged embeddings DB
    save_memory(embeddings, new_labels, metadata)

    # Merge capture folders on disk
    target_cap = os.path.join("captures", target_name)
    os.makedirs(target_cap, exist_ok=True)
    for pid in ids_to_merge:
        if pid == target_name:
            continue
        src_cap = os.path.join("captures", pid)
        if os.path.isdir(src_cap):
            for fname in os.listdir(src_cap):
                src  = os.path.join(src_cap, fname)
                dst  = os.path.join(target_cap, fname)
                if not os.path.exists(dst):
                    shutil.move(src, dst)
            shutil.rmtree(src_cap, ignore_errors=True)
            print(f"  Merged captures/{pid}/ → captures/{target_name}/")

    print(f"  Done. '{target_name}' now has {new_labels.count(target_name)} embeddings.\n")
    return True


def main():
    embeddings, labels, metadata = load_memory()
    stats = MetadataManager()

    if not labels:
        print("Database is empty — nothing to merge.")
        return

    show_persons(embeddings, labels, metadata, stats)

    print("Enter the person IDs to merge, separated by commas.")
    print("Example:  person_1, person_2, person_3")
    raw = input("IDs to merge: ").strip()
    if not raw:
        print("Aborted.")
        return

    ids = [x.strip() for x in raw.split(",") if x.strip()]
    if len(ids) < 2:
        print("Need at least 2 IDs to merge.")
        return

    print(f"\nThese IDs will be merged into one: {ids}")
    target = input(f"Name for the merged person [{ids[0]}]: ").strip() or ids[0]

    confirm = input(f"Confirm merge {ids} → '{target}'? [y/N]: ").strip().lower()
    if confirm != "y":
        print("Aborted.")
        return

    ok = merge(ids, target)
    if ok:
        # Show updated DB
        embeddings, labels, metadata = load_memory()
        show_persons(embeddings, labels, metadata, MetadataManager())


if __name__ == "__main__":
    main()