const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("docsort", {
  call: (data) => ipcRenderer.invoke("request", data),
  progress: (fn) => {
    const listener = (_, value) => fn(value);
    ipcRenderer.on("progress", listener);
    return () => ipcRenderer.removeListener("progress", listener);
  },
});
