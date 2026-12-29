# Architecture and recovery

```mermaid
flowchart LR
  UI[React renderer] -->|allowlisted IPC| P[Sandboxed preload]
  P --> E[Electron main]
  E -->|native dialog| OS[Folder grant]
  E -->|Bearer HTTP on loopback| A[FastAPI]
  A -->|WebSocket progress| E
  A --> L[Serialized library service]
  W[Watchdog polling] --> L
  L --> X[Extractors and OCR]
  X --> M[Classification and embeddings]
  L --> J[Journal and safe file operations]
  J --> F[Authorized tree]
  M --> DB[(SQLite and FTS5)]
  J --> DB
  L --> D[Category-specific feedback and drift]
  D --> DB
  L --> R[Isolated synthetic benchmark inputs]
```

Each OS account gets an Electron userData directory and one profile per database. A separate DOCSORT_HOME in development selects a separate database. Session secrets are random, delivered over the child's stdin, and kept out of the renderer. The child binds an ephemeral IPv4 loopback socket. Electron waits for an authenticated health response before creating the window. Closing the last window ends stdin and requests graceful server shutdown. IPC checks the sender and action. Pydantic rejects unknown fields. Navigation, child windows and renderer Node access are disabled. The optional Ollama call only receives typed instructions and a schema, never extracted content. Use a locally installed model with network access disabled if required.

## Persistence

```mermaid
erDiagram
 profiles ||--o{ folders : authorizes
 folders ||--o{ files : indexes
 files ||--o| document_metadata : describes
 files ||--o| classifications : predicts
 files ||--o| semantic_index : tracks
 files ||--o| search : rowid
 profiles ||--o{ categories : defines
 profiles ||--o{ rules : directs
 profiles ||--o{ preferences : confirms
 profiles ||--o{ feedback : observes
 profiles ||--o{ drift : reviews
 profiles ||--o{ operations : journals
 profiles ||--o{ settings : configures
 profiles ||--o{ model_versions : evaluates
 profiles ||--o{ experiments : runs
 profiles ||--o{ duplicate_groups : snapshots
```

The SQLAlchemy definitions live in backend/database/store.py. The connection enforces foreign keys and runs quick_check. Forward migrations in migrations.py use SQLite user_version and Alembic Operations. Version 1 adds FTS5. Version 2 links derived records to files and indexes them. FTS rowid uses the file ID. Files have a unique folder/path and indexed hash and category. The JSON payload contains bounded text, derived metadata, normalized vectors and model output. Search builds a FAISS inner-product index on demand from persisted vectors. NumPy handles unavailable FAISS. Character TF-IDF handles missing embeddings. Profile event tables store indexed names with typed service-specific JSON payloads so historical paths survive rescans. Preferences use folder ID plus category. Correction labels use SHA-256. A snapshot stores duplicate member IDs, recomputed after scans.

## Safety and limitations

* Folder grants record canonical path and device/inode. Overlapping grants, roots, application data, link components, junctions, traversal, alternate streams and reserved Windows names are rejected. Hidden entries, application bundles and configured exclusions are skipped. Check privacy permissions in System Settings if access fails. No full disk access is required.
* A plan token expires after 30 minutes and identifies the source, hash, nanosecond timestamp, grant and action. Names and parent components are validated again during execution. Copies use exclusive creation. Same-filesystem moves use exclusive hard-link creation, verification, then removal of the original name. Cross-volume moves and filesystems without hard links can fail safely. Unusual cloud providers may report stale metadata. Concurrent hostile directory swaps are outside the tested threat model. Keep backups and avoid changing the tree during a batch.
* Intent is committed before mutation. Each item commits independently. An interrupted move with only a matching destination is recovered as done on launch. Ambiguous failures are marked inspect. Compare both paths and rescan before proceeding. A partial copy or an extra hard link can remain. Undo checks the destination hash and timestamp and refuses an occupied original path. Copy undo and confirmed cleanup use the OS Trash. Restore these manually from Trash. Created directories remain.
* Watchdog polls included paths while open, debounces events and compares size and timestamp over a one-second interval. Paused writers can appear stable. Automatic mode requires a newly observed arrival, an opted-in rule, validation-qualified confidence, no issue, no name conflict and no pending drift. Scheduled mode queues reviews. Disabled or closed applications perform no background work.
* Content extraction is bounded at 64 MiB input, 128 MiB expanded Office archives, 50,000 indexed characters, 30 PDF pages with OCR on the first eight, and five worksheets with 200 rows by 30 columns. Images process the first frame. Parsers run in the service process. This is not a hostile-file sandbox. Near-duplicate comparison is pairwise and best for small libraries. Similarity hints never authorize deletion.
* Data is local plaintext. Use OS disk encryption and restrict the account. Clear index removes active content records. Clear feedback forgets decisions and preferences. Neither erases backups, SQLite free pages or the operation journal. For suspected corruption quit, preserve the entire userData directory, then restore a known good backup. Do not overwrite the only copy. Rescan after an interrupted operation or an external change.
