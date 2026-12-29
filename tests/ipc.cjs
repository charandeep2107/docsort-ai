const test = require("node:test"),
  assert = require("node:assert/strict"),
  validate = require("../desktop/validate.cjs");
test("requires native authorization", () => {
  assert.throws(() => validate({ action: "add", text: "/" }));
  assert.throws(() => validate({ action: "exec" }));
  assert.equal(validate({ action: "add" }).action, "add");
});
