import json
import os
import csv
from typing import List, Optional, Tuple


class PersonInfo:
    """Authorized person information."""
    
    def __init__(self, person_id: str, name: str, role: str = "user",
                 image_path: str = "", allow_start: str = "00:00",
                 allow_end: str = "23:59"):
        self.person_id = person_id
        self.name = name
        self.role = role          # "admin" or "user"
        self.image_path = image_path
        self.allow_start = allow_start  # HH:MM format
        self.allow_end = allow_end      # HH:MM format
    
    def is_allowed_now(self) -> bool:
        import datetime
        now = datetime.datetime.now()
        try:
            start_h, start_m = map(int, self.allow_start.split(':'))
            end_h, end_m = map(int, self.allow_end.split(':'))
        except (ValueError, AttributeError):
            return True  # Allow on malformed time (fail-open is safer than fail-closed)
        current_minutes = now.hour * 60 + now.minute
        start_minutes = start_h * 60 + start_m
        end_minutes = end_h * 60 + end_m
        if end_minutes == 0 and end_h == 0 and end_m == 0:
            end_minutes = 24 * 60
        if end_minutes < start_minutes:
            end_minutes += 24 * 60
        if current_minutes < start_minutes:
            current_minutes += 24 * 60
        return start_minutes <= current_minutes <= end_minutes
    
    def to_dict(self) -> dict:
        return {
            'person_id': self.person_id,
            'name': self.name,
            'role': self.role,
            'image_path': self.image_path,
            'allow_start': self.allow_start,
            'allow_end': self.allow_end,
        }
    
    @classmethod
    def from_dict(cls, d: dict) -> 'PersonInfo':
        return cls(
            person_id=d.get('person_id', ''),
            name=d.get('name', ''),
            role=d.get('role', 'user'),
            image_path=d.get('image_path', ''),
            allow_start=d.get('allow_start', '00:00'),
            allow_end=d.get('allow_end', '23:59'),
        )


class FaceDatabase:
    """Manages authorized person database."""
    
    DEFAULT_PATH = os.path.join(os.path.dirname(__file__), 'face_db.json')
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or self.DEFAULT_PATH
        self.persons: List[PersonInfo] = []
        self.load()
    
    def load(self):
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.persons = []
                base_dir = os.path.dirname(self.db_path)
                for d in data:
                    p = PersonInfo.from_dict(d)
                    # Convert absolute legacy paths to relative paths
                    img = p.image_path
                    if os.path.isabs(img) and os.path.exists(img):
                        rel = os.path.relpath(img, base_dir)
                        p.image_path = rel.replace('\\', '/')
                    # Resolve relative paths for existence check
                    if not os.path.isabs(p.image_path):
                        abs_path = os.path.join(base_dir, p.image_path)
                        if not os.path.exists(p.image_path) and os.path.exists(abs_path):
                            p.image_path = abs_path
                    self.persons.append(p)
                print(f"[FaceDB] Loaded {len(self.persons)} persons")
            except Exception as e:
                print(f"[FaceDB] Load error: {e}")
                self._init_default()
        else:
            self._init_default()
    
    def _init_default(self):
        """Create default persons for demo."""
        base_dir = os.path.dirname(__file__)
        self.persons = [
            PersonInfo("001", "林秋萌", "admin",
                       os.path.join(base_dir, "faces", "林秋萌.jpg")),
            PersonInfo("002", "孙仲才", "user",
                       os.path.join(base_dir, "faces", "孙仲才.jpg")),
        ]
        self.save()
    
    def save(self):
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump([p.to_dict() for p in self.persons],
                         f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[FaceDB] Save error: {e}")
    
    def get_person(self, person_id: str) -> Optional[PersonInfo]:
        for p in self.persons:
            if p.person_id == person_id:
                return p
        return None
    
    def get_by_name(self, name: str) -> Optional[PersonInfo]:
        for p in self.persons:
            if p.name == name:
                return p
        return None
    
    def add_person(self, person: PersonInfo):
        # Generate a unique ID: max existing + 1, or "001" if empty
        existing_ids = [int(p.person_id) for p in self.persons
                        if p.person_id.isdigit()]
        next_id = max(existing_ids) + 1 if existing_ids else 1
        person.person_id = "{:03d}".format(next_id)
        self.persons.append(person)
        self.save()
    
    def remove_person(self, person_id: str):
        self.persons = [p for p in self.persons if p.person_id != person_id]
        self.save()
    

    def update_person(self, person_id: str, **kwargs):
        """Update person fields (name, role, allow_start, allow_end, image_path)."""
        for p in self.persons:
            if p.person_id == person_id:
                for key, value in kwargs.items():
                    if hasattr(p, key):
                        setattr(p, key, value)
                self.save()
                return True
        return False

    def get_all(self) -> List[PersonInfo]:
        return self.persons
    
    def get_names(self) -> List[str]:
        return [p.name for p in self.persons]
