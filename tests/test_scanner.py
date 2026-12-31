import os
import tempfile
import unittest

from dupescope.scanner import quarantine, scan


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, data):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def test_finds_exact_duplicates_across_dirs(self):
        a = self.write("a/photo.jpg", b"same-bytes" * 100)
        b = self.write("b/copy.jpg", b"same-bytes" * 100)
        self.write("c/unique.txt", b"unique")

        result = scan([self.root])

        self.assertEqual(len(result.groups), 1)
        self.assertEqual(sorted(result.groups[0].paths), sorted([a, b]))
        self.assertEqual(result.duplicate_files, 1)
        self.assertEqual(result.wasted_bytes, len(b"same-bytes" * 100))

    def test_same_size_different_content_not_flagged(self):
        self.write("x.bin", b"aaaaaaaa")
        self.write("y.bin", b"bbbbbbbb")
        self.assertEqual(scan([self.root]).groups, [])

    def test_empty_files_and_dirs_reported(self):
        self.write("empty.txt", b"")
        os.makedirs(os.path.join(self.root, "hollow"))
        result = scan([self.root])
        self.assertEqual(len(result.empty_files), 1)
        self.assertIn(os.path.join(self.root, "hollow"), result.empty_dirs)

    def test_min_size_and_extension_filter(self):
        self.write("small.jpg", b"dup")
        self.write("small2.jpg", b"dup")
        self.write("big.png", b"dup" * 10)
        self.write("big2.png", b"dup" * 10)
        result = scan([self.root], min_size=10, extensions={".png"})
        self.assertEqual(len(result.groups), 1)
        self.assertTrue(result.groups[0].paths[0].endswith(".png"))

    def test_hidden_skipped_unless_requested(self):
        self.write(".secret", b"hidden-dup")
        self.write("visible.txt", b"hidden-dup")
        self.assertEqual(scan([self.root]).groups, [])
        self.assertEqual(len(scan([self.root], include_hidden=True).groups), 1)

    def test_quarantine_keeps_original_and_never_overwrites(self):
        keep = self.write("a/same.txt", b"payload")
        dupe = self.write("b/same.txt", b"payload")
        dest = os.path.join(self.root, "quarantine")
        os.makedirs(dest)
        # Pre-existing file with the same name must not be overwritten.
        with open(os.path.join(dest, "same.txt"), "w") as fh:
            fh.write("old")

        result = scan([self.root])
        # The quarantine dir itself is empty-scanned; limit to our 2 files.
        groups = [g for g in result.groups if keep in g.paths]
        moved = quarantine(groups, dest)

        self.assertTrue(os.path.exists(keep))
        self.assertFalse(os.path.exists(dupe))
        self.assertEqual(len(moved), 1)
        with open(os.path.join(dest, "same.txt")) as fh:
            self.assertEqual(fh.read(), "old")

    def test_largest_list(self):
        self.write("big.bin", b"x" * 5000)
        self.write("small.bin", b"x" * 10)
        result = scan([self.root], top_n=1)
        self.assertEqual(result.largest[0][0], 5000)


if __name__ == "__main__":
    unittest.main()
