const { spawn } = require("node:child_process");
delete process.env.ELECTRON_RUN_AS_NODE;
const proc = spawn(require("electron"), ["."], { stdio: "inherit" });
proc.on("exit", (code) => process.exit(code ?? 1));
