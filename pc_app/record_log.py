import csv
import os
import datetime
from typing import List, Dict


class PassRecord:
    """A single access control pass record."""
    
    def __init__(self, timestamp: str, person_name: str,
                 person_id: str = "", temperature: float = 0.0,
                 result: str = "pass", detail: str = ""):
        self.timestamp = timestamp       # "YYYY-MM-DD HH:MM:SS"
        self.person_name = person_name
        self.person_id = person_id
        self.temperature = temperature
        self.result = result             # "pass", "temp_reject", "face_reject"
        self.detail = detail
    
    def result_text(self) -> str:
        return {"pass": "✅ 通过",
                "temp_reject": "⚠️ 体温异常",
                "face_reject": "❌ 人脸不匹配"}.get(self.result, self.result)
    
    def to_dict(self) -> Dict:
        return {
            'timestamp': self.timestamp,
            'person_name': self.person_name,
            'person_id': self.person_id,
            'temperature': round(self.temperature, 1),
            'result': self.result,
            'detail': self.detail,
        }


class RecordLog:
    """Manages pass records with CSV persistence."""
    
    DEFAULT_PATH = os.path.join(os.path.dirname(__file__), 'pass_records.csv')
    
    def __init__(self, filepath: str = None, max_records: int = 1000):
        self.filepath = filepath or self.DEFAULT_PATH
        self.max_records = max_records
        self.records: List[PassRecord] = []
        self.load()
    
    def load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    self.records = [
                        PassRecord(
                            timestamp=r['timestamp'],
                            person_name=r['person_name'],
                            person_id=r.get('person_id', ''),
                            temperature=float(r.get('temperature', 0)),
                            result=r.get('result', 'pass'),
                            detail=r.get('detail', ''),
                        )
                        for r in reader
                    ]
            except Exception as e:
                print(f"[Record] Load error: {e}")
                self.records = []
    
    def save(self):
        try:
            os.makedirs(os.path.dirname(self.filepath) or '.', exist_ok=True)
            with open(self.filepath, 'w', encoding='utf-8', newline='') as f:
                fieldnames = ['timestamp', 'person_name', 'person_id',
                              'temperature', 'result', 'detail']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for r in self.records:
                    writer.writerow(r.to_dict())
        except Exception as e:
            print(f"[Record] Save error: {e}")
    
    def add(self, person_name: str, person_id: str = "",
            temperature: float = 0.0, result: str = "pass",
            detail: str = "") -> PassRecord:
        """Add a new pass record."""
        record = PassRecord(
            timestamp=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            person_name=person_name,
            person_id=person_id,
            temperature=temperature,
            result=result,
            detail=detail,
        )
        self.records.insert(0, record)
        if len(self.records) > self.max_records:
            self.records = self.records[:self.max_records]
        self.save()
        return record
    
    def get_all(self) -> List[PassRecord]:
        return self.records
    
    def get_recent(self, n: int = 20) -> List[PassRecord]:
        return self.records[:n]
    
    def clear(self):
        self.records = []
        self.save()
    
    def export_csv(self, filepath: str = None):
        """Export records to a separate CSV file."""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = filepath or os.path.join(base_dir, f"pass_records_{datetime.date.today()}.csv")
        try:
            with open(path, 'w', encoding='utf-8-sig', newline='') as f:
                fieldnames = ['timestamp', 'person_name', 'person_id',
                              'temperature', 'result', 'detail']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for r in self.records:
                    writer.writerow(r.to_dict())
            return path
        except Exception as e:
            print(f"[Record] Export error: {e}")
            return None
