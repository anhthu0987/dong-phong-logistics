"""Durable device-side outbox. Delete only after server acknowledgement."""
import json
import sqlite3


class Outbox:
    def __init__(self, path, target):
        self.db = sqlite3.connect(str(path))
        self.target = target
        self.db.execute('CREATE TABLE IF NOT EXISTS points (target TEXT, event TEXT, recorded TEXT, payload TEXT, PRIMARY KEY(target,event))')
        self.db.commit()

    def add(self, point):
        if self.count() >= 100000:
            raise RuntimeError('Bộ đệm GPS đã đầy; dữ liệu cũ được giữ nguyên.')
        self.db.execute('INSERT INTO points VALUES (?,?,?,?)',
                        (self.target, point['source_event_id'], point['recorded_at'], json.dumps(point)))
        self.db.commit()

    def pending(self, limit=500):
        rows = self.db.execute('SELECT payload FROM points WHERE target=? ORDER BY recorded DESC, rowid DESC LIMIT ?', (self.target, limit))
        return [json.loads(row[0]) for row in rows]

    def ack(self, event):
        self.db.execute('DELETE FROM points WHERE target=? AND event=?', (self.target, event))
        self.db.commit()

    def count(self):
        return self.db.execute('SELECT count(*) FROM points WHERE target=?', (self.target,)).fetchone()[0]

    def close(self):
        self.db.close()
