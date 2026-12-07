import io
import unittest
import unittest.mock

from hashtable import HashTable

class TestHashTable(unittest.TestCase):
    def setUp(self):
        self.table = HashTable()

    def test_insert_and_get(self):
        self.table.insert("key1", "value1")
        self.table.insert("key2", "value2")
        self.assertEqual(self.table.get("key1"), "value1")
        self.assertEqual(self.table.get("key2"), "value2")

    def test_missing_key_raises(self):
        with self.assertRaises(KeyError):
            self.table.get("missing_key")
    
    def test_overwrite_does_not_change(self):
        self.table.insert("key1", "value1")
        initial_size = self.table._size
        self.table.insert("key1", "new_value")
        self.assertEqual(self.table.get("key1"), "new_value")
        self.assertEqual(self.table._size, initial_size)  # Size should not change
    
    def test_resize(self):
        # Insert enough keys to trigger a resize
        for i in range(10):
            self.table.insert(f"key{i}", f"value{i}")
        self.assertGreater(len(self.table._keys), 10)  # Check that the table has resized
        # Check that all keys still return the correct values
        for i in range(10):
            self.assertEqual(self.table.get(f"key{i}"), f"value{i}")

    def test_hash_function_consistency(self):
        key = "consistent_key"
        hash1 = self.table.hash_function(key)
        hash2 = self.table.hash_function(key)
        self.assertEqual(hash1, hash2)  # Hash function should be consistent

    def test_hash_function_key_accuracy(self):
        key = "ab"
        self.assertEqual(self.table.hash_function(key), 5863208)  # Precomputed hash for "ab"
    