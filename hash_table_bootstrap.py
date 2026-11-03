#insert(), get(), key updates, and dynamic table doubling at 
# a load factor threshold of 0.75.

class HashTable:
    def __init__(self, size = 10):
        self.size = size
        self.table = [[] for _ in range(size)]

    def hash_function(self, key):
        return hash(key) % self.size
    
    def insert(self, key, value):
        index = self.hash_function(key)
        for i, (k, v) in enumerate(self.table[index]):
            if k == key:
                self.table[index][i] = (key, value)  # Update existing key
                return
        self.table[index].append((key, value))  # Insert new key-value pair
        if self.load_factor() > 0.75:
            self.resize()

    def get(self, key):
        index = self.hash_function(key)
        for k, v in self.table[index]:
            if k == key:
                return v
        return None  # Key not found
    
    def load_factor(self):
        num_elements = sum(len(bucket) for bucket in self.table)
        return num_elements / self.size