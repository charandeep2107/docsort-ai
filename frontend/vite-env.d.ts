/// <reference types="vite/client" />

interface DocsortApi {
  call<T = unknown>(
    request: Record<string, unknown>,
  ): Promise<T>;
  progress(
    callback: (progress: [string, number, number]) => void,
  ): () => void;
}

interface Window {
  docsort: DocsortApi;
}
