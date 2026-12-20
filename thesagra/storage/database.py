import os
from typing import Iterable

from .page import (
    MAGIC,
    PAGE_SIZE,
    HEADER_SIZE,
    PAGE_KIND_DATABASE,
    PAGE_KIND_DATA,
    PAGE_KIND_DATA_CHAIN,
    PageError,
    decode_data_payload,
    decode_data_chain_payload,
    decode_page,
    encode_data_payload,
    encode_data_payload_chunks,
    encode_data_chain_payload,
    encode_page,
)


class DatabaseFile:
    """A minimal persistent file containing fixed-size pages."""

    def __init__(self, path: str):
        self.path = os.fspath(path)

    @classmethod
    def create(cls, path: str):
        self = cls(path)
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "wb+") as file:
            file.write(encode_page(0, PAGE_KIND_DATABASE, MAGIC))
            file.write(encode_page(1, PAGE_KIND_DATA, b"\x00\x00\x00\x00"))
            file.flush()
            os.fsync(file.fileno())
        return self

    @classmethod
    def open(cls, path: str):
        self = cls(path)
        self._validate_file()
        return self

    def _validate_file(self):
        with open(self.path, "rb") as file:
            file.seek(0, os.SEEK_END)
            size = file.tell()
            if size < PAGE_SIZE:
                raise PageError("Database file is truncated")
            if size % PAGE_SIZE != 0:
                raise PageError("Database file size is not page-aligned")
            file.seek(0)
            first_page = file.read(PAGE_SIZE)

        kind, payload = decode_page(first_page, 0)
        if kind != PAGE_KIND_DATABASE:
            raise PageError("Page 0 is not a database header page")
        if payload != MAGIC:
            raise PageError("Invalid database header")

    def page_count(self) -> int:
        size = os.path.getsize(self.path)
        return size // PAGE_SIZE

    def allocate_page(self) -> int:
        page_id = self.page_count()
        with open(self.path, "rb+") as file:
            file.seek(page_id * PAGE_SIZE)
            file.write(encode_page(page_id, PAGE_KIND_DATA, b"\x00\x00\x00\x00"))
            file.truncate((page_id + 1) * PAGE_SIZE)
            file.flush()
            os.fsync(file.fileno())
        return page_id

    def write_records(self, page_id: int, records: Iterable[Iterable]):
        page_updates = self.prepare_record_pages(page_id, records)
        for target_page_id, page in page_updates.items():
            self._write_page(target_page_id, page)

    def read_records(self, page_id: int):
        page = self._read_page(page_id)
        kind, payload = decode_page(page, page_id)
        if kind == PAGE_KIND_DATA:
            return decode_data_payload(payload)
        if kind == PAGE_KIND_DATA_CHAIN:
            return self._read_data_chain(page_id)[1]
        raise PageError(f"Page {page_id} is not a data page")

    def prepare_record_pages(
        self,
        page_id: int,
        records: Iterable[Iterable],
    ) -> dict[int, bytes]:
        records = [tuple(record) for record in records]
        kind, _ = decode_page(self._read_page(page_id), page_id)
        if kind not in (PAGE_KIND_DATA, PAGE_KIND_DATA_CHAIN):
            raise PageError(f"Page {page_id} is not a data page")

        direct_payloads = encode_data_payload_chunks(
            records,
            PAGE_SIZE - HEADER_SIZE,
        )
        if kind == PAGE_KIND_DATA and len(direct_payloads) == 1:
            return {
                page_id: encode_page(
                    page_id,
                    PAGE_KIND_DATA,
                    direct_payloads[0],
                )
            }

        chain_capacity = PAGE_SIZE - HEADER_SIZE - 4
        try:
            payloads = encode_data_payload_chunks(records, chain_capacity)
        except ValueError:
            if kind == PAGE_KIND_DATA_CHAIN and len(direct_payloads) == 1:
                return {
                    page_id: encode_page(
                        page_id,
                        PAGE_KIND_DATA,
                        direct_payloads[0],
                    )
                }
            raise

        existing_page_ids = (
            self._read_data_chain(page_id)[0]
            if kind == PAGE_KIND_DATA_CHAIN
            else [page_id]
        )
        page_ids = list(existing_page_ids)
        while len(page_ids) < len(payloads):
            page_ids.append(self.allocate_page())

        empty_payload = encode_data_payload([])
        page_updates = {}
        for index, target_page_id in enumerate(page_ids):
            data_payload = (
                payloads[index]
                if index < len(payloads)
                else empty_payload
            )
            next_page_id = (
                page_ids[index + 1]
                if index + 1 < len(page_ids)
                else 0
            )
            page_updates[target_page_id] = encode_page(
                target_page_id,
                PAGE_KIND_DATA_CHAIN,
                encode_data_chain_payload(next_page_id, data_payload),
            )
        return page_updates

    def _read_data_chain(
        self,
        root_page_id: int,
    ) -> tuple[list[int], list[tuple]]:
        page_ids = []
        records = []
        visited = set()
        current_page_id = root_page_id
        while current_page_id:
            if current_page_id in visited:
                raise PageError("Data page chain contains a cycle")
            visited.add(current_page_id)
            kind, payload = decode_page(
                self._read_page(current_page_id),
                current_page_id,
            )
            if kind != PAGE_KIND_DATA_CHAIN:
                raise PageError(
                    f"Page {current_page_id} is not a chained data page"
                )
            next_page_id, data_payload = decode_data_chain_payload(payload)
            records.extend(decode_data_payload(data_payload))
            page_ids.append(current_page_id)
            current_page_id = next_page_id
        return page_ids, records

    def _read_page(self, page_id: int) -> bytes:
        if page_id < 0 or page_id >= self.page_count():
            raise PageError(f"Page {page_id} does not exist")
        with open(self.path, "rb") as file:
            file.seek(page_id * PAGE_SIZE)
            page = file.read(PAGE_SIZE)
        if len(page) != PAGE_SIZE:
            raise PageError(f"Page {page_id} is truncated")
        return page

    def _write_page(self, page_id: int, page: bytes):
        if page_id < 0:
            raise PageError("Page ID cannot be negative")
        if page_id * PAGE_SIZE > os.path.getsize(self.path):
            raise PageError(f"Page {page_id} has not been allocated")
        if page_id == 0:
            raise PageError("Page 0 is reserved")
        with open(self.path, "rb+") as file:
            file.seek(page_id * PAGE_SIZE)
            file.write(page)
            file.flush()
            os.fsync(file.fileno())
