# Storage Format

The initial prototype uses 4096-byte fixed-size pages.

## Page layout

```text
20-byte header
payload
zero padding to 4096 bytes
```

The header is a big-endian structure:

```text
4-byte magic: "TSG1"
2-byte format version
2-byte page kind
4-byte page ID
4-byte payload length
4-byte CRC32 payload checksum
```

Page 0 is reserved for the database header. Page 1 stores the catalog. Data
pages and chained data pages use the remaining page IDs.

## Chained tables

Format version 2 adds page kind 3 for chained table data. A chain page stores a
32-bit next-page ID followed by the ordinary data-page record payload; a next
page ID of zero ends the chain. The catalog continues to reference the first
page, and records are read in page and row order. Every page checksum covers
its complete payload, including the chain pointer.

Tables that fit in a single page keep the original page kind and encoding.
Existing format-version-1 pages remain readable. Pages written by version 2
require a version-2 reader, so older THESAGRA builds must not open a database
after it has been written by a version-2 build.

## Record encoding

Each data page starts with a 32-bit record count. Records contain a 32-bit
value count followed by length-prefixed typed values.

Supported values:

- Null
- Boolean
- Signed 64-bit integer
- 64-bit float
- UTF-8 text
- Byte string

The format is versioned independently from the application protocol. See
[experimental release limits](experimental-release.md) before upgrading a
database shared with older THESAGRA processes.
