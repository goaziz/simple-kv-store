import os
import csv
import tempfile

DATA_FILE = "data.csv"


class KVStore:
    def __init__(self, filename=DATA_FILE):
        self.filename = filename
        self.index = {}  # key -> file_offset
        self.load()

    def load(self):
        """Rebuild index by scanning CSV file line by line with offsets."""
        self.index.clear()
        if not os.path.exists(self.filename):
            return

        with open(self.filename, "r", encoding="utf-8", newline="") as f:
            while True:
                offset = f.tell()  # position of this line
                line = f.readline()
                if not line:
                    break
                row = next(csv.reader([line]))
                key, value = row
                if value == "__DEL__":
                    self.index.pop(key, None)
                else:
                    self.index[key] = offset

    def set(self, key, value):
        with open(self.filename, "a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            offset = f.tell()
            writer.writerow([key, value])
        self.index[key] = offset

    def get(self, key):
        if key not in self.index:
            return None
        offset = self.index[key]
        with open(self.filename, "r", encoding="utf-8", newline="") as f:
            f.seek(offset)
            reader = csv.reader(f)
            row = next(reader)
            _, value = row
            return None if value == "__DEL__" else value

    def delete(self, key):
        if key in self.index:
            with open(self.filename, "a", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([key, "__DEL__"])
            self.index.pop(key, None)

    def keys(self):
        return list(self.index.keys())

    def compact(self):
        """Rewrite only latest key-values into a fresh CSV file."""
        if not os.path.exists(self.filename):
            return

        temp_fd, temp_path = tempfile.mkstemp()
        with os.fdopen(temp_fd, "w", encoding="utf-8", newline="") as newf:
            writer = csv.writer(newf)
            for key in self.index:
                value = self.get(key)
                if value is not None:
                    writer.writerow([key, value])

        os.replace(temp_path, self.filename)
        self.load()


# db = CsvKV()
# db.set("user:1", "Eshmat Toshmatov")
# db.set("user:2", "Toshmat Eshmatov")
# db.set("user:3", "Jon Doe")
# print(db.get("user:1"))
# # db.delete("key")
# print(db.get("key"))
# db.compact()
# print(db.index)
# print(db.keys())
