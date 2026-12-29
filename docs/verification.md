# Verification report

Local run on 24 December 2026. Apple Silicon arm64, 10 logical CPUs, 16 GiB RAM, macOS 27.0, Python 3.12.16, Node 26.14.0, npm 11.21.3 and Electron 45.8.2. The build is approximately 1.2 GiB. Default profile started with zero grants. Temporary directories were used for every filesystem test.

| Check | Observed result |
|---|---|
| macOS setup | Passed with a temporary data directory. pip check found no broken dependencies. |
| Python | 31 passed in 12.76 s. One FastAPI test-client deprecation warning about httpx. |
| Frontend and IPC | Two Vitest tests and one Node validation test passed. |
| Production renderer | TypeScript and Vite build passed. Vite reported a large chunk and ignored Framer Motion module directives. |
| PyInstaller and Electron Builder | Built Apple Silicon app. Developer ID signing skipped because no certificate was available. |
| Packaged desktop | Passed Playwright workflow. The test supplied a native picker result for a temporary demo directory and accepted confirmation dialogs. |
| Launch script | Electron, renderer and Python child observed. Final independent native-window inspection timed out. Screenshots below came from the actual automated Electron workflow. |

![Research Lab](lab.png)

The packaged desktop test covered indexing ten files, dashboard chart rendering, content search, preview and move, history, verified undo, screen navigation, theme switching, running the five-model experiment, creating a saved rule and combining it with a year request. The final asserted destination was Studies/2026/IMG_1234.txt.

Python coverage includes office parsing, OCR on synthetic scans, PDF/image thumbnails, damaged and encrypted documents, duplicate and version hints, rule conflicts, assignment changes and drift, label clearing, persistence, FTS search, authentication, progress WebSocket, traversal and stale-file checks, collision handling, recovery, copy and undo, actual polling events, an accelerated schedule clock, and direct approved and unapproved automatic scan paths. A test double redirected copy undo into an isolated trash directory. Actual Finder/Recycle Bin restoration, cloud provider behavior, interactive privacy permissions, desktop shell actions, simultaneous malicious path replacement, disk exhaustion and Windows behavior have not been verified. Ollama was absent. The optional parser has not been tested with a live local model. No independent security review or large-library load test was performed.

## Controlled results

The fixed 22-item test split was evaluated once clean and once with a misleading resume.pdf prefix. See the [clean](../research/results/models.csv) and [stress](../research/stress/models.csv) tables for precision, recall, F1, latency and thresholds.

| Classifier | Validation macro F1 | Clean accuracy | Misleading accuracy |
|---|---:|---:|---:|
| Logistic regression | 1.000 | 22/22 | 17/22 |
| Multinomial Naive Bayes | 1.000 | 22/22 | 19/22 |
| Random forest | 0.870 | 21/22 | 11/22 |
| XGBoost | 0.798 | 15/22 | 7/22 |
| MiniLM with linear head | 1.000 | 22/22 | 15/22 |

The default tie break chose logistic regression before test scoring. MiniLM clean category-query MRR was 0.939. The clean run took 2.07 seconds and ended at 560 MB RSS. In the sudden-change simulation with seed 42 and 60 labels, the adaptive policy reached 90% destination accuracy with an 11-event detection delay. Latest-correction learning reached 95.8% with a 4-event delay. [All strategies](../research/results/drift.csv) use the same scenario labels. These measurements are limited to synthetic examples and support no general superiority claim.
