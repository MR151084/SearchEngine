# SearchEngine — Lightweight Full-Text Search

A command-line full-text search engine implemented in Python. It recursively indexes a directory of text documents, builds a JSON inverted index, ranks matching files, and supports individual, Boolean, batch, and benchmark queries.

## Features

- Recursively index `.txt`, `.md`, and `.log` files.
- Build an inverted index containing per-document term frequency and the first line where each token appears.
- Tokenize English text and Persian-script text, with case normalization.
- Rank search results using a TF-IDF-style score with a query-term coordination factor.
- Support ordinary ranked queries and the Boolean operators `AND`, `OR`, and `NOT`.
- Display a matching document path, score, and a line-based snippet when available.
- Run a batch of queries from a text file and save JSON results.
- Benchmark query times and write aggregate performance statistics.

## Requirements

- Python 3.8 or newer is recommended.
- Python standard library only; no external packages are required.

## Project Data

The sample document collection is in `Codes/docs/`. The project also includes a sample query list at `Codes/sample_queries.txt` and a prebuilt index under `Codes/index_dir/`.

## Build the Index

Run commands from the `Codes` directory:

```bash
cd Codes
python3 search_engine.py index --docs docs --out index_dir
```

The index command creates or replaces these files in the output directory:

- `index.json` — token-to-document postings.
- `documents.json` — document-level token counts.
- `index_stats.json` — indexing statistics such as processed files, token counts, and build time.

Only `.txt`, `.md`, and `.log` files are included. Empty or unreadable files are skipped.

## Search

Run a normal ranked query:

```bash
python3 search_engine.py query --index index_dir --q "memory leak" --top 5
```

Run a Boolean query:

```bash
python3 search_engine.py query --index index_dir --q "memory AND leak" --top 5
python3 search_engine.py query --index index_dir --q "memory OR leak" --top 5
python3 search_engine.py query --index index_dir --q "memory NOT leak" --top 5
```

The `--top` option is optional and defaults to `10`. Boolean queries support one operator type per query; combining different Boolean operators in a single expression is not supported.

A query writes its structured output to `last_query_result.json` in the current working directory.

## Batch Search

Put one query on each line of a text file, then run:

```bash
python3 search_engine.py batch --index index_dir --queries sample_queries.txt --out batch_results.json --top 7
```

The output JSON contains each query's result list and a summary with average result count and execution time.

## Benchmark

```bash
python3 search_engine.py benchmark --index index_dir --queries sample_queries.txt --top 7
```

The benchmark command reports index build time and query timing statistics, and writes `benchmark.json` in the current working directory.

## Project Structure

```text
.
├── Codes/
│   ├── search_engine.py
│   ├── docs/             # Sample searchable text collection
│   ├── index_dir/        # Prebuilt JSON index and statistics
│   ├── sample_queries.txt
│   ├── batch_results.json
│   ├── benchmark.json
│   └── run_commands.txt  # Command examples
└── README.md
```

## Ranking Notes

The scoring function combines a logarithmic term-frequency weight with inverse document frequency, then adjusts a document's score according to how many distinct query terms it matches. This is lexical retrieval rather than semantic or embedding-based search; the result ranking is based on tokens present in the indexed files.
