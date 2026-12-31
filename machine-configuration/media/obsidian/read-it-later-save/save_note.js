const fs = require("node:fs");
const path = require("node:path");
const Module = require("node:module");
const { JSDOM } = require("jsdom");
const moment = require("moment");
moment.suppressDeprecationWarnings = true;

const [pluginFile, vault] = process.argv.slice(2);
const notices = [];
const created = [];

const { window } = new JSDOM("<!doctype html><body></body>", { url: "https://localhost/" });
for (const name of ["DOMParser", "Node", "NodeFilter", "Element", "HTMLElement", "HTMLTemplateElement", "HTMLFormElement", "DocumentFragment", "NamedNodeMap", "XMLSerializer"])
  globalThis[name] = window[name];
globalThis.window = window;
globalThis.document = window.document;

async function requestUrl(options) {
  const { url, method, headers, body, contentType } = typeof options === "string" ? { url: options } : options;
  const response = await fetch(url, {
    method,
    body,
    headers: { ...(contentType && { "content-type": contentType }), ...headers },
    signal: AbortSignal.timeout(20000),
  });
  if (!response.ok) throw new Error(`Request failed, status ${response.status}`);
  const arrayBuffer = await response.arrayBuffer();
  const text = new TextDecoder().decode(arrayBuffer);
  return { status: response.status, headers: Object.fromEntries(response.headers), arrayBuffer, text, get json() { return JSON.parse(text); } };
}

class TFile { constructor(filePath) { this.path = filePath; } }
class TFolder extends TFile {}
class FileSystemAdapter {
  getFullPath = (filePath) => path.join(vault, filePath);
  exists = async (filePath) => fs.existsSync(path.join(vault, filePath));
}
class Component { constructor(app) { this.app = app; } }
class Plugin extends Component {
  commands = {};
  addRibbonIcon() {}
  addSettingTab() {}
  registerEvent() {}
  addCommand(command) { this.commands[command.id] = command; }
  loadData = async () => {
    const saved = path.join(path.dirname(pluginFile), "data.json");
    return fs.existsSync(saved) ? JSON.parse(fs.readFileSync(saved, "utf8")) : null;
  };
}
const find = (filePath) => {
  const found = fs.statSync(path.join(vault, filePath), { throwIfNoEntry: false });
  return found ? new (found.isDirectory() ? TFolder : TFile)(filePath) : null;
};
const write = (filePath, content) => {
  fs.writeFileSync(path.join(vault, filePath), content, { flag: "wx" });
  created.push(filePath);
  return new TFile(filePath);
};
const app = {
  vault: {
    adapter: new FileSystemAdapter(),
    getAbstractFileByPath: find,
    getFileByPath: find,
    create: async (filePath, content) => write(filePath, content),
    createBinary: async (filePath, content) => write(filePath, Buffer.from(content)),
    createFolder: async (folder) => fs.mkdirSync(path.join(vault, folder), { recursive: true }),
  },
  workspace: { on() {}, getLeaf: () => ({ openFile() {} }) },
};
const obsidian = {
  Plugin, TFile, TFolder, FileSystemAdapter, moment, requestUrl,
  request: async (options) => (await requestUrl(options)).text,
  CapacitorAdapter: class {}, PluginSettingTab: Component, Setting: class {}, Modal: Component,
  Notice: class { constructor(message) { notices.push(String(message)); } },
  Platform: { isDesktop: true, isDesktopApp: true, isMacOS: process.platform === "darwin", isLinux: process.platform === "linux" },
  addIcon() {},
  normalizePath: (filePath) => filePath.replace(/[\\/]+/g, "/").replace(/^\/|\/$/g, "").replace(/[\u00a0\u202f]/g, " ").normalize("NFC"),
};
const load = Module._load;
Module._load = (name, ...rest) => (name === "obsidian" ? obsidian : load(name, ...rest));

(async () => {
  const clipboard = fs.readFileSync(0, "utf8").trim();
  if (!clipboard) throw new Error("the clipboard has no text");
  const exported = require(path.resolve(pluginFile));
  const plugin = new (exported.default ?? exported)(app);
  await plugin.onload();
  await plugin.vaultRepository.saveNote(await plugin.noteService.makeNote(clipboard));
  if (!created.length) throw new Error(notices.join("; ") || "nothing was saved");
  console.log(created.join("\n"));
  process.exit(0);
})().catch((failure) => {
  console.error(failure.message);
  process.exit(1);
});
