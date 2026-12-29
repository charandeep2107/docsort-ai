# DocSort AI third-party components

See THIRD_PARTY.txt for installed Python and npm package versions and collected licenses, including PDFium build notices. The inventory includes development-only dependencies. Preserve the original notice files and any Electron/Chromium notices in distributions. Review native libraries and target-specific licenses again before external release.

* [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) is distributed under Apache 2.0. The local copy was saved with Sentence Transformers. The optional model is downloaded during setup; its model card is available at the linked upstream model repository. No fine-tuning was performed.
* [English Tesseract fast data](https://github.com/tesseract-ocr/tessdata_fast) and the Tesseract engine use Apache 2.0. The trained data SHA-256 is 7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2. See Apache-2.0.txt.
* PDF text uses pypdf and rendering uses pypdfium2 with PDFium. The pypdfium2 wrapper is used under Apache 2.0. PDFium and its dependencies have separate notices.
* Ollama weights are not distributed. The operator chooses a locally available model and must check its license.
* Controlled benchmark examples and demo documents were written for this repository. No personal files or externally sourced corpus is included.
