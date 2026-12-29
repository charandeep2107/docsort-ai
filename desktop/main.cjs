const {
  app,
  BrowserWindow,
  dialog,
  shell,
  ipcMain,
  session,
} = require("electron");
const path = require("node:path"),
  { spawn } = require("node:child_process"),
  { randomBytes } = require("node:crypto"),
  { pathToFileURL } = require("node:url"),
  validate = require("./validate.cjs");
const root = path.join(__dirname, ".."),
  entry = pathToFileURL(path.join(root, "frontend/dist/index.html")).href;
const token = randomBytes(32).toString("hex"),
  headers = {
    authorization: "Bearer " + token,
    "content-type": "application/json",
  };
let win,
  child,
  base,
  ws,
  closing = false;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function call(data) {
  let res = await fetch(base + "/api", {
    method: "POST",
    headers,
    body: JSON.stringify(data),
  });
  let json = await res.json();
  if (!res.ok)
    throw Error(
      typeof json.detail === "string" ? json.detail : "Check input values",
    );
  return json;
}
async function launch() {
  const packaged = app.isPackaged,
    windows = process.platform === "win32";
  const exe = packaged
    ? path.join(
        process.resourcesPath,
        "server",
        "docsort-server" + (windows ? ".exe" : ""),
      )
    : path.join(root, ".venv", windows ? "Scripts/python.exe" : "bin/python");
  const home = packaged
    ? app.getPath("userData")
    : process.env.DOCSORT_HOME || app.getPath("userData");
  child = spawn(
    exe,
    [...(packaged ? [] : [path.join(root, "server.py")]), home],
    {
      env: {
        ...process.env,
        DOCSORT_RESOURCES: path.join(
          packaged ? process.resourcesPath : root,
          "resources",
        ),
        PATH:
          process.env.PATH +
          (windows ? "" : ":/opt/homebrew/bin:/usr/local/bin"),
      },
      stdio: ["pipe", "pipe", "ignore"],
      windowsHide: true,
    },
  );
  let failed = false;
  child.on("error", () => (failed = true));
  child.on("exit", () => {
    failed = true;
    if (win && !closing) {
      dialog.showErrorBox(
        "DocSort AI",
        "Backend stopped. Relaunch to recover the journal.",
      );
      app.quit();
    }
  });
  child.stdin.on("error", () => {});
  child.stdin.write(token + "\n");
  child.stdout.on("data", (buf) => {
    let port = String(buf).match(/PORT (\d+)/);
    if (port) base = "http://127.0.0.1:" + port[1];
  });
  for (let i = 0; i < 1500 && !failed; i++) {
    if (
      base &&
      (await fetch(base + "/health", { headers })
        .then((r) => r.ok)
        .catch(() => false))
    )
      break;
    await sleep(100);
  }
  if (failed || !base || !(await fetch(base + "/health", { headers })).ok)
    throw Error("Backend failed to start. Check setup and the local database.");
  session.defaultSession.setPermissionRequestHandler((w, p, cb) => cb(false));
  win = new BrowserWindow({
    width: 1380,
    height: 900,
    minWidth: 920,
    minHeight: 660,
    title: "DocSort AI",
    backgroundColor: "#f6f7fb",
    webPreferences: {
      preload: path.join(__dirname, "preload.cjs"),
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
    },
  });
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (e) => e.preventDefault());
  ipcMain.handle("request", async (event, data) => {
    if (event.sender !== win.webContents || event.senderFrame.url !== entry)
      throw Error("Untrusted sender");
    validate(data);
    if (data.action === "add") {
      let choice = await dialog.showOpenDialog(win, {
        properties: ["openDirectory"],
      });
      if (choice.canceled) return { cancelled: true };
      data.text = choice.filePaths[0];
    }
    const result = await call(data);
    if (data.action === "reveal") shell.showItemInFolder(result.path);
    if (["open", "export"].includes(data.action)) {
      if (
        data.action === "open" &&
        !/^\.(pdf|txt|docx|pptx|xlsx|csv|md|jpg|jpeg|png|webp|tiff?|bmp)$/i.test(
          path.extname(result.path),
        )
      )
        throw Error("Use Reveal for this file type");
      const err = await shell.openPath(result.path);
      if (err) throw Error(err);
    }
    return result;
  });
  await win.loadURL(entry);
  const WebSocket = require("ws");
  ws = new WebSocket(base.replace("http", "ws") + "/progress", { headers });
  ws.on("message", (v) => {
    if (!win.isDestroyed())
      win.webContents.send("progress", JSON.parse(String(v)));
  });
  ws.on("error", () => {});
}
if (!app.requestSingleInstanceLock()) app.quit();
else
  app
    .whenReady()
    .then(launch)
    .catch((err) => {
      dialog.showErrorBox("DocSort AI", err.message);
      app.quit();
    });
app.on("window-all-closed", () => app.quit());
app.on("before-quit", (e) => {
  if (closing || !child || child.exitCode !== null) return;
  closing = true;
  e.preventDefault();
  ws?.close();
  child.stdin.end();
  child.once("exit", () => app.quit());
  setTimeout(() => {
    child.kill();
    app.quit();
  }, 15000).unref();
});
