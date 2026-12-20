import os
import struct
import tempfile
import unittest

from thesagra import DatabaseFile
from thesagra.storage.page import (
    HEADER,
    HEADER_SIZE,
    PAGE_KIND_DATA_CHAIN,
    PAGE_SIZE,
    PageError,
    decode_data_chain_payload,
    decode_page,
    encode_data_chain_payload,
    encode_page,
)


class DatabaseFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "test.tsg")

    def tearDown(self):
        self.directory.cleanup()

    def test_records_persist_after_reopen(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        records = [
            (1, "Ada", True, None),
            (2, "Linus", False, 3.25),
            (3, "Grace", True, b"\x00\xff"),
        ]
        db.write_records(page_id, records)

        reopened = DatabaseFile.open(self.path)
        self.assertEqual(reopened.read_records(page_id), [tuple(row) for row in records])

    def test_version_one_pages_remain_readable(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        db.write_records(page_id, [(1, "legacy")])

        with open(self.path, "r+b") as file:
            for legacy_page_id in (0, page_id):
                file.seek(legacy_page_id * PAGE_SIZE)
                page = file.read(PAGE_SIZE)
                magic, _, kind, stored_page_id, length, checksum = (
                    HEADER.unpack(page[:HEADER_SIZE])
                )
                legacy_header = HEADER.pack(
                    magic,
                    1,
                    kind,
                    stored_page_id,
                    length,
                    checksum,
                )
                file.seek(legacy_page_id * PAGE_SIZE)
                file.write(legacy_header + page[HEADER_SIZE:])

        reopened = DatabaseFile.open(self.path)
        self.assertEqual(reopened.read_records(page_id), [(1, "legacy")])

    def test_large_table_uses_chained_pages_and_reuses_them_after_shrink(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        records = [(index, "x" * 1000) for index in range(12)]

        db.write_records(page_id, records)
        allocated_page_count = db.page_count()
        self.assertGreater(allocated_page_count, 3)
        self.assertEqual(db.read_records(page_id), records)

        db.write_records(page_id, records[:2])
        self.assertEqual(db.page_count(), allocated_page_count)
        self.assertEqual(
            DatabaseFile.open(self.path).read_records(page_id),
            records[:2],
        )

    def test_data_chain_cycle_fails_safely(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        db.write_records(
            page_id,
            [(index, "x" * 1000) for index in range(12)],
        )
        _, payload = decode_page(db._read_page(page_id), page_id)
        _, data_payload = decode_data_chain_payload(payload)
        db._write_page(
            page_id,
            encode_page(
                page_id,
                PAGE_KIND_DATA_CHAIN,
                encode_data_chain_payload(page_id, data_payload),
            ),
        )

        with self.assertRaisesRegex(PageError, "cycle"):
            db.read_records(page_id)

    def test_empty_record_is_supported(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        db.write_records(page_id, [()])
        self.assertEqual(db.read_records(page_id), [()])

    def test_integer_range_is_checked_by_serialization(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        with self.assertRaises(struct.error):
            db.write_records(page_id, [(2 ** 63,)])

    def test_truncated_file_fails_safely(self):
        db = DatabaseFile.create(self.path)
        with open(self.path, "r+b") as file:
            file.truncate(PAGE_SIZE - 1)
        with self.assertRaises(PageError):
            DatabaseFile.open(self.path)

    def test_checksum_corruption_fails_safely(self):
        db = DatabaseFile.create(self.path)
        page_id = db.allocate_page()
        db.write_records(page_id, [(1, "Ada")])

        with open(self.path, "r+b") as file:
            file.seek(page_id * PAGE_SIZE + 24)
            file.write(b"\xff")

        reopened = DatabaseFile.open(self.path)
        with self.assertRaises(PageError):
            reopened.read_records(page_id)


if __name__ == "__main__":
    unittest.main()
