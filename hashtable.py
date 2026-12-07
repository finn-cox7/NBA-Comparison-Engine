# insert(), get(), key updates, and dynamic table doubling at
# a load factor threshold of 0.75.
# table_locate

_EMPTY = object()  # sentinel for empty slots

class HashTable:
    def __init__(self, capacity = 10):
        self._keys = [_EMPTY] * capacity
        self._vals = [None] * capacity
        self._size = 0  

    def hash_function(self, key):
        h = 5381
        for ch in key:
            h = (h * 33 + ord(ch)) % 2**64  # keep h in the range of a 64-bit integer
        return h

    def locate(self, key):
        cap = len(self._keys)
        i = self.hash_function(key) % cap
        while self._keys[i] is not _EMPTY and self._keys[i] != key:
            i = (i + 1) % cap
        return i

    def insert(self, key, value):
        i = self.locate(key)
        if self._keys[i] is _EMPTY:
            self._size += 1
        self._keys[i] = key
        self._vals[i] = value
        if self._size / len(self._keys) > 0.75:
            self._resize()

    def get(self, key):
        i = self.locate(key)
        if self._keys[i] is _EMPTY:
            raise KeyError(key)
        return self._vals[i]

    def _resize(self):
        old_keys, old_vals = self._keys, self._vals
        self._keys = [_EMPTY] * (2 * len(old_keys))
        self._vals = [None] * len(self._keys)
        self._size = 0
        for k, v in zip(old_keys, old_vals):
            if k is not _EMPTY:
                self.insert(k, v)