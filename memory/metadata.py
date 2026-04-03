import json
import os
from datetime import datetime

STATS_FILE = os.path.join("store", "visit_stats.json")


class MetadataManager:
    def __init__(self, path: str = STATS_FILE):
        self.file = path
        self.data: dict = {}
        if os.path.exists(self.file):
            try:
                with open(self.file) as f:
                    self.data = json.load(f)
            except json.JSONDecodeError:
                self.data = {}

    def update_person(self, person_id: str, angle: str = "unknown") -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if person_id not in self.data:
            self.data[person_id] = {
                "visits": 0,
                "first_seen": now,
                "last_seen": now,
                "angles_seen": [],
            }
        rec = self.data[person_id]
        rec["visits"] += 1
        rec["last_seen"] = now
        if angle not in rec.get("angles_seen", []):
            rec.setdefault("angles_seen", []).append(angle)
        self._save()

    def get(self, person_id: str) -> dict:
        return self.data.get(person_id, {})

    def all_persons(self) -> dict:
        return self.data

    def rename(self, old_id: str, new_name: str) -> None:
        if old_id in self.data:
            self.data[new_name] = self.data.pop(old_id)
            self._save()

    def delete(self, person_id: str) -> None:
        if person_id in self.data:
            del self.data[person_id]
            self._save()

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.file) or ".", exist_ok=True)
        with open(self.file, "w") as f:
            json.dump(self.data, f, indent=2)