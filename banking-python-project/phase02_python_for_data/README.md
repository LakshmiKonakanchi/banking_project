# Phase 2 — Python for Data (files, JSON/CSV/Excel/Parquet, stdlib)

## Concept
Before pandas, a senior engineer must be fluent with the standard library for I/O:
`pathlib`, `csv`, `json`, `re`, `zipfile`, and format-specific readers (`openpyxl` for
Excel, `pyarrow` for Parquet). Knowing what a library does *underneath* pandas is a
recurring interview differentiator.

## Banking use case
The bank receives daily extracts from three legacy systems in three different formats:
a CSV of ATM withdrawals, a JSON feed of digital-banking login events, and an Excel
workbook of manual branch adjustments. You must read all three, normalize schemas, and
write a single consolidated Parquet file for downstream ETL (Phase 5).

## Python implementation
See `solution/multi_format_loader.py`:
- `pathlib.Path.glob()` to discover daily files without hardcoding paths
- `csv.DictReader` vs `pandas.read_csv` — implement the loader with stdlib first
- `json.load` on nested login-event JSON with defensive `.get()` access
- `openpyxl` to read a workbook with multiple sheets (one per branch)
- `pyarrow.parquet` to write the consolidated dataset with an explicit schema

## Exercises
1. Write `discover_files(data_dir: Path, pattern: str) -> list[Path]` using `glob`.
2. Parse the nested JSON login events into flat dicts (one level of nesting to unwrap).
3. Read every sheet of the Excel workbook and tag each row with its source `branch_name`.
4. Write a function that infers each column's dtype from a CSV without loading it fully
   (sample first 100 rows) — explain why this matters for huge files.
5. Convert the consolidated dataset to Parquet with explicit `pyarrow` schema/types.

## Challenges (senior-level stretch)
- Handle a corrupted/half-written JSON file (simulate truncation) without crashing the
  whole batch — quarantine bad files, log, and continue.
- Support both `.xlsx` and legacy `.xls` inputs, abstracting the difference behind one
  interface (a small Strategy-pattern reader).
- Benchmark CSV vs JSON vs Parquet read time and file size at 1M+ rows; explain results.

## Testing
`pytest phase02_python_for_data -v` — covers file discovery, malformed-JSON handling,
Excel multi-sheet parsing, and Parquet round-trip (write then read, assert equality).

## Senior-level interview questions
1. **Why is Parquet preferred over CSV for large analytical datasets?** — columnar
   storage (read only needed columns), compression, embedded schema/types, faster
   analytical scans; CSV is row-based, untyped, and slow to parse repeatedly.
2. **How do you handle a file that's too large to fit in memory?** — stream/chunk it
   (`csv.reader` line-by-line, `pd.read_csv(chunksize=...)`, or Parquet row-groups).
3. **What's the risk of `json.load` on untrusted input, and how do you defend against
   missing keys?** — no schema guarantee; use `.get(key, default)` or validate with
   pydantic immediately after parsing rather than trusting nested access.
4. **`pathlib` vs `os.path` — why does it matter for cross-platform code?** — `pathlib`
   is object-oriented, composes paths safely across OSes, and reads more clearly.
5. **How would you design a directory-watcher that only processes new files exactly
   once?** — track a manifest (processed filenames + hash or mtime) in a small state
   store (or a Postgres table), skip files already in the manifest, atomic rename after
   processing to avoid partial-read races.
