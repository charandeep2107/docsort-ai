import React from "react";
import { expect, test } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { Icon, Empty, size, leaf } from "../frontend/components";
test("renders empty states and file icons", () => {
  expect(renderToStaticMarkup(<Empty>Choose folder</Empty>)).toContain(
    "Choose folder",
  );
  expect(renderToStaticMarkup(<Icon path="file.pdf" />)).toContain("svg");
});
test("formats file metadata", () => {
  expect(size(2048)).toBe("2.0 KB");
  expect(leaf("C:\\test\\file.txt")).toBe("file.txt");
});
