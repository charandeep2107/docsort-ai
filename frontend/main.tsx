import React, { useState as use, useEffect, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  FolderOpen,
  Sparkles,
  Copy,
  Search,
  BrainCircuit,
  History,
  FlaskConical,
  Settings,
  Sun,
  Moon,
  Plus,
  RefreshCw,
  FolderPlus,
  ArrowRight,
  Files,
  Clock3,
  FolderCheck,
  HardDrive,
  ShieldCheck,
  ChevronRight,
  Grid2X2,
  List,
  X,
  ExternalLink,
  Trash2,
  Undo2,
  Check,
  ArrowUpRight,
  Folder,
  FileSearch,
  ChartPie,
  Activity,
  Layers3,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
} from "recharts";
import { Icon, Empty, size, leaf, HeroArt } from "./components";
import "./style.css";

type FileRecord = {
  id: number;
  folder: number;
  path: string;
  category: string;
  size: number;
  mtime: number;
  keywords: string[];
  title: string;
  sha?: string;
  language?: string;
  dates?: string[];
  model?: string;
  score?: number;
  thumbnail?: string;
  issue?: string;
  text?: string;
};
type FolderRecord = { id: number; path: string };
type HistoryRecord = {
  id: number;
  folder: number;
  name: string;
  src: string;
  dst: string;
  undo: boolean;
  status: string;
  time: number;
};
type DuplicateGroup = { kind: string; ids: number[]; saving: number };
type FeedbackRecord = {
  id: number;
  automatic: boolean;
  rejected: boolean;
  dst: string;
  proposed: string;
  predicted: string;
  category: string;
  src: string;
  time: number;
};
type DriftRecord = {
  id: number;
  name: string;
  status: string;
  previous: string;
  dst: string;
};
type RuleRecord = {
  id: number;
  folder: number;
  name: string;
  dst: string;
  auto: boolean;
};
type PreferenceRecord = { id: number; name: string; dst: string };
type Settings = {
  mode: string;
  ocr: boolean;
  exclude?: string;
  extensions?: string;
  model?: string;
  ollama?: string;
  minutes?: number;
  budget?: number;
  [key: string]: string | number | boolean | undefined;
};
type ExperimentModel = {
  model: string;
  validation: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  ms: number;
};
type Experiment = {
  seed: number;
  budget: number;
  misleading: boolean;
  retrieval: number;
  mrr: number;
  seconds: number;
  rssMB: number;
  models: ExperimentModel[];
  risk: { model: string; coverage: number; risk: number }[];
  matrices: Record<string, number[][]>;
  labels: string[];
  drift: {
    scenario: string;
    strategy: string;
    accuracy: number;
    wrongAuto: number;
    intervention: number;
    falseChanges: number;
    delay?: number;
    recovery?: number;
  }[];
};
type State = {
  files: FileRecord[];
  folders: FolderRecord[];
  history: HistoryRecord[];
  groups: DuplicateGroup[];
  categories: string[];
  feedback: FeedbackRecord[];
  drift: DriftRecord[];
  rules: RuleRecord[];
  preferences: PreferenceRecord[];
  experiment?: Experiment;
  settings: Settings;
  notice?: string;
  semantic: boolean;
  ocr: boolean;
};
type PlanRow = {
  token: string;
  src: string;
  category: string;
  dst: string;
  level: string;
  score: number;
  conflict: boolean;
  selected: boolean;
  reason: string;
  options: string[];
};
type SearchResult = { id: number; reason: string; snippet: string };
type ApiResponse = {
  folder?: number;
  errors?: string[];
  cancelled?: boolean;
  duplicates?: boolean;
  find?: string;
  rows?: PlanRow[];
  results?: SearchResult[];
  [key: string]: unknown;
};

const api = window.docsort;
const tabs = [
  "Dashboard",
  "File Explorer",
  "AI Organizer",
  "Duplicate Manager",
  "Smart Search",
  "Preference Learning",
  "Activity History",
  "Research Lab",
  "Settings",
];
const icons = [
  LayoutDashboard,
  FolderOpen,
  Sparkles,
  Copy,
  Search,
  BrainCircuit,
  History,
  FlaskConical,
  Settings,
];
const colors = [
  "#6854ec",
  "#37b7a5",
  "#ffae57",
  "#5794f6",
  "#ea779b",
  "#ab87f2",
  "#64b7d9",
];
const date = (n: number) => new Date(n * 1000).toLocaleString();
const pct = (v: number) => Math.round(v * 100) + "%";
function Button({ icon: I, label, ...props }: any) {
  return (
    <button aria-label={label} title={label} {...props}>
      <I size={17} />
    </button>
  );
}
function choices(items: string[]) {
  return items.map((x) => <option key={x}>{x}</option>);
}
function field(label: ReactNode, content: ReactNode) {
  return (
    <label className="field">
      {label}
      {content}
    </label>
  );
}
function App() {
  const [s, set] = use<State | null>(null),
    [page, go] = use(0),
    [fid, select] = use(0),
    [dark, theme] = use(localStorage.theme === "dark"),
    [message, say] = use(""),
    [busy, wait] = use(false),
    [progress, update] = use(["", 0]),
    [focus, peek] = use<
      | (FileRecord &
          Partial<{
            sha: string;
            language: string;
            dates: string[];
            model: string;
            score: number;
            thumbnail: string;
            issue: string;
            text: string;
          }>)
      | null
    >(null),
    [filter, filterBy] = use(""),
    [cat, category] = use(""),
    [order, sortBy] = use("Name"),
    [grid, toggle] = use(false),
    [dir, enter] = use(""),
    [query, ask] = use(""),
    [results, show] = use<SearchResult[] | null>(null),
    [plan, preview] = use<PlanRow[] | null>(null),
    [inst, write] = use(""),
    [sort, sortPlan] = use("Category"),
    [operation, operate] = use("move"),
    [rename, renaming] = use(false),
    [settings, edit] = use<Settings>({
      mode: "Manual",
      ocr: false,
    }),
    [rule, draft] = use<any>({}),
    [custom, name] = use(""),
    [budget, allocate] = use(60),
    [seed, randomize] = use(42),
    [mislead, misleading] = use(false),
    [scenario, simulate] = use("Sudden"),
    [matrix, choose] = use(""),
    [groupQuery, groupFilter] = use("");
  async function load() {
    const data = await api.call<State>({ action: "state" });
    set(data);
    edit(data.settings);
    select((x) =>
      data.folders.some((f) => f.id === x) ? x : data.folders[0]?.id || 0,
    );
  }
  useEffect(() => {
    load().catch((e) => say(e instanceof Error ? e.message : String(e)));
    let rev = 0;
    return api.progress(([a, b, c]: [string, number, number]) => {
      update([a, b]);
      if (c !== rev) {
        rev = c;
        load();
      }
    });
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => say(""), 7000);
      return () => clearTimeout(timer);
    }
  }, [message]);
  async function run(
    action: string,
    data: Record<string, unknown> = {},
    done?: (r: ApiResponse) => void,
  ) {
    if (busy) return;
    wait(true);
    say("");
    try {
      const r = await api.call<ApiResponse>(
        action === "add" ? { action } : { action, folder: fid, ...data },
      );
      if (r.cancelled) return;
      if (
        !["inspect", "search", "open", "reveal", "preview", "export"].includes(
          action,
        )
      ) {
        await load();
        show(null);
        preview(null);
        say(
          r.errors?.length
            ? r.errors.join(" • ")
            : action === "apply"
              ? "Plan recorded"
              : action === "add" || action === "scan"
                ? "Index updated"
                : "Changes saved",
        );
      }
      done?.(r);
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e);
      say(message.split("Error: ").pop() || "Something went wrong");
    } finally {
      wait(false);
    }
  }
  if (!s)
    return <div className="empty">{message || "Opening local library…"}</div>;
  const state = s;
  let files = state.files,
    folders = state.folders,
    folder = folders.find((f) => f.id === fid),
    byId = (id: number) => files.find((a) => a.id === id),
    root = (id: number) =>
      folders.find((a) => a.id === id)?.path || "Access revoked";
  let scoped = files.filter((a) => a.folder === fid),
    review = files.filter(
      (a) =>
        !a.path.startsWith("Organized/") &&
        !state.history.some(
          (h) =>
            !h.undo &&
            h.folder === a.folder &&
            h.dst === a.path &&
            h.status === "done",
        ),
    ),
    organized = files.length - review.length;
  const add = (
    <button
      className="primary"
      onClick={() =>
        run("add", {}, (r) => {
          select(r.folder ?? 0);
          enter("");
        })
      }
    >
      <FolderPlus />
      Add folder
    </button>
  );
  const picker = (
    <select
      aria-label="Active folder"
      value={fid}
      onChange={(e) => {
        select(+e.target.value);
        preview(null);
        enter("");
        show(null);
        draft({});
      }}
    >
      {folders.map((f) => (
        <option value={f.id} key={f.id}>
          {f.path}
          {page === 2
            ? " (" +
              review.filter((file) => file.folder === f.id).length +
              " awaiting review)"
            : ""}
        </option>
      ))}
    </select>
  );
  const scan = (
    <Button
      label="Rescan folder"
      icon={RefreshCw}
      onClick={() => run("scan")}
    />
  );
  const tools = (
    <div className="row">
      {fid > 0 && (
        <>
          {picker}
          {scan}
        </>
      )}
      {add}
    </div>
  );
  function open(a: FileRecord) {
    run("inspect", { id: a.id }, (r) => peek({ ...a, ...r }));
  }
  function location(a: FileRecord) {
    return root(a.folder) + "/" + a.path;
  }
  function navigate(i: number) {
    go(i);
    peek(null);
    groupFilter("");
    document.querySelector("main")?.scrollTo(0, 0);
  }
  const history = (list: HistoryRecord[]) =>
    list.length ? (
      list.map((h) => (
        <div className="line" key={h.id}>
          <Icon path={h.src} />
          <div className="grow">
            <strong>
              {h.undo ? "Undo" : h.name} · {leaf(h.src)}
            </strong>
            <small>
              {page === 6 ? root(h.folder) + "/" : ""}
              {h.src} → {h.dst || "System trash"}
            </small>
            <small>{date(h.time)}</small>
          </div>
          <span className="pill">{h.status}</span>
          {h.status === "done" && h.dst && !h.undo && (
            <Button
              icon={Undo2}
              label="Undo"
              onClick={() =>
                confirm(
                  h.name === "copy"
                    ? "Send the verified copy to Trash?"
                    : "Move back to the original location?",
                ) && run("undo", { id: h.id })
              }
            />
          )}
        </div>
      ))
    ) : (
      <Empty>Completed file operations will appear here.</Empty>
    );
  type ChartDatum = { name: string; value: number };
  const distribution = (
    key: (file: FileRecord) => string,
    weight: (file: FileRecord) => number,
  ): ChartDatum[] => {
    const data: Record<string, number> = {};
    for (let f of files) {
      let k = key(f);
      data[k] = (data[k] || 0) + weight(f);
    }
    return Object.entries(data)
      .map(([name, value]: any) => ({ name, value }))
      .sort((a, b) => b.value - a.value);
  };
  const cats = distribution(
      (a) => a.category,
      () => 1,
    ),
    types = distribution(
      (a) =>
        a.path.includes(".")
          ? (a.path.split(".").pop()?.toUpperCase() ?? "Other")
          : "Other",
      (a) => a.size,
    );
  const total = types.reduce((n, a) => n + a.value, 0);
  const breakdown = (data: ChartDatum[]): ChartDatum[] =>
    data.length > 5
      ? [
          ...data.slice(0, 5),
          {
            name: "Other",
            value: data.slice(5).reduce((n, a) => n + a.value, 0),
          },
        ]
      : data;
  const stats = [
    ["Indexed files", files.length, Files, 1],
    ["Awaiting review", review.length, Clock3, 2],
    ["Organized", organized, FolderCheck, 6],
    ["Duplicate groups", state.groups.length, Copy, 3],
  ];
  function dashboard() {
    return (
      <>
        <section className="hero">
          <HeroArt />
          <div>
            <div className="eyebrow">
              <Sparkles size={15} /> AI ORGANIZER
            </div>
            <h2>
              {!fid
                ? "Bring order to your files"
                : review.length
                  ? review.length +
                    " file" +
                    (review.length === 1 ? "" : "s") +
                    " ready for review"
                  : "Your library is up to date"}
            </h2>
            <p>
              {fid
                ? "Review suggested names and destinations before applying changes."
                : "Choose a folder to index and organize your documents locally."}
            </p>
            {!fid ? (
              add
            ) : review.length > 0 ? (
              <button onClick={reviewSuggestions}>
                Review suggestions <ArrowRight />
              </button>
            ) : null}
          </div>
        </section>
        <div className="stats">
          {stats.map(([title, n, I, i]: any, j) => (
            <button
              key={title}
              onClick={i === 2 ? reviewSuggestions : () => navigate(i)}
            >
              <span
                className="icon"
                style={{
                  background: colors[[0, 2, 1, 3][j]] + "18",
                  color: colors[[0, 2, 1, 3][j]],
                }}
              >
                <I />
              </span>
              <div>
                <small>{title}</small>
                <b>{n}</b>
              </div>
              <ChevronRight />
            </button>
          ))}
        </div>
        <div className="split">
          <section>
            <h3>
              <ChartPie />
              Document categories
            </h3>
            {cats.length ? (
              <div className="donut">
                <div className="relative">
                  <ResponsiveContainer width="100%" height={190}>
                    <PieChart>
                      <Pie
                        isAnimationActive={false}
                        data={breakdown(cats)}
                        dataKey="value"
                        innerRadius={62}
                        outerRadius={83}
                        paddingAngle={2}
                        stroke="none"
                      >
                        {breakdown(cats).map((a, i) => (
                          <Cell key={i} fill={colors[i]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="center">
                    <b>{files.length}</b>
                    <small>Files</small>
                  </div>
                </div>
                <div>
                  {breakdown(cats).map((a, i) => (
                    <div className="legend" key={i}>
                      <i style={{ background: colors[i] }} />
                      {a.name}
                      <strong>{a.value}</strong>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <Empty>Add a folder to see the category breakdown.</Empty>
            )}
          </section>
          <section>
            <h3>
              <HardDrive />
              Storage distribution
            </h3>
            {types.length ? (
              <>
                <b>{size(total)}</b> <small>indexed</small>
                <div className="distribution">
                  {breakdown(types).map((a, i) => (
                    <div
                      key={i}
                      style={{
                        width: pct(a.value / (total || 1)),
                        background: colors[i],
                      }}
                    />
                  ))}
                </div>
                {breakdown(types).map((a, i) => (
                  <div className="legend" key={i}>
                    <i style={{ background: colors[i] }} />
                    {a.name}
                    <strong>{size(a.value)}</strong>
                  </div>
                ))}
              </>
            ) : (
              <Empty>Storage by file type will appear here.</Empty>
            )}
          </section>
        </div>
        <section>
          <h3>
            <Activity />
            Recent activity
            <button className="link ml-auto" onClick={() => navigate(6)}>
              View history <ArrowRight />
            </button>
          </h3>
          {history(state.history.slice(0, 4))}
        </section>
      </>
    );
  }
  function explorer() {
    const list = scoped
      .filter(
        (a) =>
          a.path.startsWith(dir) &&
          (!cat || a.category === cat) &&
          [a.path, a.category, ...a.keywords]
            .join(" ")
            .toLowerCase()
            .includes(filter.toLowerCase()),
      )
      .sort((a, b) =>
        order === "Name"
          ? a.path.localeCompare(b.path)
          : order === "Size"
            ? b.size - a.size
            : b.mtime - a.mtime,
      );
    const dirs = Array.from(
      new Set(
        scoped.flatMap((a) =>
          a.path
            .split("/")
            .slice(0, -1)
            .map(
              (_, i) =>
                a.path
                  .split("/")
                  .slice(0, i + 1)
                  .join("/") + "/",
            ),
        ),
      ),
    );
    return (
      <>
        <div className="row wrap">
          <input
            className="grow"
            placeholder="Filter names or tags"
            value={filter}
            onChange={(e) => filterBy(e.target.value)}
          />
          <select
            aria-label="Subfolder"
            value={dir}
            onChange={(e) => enter(e.target.value)}
          >
            <option value="">All subfolders</option>
            {choices(dirs)}
          </select>
          <select
            aria-label="Category"
            value={cat}
            onChange={(e) => category(e.target.value)}
          >
            <option value="">All categories</option>
            {choices(state.categories)}
          </select>
          <select
            aria-label="Sort"
            value={order}
            onChange={(e) => sortBy(e.target.value)}
          >
            {choices(["Name", "Size", "Modified"])}
          </select>
          <Button
            icon={grid ? List : Grid2X2}
            label="Switch view"
            onClick={() => toggle(!grid)}
          />
        </div>
        <section className={grid ? "tiles" : ""}>
          {list.map((a) => (
            <button className="line file" key={a.id} onClick={() => open(a)}>
              <Icon path={a.path} />
              <div className="grow">
                <strong>{leaf(a.path)}</strong>
                <small>
                  {a.path} · {a.keywords.slice(0, 3).join(" · ")}
                </small>
              </div>
              <span className="pill">{a.category}</span>
              <small>
                {size(a.size)} · {date(a.mtime / 1e9)}
              </small>
            </button>
          ))}
          {!list.length && <Empty>No matching files in this folder.</Empty>}
        </section>
      </>
    );
  }
  function search(text: string) {
    ask(text);
    go(4);
    run("search", { text }, (r) => show(r.results ?? null));
  }
  function smart() {
    return (
      <>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            search(query);
          }}
        >
          <input
            required
            className="grow"
            placeholder="My Java internship certificate"
            value={query}
            onChange={(e) => ask(e.target.value)}
          />
          <button className="primary">
            <Search />
            Search
          </button>
        </form>
        {results?.length ? (
          results.map((r) => {
            const a = byId(r.id);
            if (!a) return null;
            let terms = query.toLowerCase().split(/\W+/);
            return (
              <section key={a.id}>
                <div className="row">
                  <Icon path={a.path} />
                  <button className="link" onClick={() => open(a)}>
                    {a.path}
                  </button>
                  <span className="pill ml-auto">{r.reason}</span>
                  <Button
                    icon={ExternalLink}
                    label="Open"
                    onClick={() => run("open", { id: a.id })}
                  />
                  <Button
                    icon={Folder}
                    label="Reveal"
                    onClick={() => run("reveal", { id: a.id })}
                  />
                </div>
                <p>
                  {r.snippet
                    .split(/(\w+)/)
                    .map((w, i) =>
                      terms.includes(w.toLowerCase()) ? (
                        <mark key={i}>{w}</mark>
                      ) : (
                        w
                      ),
                    )}
                </p>
              </section>
            );
          })
        ) : (
          <section>
            <Empty>
              {results
                ? "No matches. Try a different phrase."
                : "Search names and extracted text in this folder."}
            </Empty>
          </section>
        )}
      </>
    );
  }
  function make(folderId = fid, instruction = inst) {
    run(
      "preview",
      { folder: folderId, text: instruction, sort, operation, rename },
      (r) => {
        if (r.duplicates) {
          go(3);
          groupFilter(r.find ?? "");
        } else if (r.find !== undefined) search(r.find);
        else
          preview(
            (r.rows ?? []).map((a) => ({
              ...a,
              selected: a.level === "High" && !a.conflict,
            })),
          );
      },
    );
  }
  function reviewSuggestions() {
    const target = review.find((file) => file.folder === fid) ?? review[0];
    navigate(2);
    if (!target) return;
    select(target.folder);
    enter("");
    show(null);
    draft({});
    write("");
    preview(null);
    make(target.folder, "");
  }
  function organize() {
    function change(a: PlanRow, v: Partial<PlanRow>) {
      preview(plan?.map((b) => (a === b ? { ...b, ...v } : b)) || null);
    }
    const apply = (items: PlanRow[], reject = false) => {
      if (!reject && items.some((a) => !a.dst.trim())) {
        say("Enter a destination and filename first");
        return;
      }
      if (
        !reject &&
        !confirm(
          "Apply " + items.length + " reviewed operation(s) to local files?",
        )
      )
        return;
      run(
        "apply",
        {
          items: items.map(({ token, category, dst }) => ({
            token,
            category,
            dst,
            reject,
          })),
        },
        (result) =>
          preview(
            result.errors?.length
              ? null
              : (plan?.filter((b) => !items.includes(b)) ?? null),
          ),
      );
    };
    const planRows = plan ?? [];
    const selected = planRows.filter((a) => a.selected);
    return (
      <>
        <section>
          <h3>
            <Sparkles />
            How should I organize this folder?
          </h3>
          <textarea
            placeholder="Separate all certificates by year, or leave blank to group by category"
            value={inst}
            onChange={(e) => {
              write(e.target.value);
              preview(null);
            }}
          />
          <div className="row wrap">
            <select
              aria-label="Operation"
              value={operation}
              onChange={(e) => {
                operate(e.target.value);
                preview(null);
              }}
            >
              {choices(["move", "copy"])}
            </select>
            <select
              aria-label="Grouping"
              value={sort}
              onChange={(e) => {
                sortPlan(e.target.value);
                preview(null);
              }}
            >
              {choices(["Category", "Subject", "Year", "Type", "Rename"])}
            </select>
            <label>
              <input
                type="checkbox"
                checked={rename}
                onChange={(e) => {
                  renaming(e.target.checked);
                  preview(null);
                }}
              />{" "}
              Suggest names
            </label>
            <button className="primary ml-auto" onClick={() => make()}>
              <Sparkles />
              Preview plan
            </button>
          </div>
        </section>
        {plan === null ? (
          <Empty>
            Preview changes before any file moves. Paths are relative to the
            selected folder.
          </Empty>
        ) : !planRows.length ? (
          <Empty>
            No pending changes in the selected folder for this preview.
          </Empty>
        ) : (
          <section>
            <h3>
              {planRows.length} suggestions
              <button
                className="ml-auto"
                onClick={() =>
                  preview(
                    planRows.map((a) => ({
                      ...a,
                      selected:
                        !a.conflict &&
                        selected.length !==
                          planRows.filter((p) => !p.conflict).length,
                    })),
                  )
                }
              >
                Toggle all
              </button>
              <button
                className="primary"
                disabled={!selected.length}
                onClick={() => apply(selected)}
              >
                Apply selected ({selected.length})
              </button>
            </h3>
            {planRows.map((a) => (
              <div key={a.token} className="suggest">
                <div className="row">
                  <input
                    aria-label="Approve selection"
                    type="checkbox"
                    disabled={a.conflict}
                    checked={a.selected}
                    onChange={() => change(a, { selected: !a.selected })}
                  />
                  <strong className="grow">{a.src}</strong>
                  <span className="pill">
                    {a.level} · {pct(a.score)}
                  </span>
                  <Button
                    label="Reject"
                    icon={X}
                    onClick={() => apply([a], true)}
                  />
                  <Button
                    label="Approve"
                    disabled={a.conflict}
                    icon={Check}
                    onClick={() => apply([a])}
                  />
                </div>
                <div className="row">
                  <select
                    aria-label="Correct category"
                    value={a.category}
                    onChange={(e) =>
                      change(a, {
                        category: e.target.value,
                        dst: "Organized/" + e.target.value + "/" + leaf(a.dst),
                      })
                    }
                  >
                    {choices(state.categories)}
                  </select>
                  <ArrowRight size={16} />
                  <input
                    aria-label="Destination and name"
                    className="grow"
                    value={a.dst}
                    onChange={(e) => change(a, { dst: e.target.value })}
                  />
                </div>
                <small>
                  {a.reason} · Alternatives from {a.options.join(", ")}
                  {a.level === "Low" ? " · Verify category manually" : ""}
                </small>
              </div>
            ))}
          </section>
        )}
      </>
    );
  }
  function duplicates() {
    const groups = state.groups.filter((g) =>
      g.ids.some((id) => {
        let a = byId(id);
        return (
          a &&
          (a.path + a.category).toLowerCase().includes(groupQuery.toLowerCase())
        );
      }),
    );
    return (
      <>
        <div className="row">
          <input
            className="grow"
            placeholder="Filter groups by filename or category"
            value={groupQuery}
            onChange={(e) => groupFilter(e.target.value)}
          />
          <strong>
            {size(groups.reduce((n, g) => n + g.saving, 0))} potential savings
          </strong>
        </div>
        {groups.map((g, i) => (
          <section key={i}>
            <h3>
              <Copy />
              {g.kind} · {g.ids.length} files
            </h3>
            <div className="tiles">
              {g.ids.map((id) => {
                let a = byId(id);
                return (
                  a && (
                    <div className="card" key={id}>
                      <Icon path={a.path} />
                      <h4>{location(a)}</h4>
                      <small>
                        {size(a.size)} · {date(a.mtime / 1e9)}
                      </small>
                      <p>{a.title}</p>
                      <button onClick={() => open(a)}>Compare & review</button>
                    </div>
                  )
                );
              })}
            </div>
          </section>
        ))}
        {!groups.length && <Empty>No matching duplicate groups.</Empty>}
      </>
    );
  }
  function learning() {
    let accepted = 0;
    const counts = state.feedback
      .filter((v) => !v.automatic)
      .reverse()
      .map((v, i) => {
        if (!v.rejected && v.dst === v.proposed && v.predicted === v.category)
          accepted++;
        return { step: i + 1, accepted: (100 * accepted) / (i + 1) };
      });
    return (
      <>
        {state.drift.map((d) => (
          <section key={d.id}>
            <h3>
              {d.name} · {d.status}
            </h3>
            <p>
              {d.previous} → {d.dst}
            </p>
            {d.status === "pending" && (
              <div className="row">
                <button onClick={() => run("drift", { id: d.id, auto: true })}>
                  Make permanent
                </button>
                <button onClick={() => run("drift", { id: d.id })}>
                  Temporary exception
                </button>
              </div>
            )}
          </section>
        ))}
        <section>
          <h3>Destination rules</h3>
          <p>
            Match a category or text in a file. A saved rule takes priority over
            learned folders.
          </p>
          <div className="row wrap">
            <input
              list="categories"
              placeholder="Category or keyword"
              value={rule.text || ""}
              onChange={(e) => draft({ ...rule, text: e.target.value })}
            />
            <datalist id="categories">{choices(state.categories)}</datalist>
            <input
              className="grow"
              placeholder="Career/Internships"
              value={rule.value || ""}
              onChange={(e) => draft({ ...rule, value: e.target.value })}
            />
            <label>
              <input
                type="checkbox"
                checked={!!rule.auto}
                onChange={(e) => draft({ ...rule, auto: e.target.checked })}
              />{" "}
              Allow auto-move
            </label>
            <button
              className="primary"
              onClick={() => run("rule", rule, () => draft({}))}
            >
              Save rule
            </button>
          </div>
          {state.rules
            .filter((a) => a.folder === fid)
            .map((a) => (
              <div key={a.id} className="line">
                <div className="grow">
                  {a.name} → {a.dst} {a.auto ? "· Auto" : ""}
                </div>
                <button
                  onClick={() =>
                    draft({
                      text: a.name,
                      value: a.dst,
                      id: a.id,
                      auto: a.auto,
                    })
                  }
                >
                  Edit
                </button>
                <Button
                  icon={Trash2}
                  label="Remove rule"
                  onClick={() => run("remove", { id: a.id })}
                />
              </div>
            ))}
        </section>
        <section>
          <h3>Learned destinations</h3>
          {state.preferences.map((a) => (
            <p key={a.id}>
              {a.name} → {a.dst}
            </p>
          ))}
          {!state.preferences.length && (
            <p>Consistent corrections can trigger a confirmation here.</p>
          )}
          <div className="row">
            <input
              placeholder="Custom category"
              value={custom}
              onChange={(e) => name(e.target.value)}
            />
            <button
              onClick={() => run("category", { text: custom }, () => name(""))}
            >
              Add category
            </button>
          </div>
        </section>
        <section>
          <h3>Feedback · cumulative acceptance (%)</h3>
          {counts.length ? (
            <ResponsiveContainer width="100%" height={170}>
              <LineChart data={counts}>
                <XAxis dataKey="step" />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Line dataKey="accepted" stroke={colors[0]} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <Empty>Approve or correct a suggestion to begin.</Empty>
          )}
          {state.feedback.map((a) => (
            <div key={a.id} className="line">
              <div>
                {a.src} · {a.category}
                <small>
                  {a.automatic
                    ? "Automatic · " + a.dst
                    : a.rejected
                      ? "Rejected"
                      : a.proposed + " → " + a.dst}{" "}
                  · {date(a.time)}
                </small>
              </div>
            </div>
          ))}
        </section>
      </>
    );
  }
  function lab() {
    let e = state.experiment,
      m = matrix && e?.matrices[matrix] ? matrix : (e?.models[0]?.model ?? "");
    return (
      <>
        <section>
          <h3>Controlled experiment</h3>
          <p>
            110 authored examples · 66 train / 22 validation / 22 test · 120
            decisions per scenario. No library files used.
          </p>
          <div className="row wrap">
            {field(
              "Stream seed",
              <input
                type="number"
                value={seed}
                onChange={(e) => randomize(+e.target.value)}
              />,
            )}
            {field(
              "Feedback budget (1–119)",
              <input
                type="number"
                value={budget}
                onChange={(e) => allocate(+e.target.value)}
              />,
            )}
            <label>
              <input
                type="checkbox"
                checked={mislead}
                onChange={(e) => misleading(e.target.checked)}
              />{" "}
              Misleading names
            </label>
            <button
              className="primary"
              onClick={() =>
                run("research", { seed, budget, auto: mislead }, () =>
                  choose(""),
                )
              }
            >
              Run experiment
            </button>
            {e && (
              <button onClick={() => run("export")}>
                CSV & JSON <ExternalLink />
              </button>
            )}
          </div>
        </section>
        {e && (
          <>
            <section>
              <h3>Classification · held-out test</h3>
              <p>
                Seed {e.seed} · {e.budget} labels ·{" "}
                {e.misleading ? "Misleading" : "Clean"} · {e.retrieval} MRR{" "}
                {e.mrr.toFixed(3)} · {e.seconds.toFixed(2)} s ·{" "}
                {Math.round(e.rssMB)} MB RSS
              </p>
              <ResponsiveContainer width="100%" height={210}>
                <BarChart data={e.models}>
                  <XAxis dataKey="model" />
                  <YAxis domain={[0, 1]} />
                  <Tooltip />
                  <Bar dataKey="accuracy" fill={colors[0]} />
                  <Bar dataKey="f1" fill={colors[1]} />
                </BarChart>
              </ResponsiveContainer>
              <table>
                <thead>
                  <tr>
                    {[
                      "Model",
                      "Validation F1",
                      "Accuracy",
                      "Precision",
                      "Recall",
                      "Macro F1",
                      "ms/doc",
                    ].map((a) => (
                      <th key={a}>{a}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {e.models.map((a) => (
                    <tr key={a.model}>
                      <td>{a.model}</td>
                      {[
                        "validation",
                        "accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "ms",
                      ].map((k) => {
                        const value =
                          k === "validation"
                            ? a.validation
                            : k === "accuracy"
                              ? a.accuracy
                              : k === "precision"
                                ? a.precision
                                : k === "recall"
                                  ? a.recall
                                  : k === "f1"
                                    ? a.f1
                                    : a.ms;
                        return <td key={k}>{value.toFixed(3)}</td>;
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
            <section>
              <h3>
                Risk vs coverage
                <select value={m} onChange={(ev) => choose(ev.target.value)}>
                  {choices(e.models.map((a) => a.model))}
                </select>
              </h3>
              <ResponsiveContainer width="100%" height={200}>
                <ScatterChart>
                  <XAxis type="number" dataKey="coverage" domain={[0, 1]} />
                  <YAxis type="number" dataKey="risk" domain={[0, 1]} />
                  <Tooltip />
                  <Scatter
                    data={e.risk.filter((a) => a.model === m)}
                    fill={colors[0]}
                    line
                  />
                </ScatterChart>
              </ResponsiveContainer>
              <h4>
                Confusion matrix · rows are actual, columns follow row order
              </h4>
              <table>
                <tbody>
                  {(e.matrices[m] ?? []).map((row: number[], i: number) => (
                    <tr key={i}>
                      <td>{e.labels[i]}</td>
                      {row.map((n, j) => (
                        <td
                          key={j}
                          style={{ background: n ? "#7968f23b" : "" }}
                        >
                          {n}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
            <section>
              <h3>
                Destination preferences
                <select
                  value={scenario}
                  onChange={(ev) => simulate(ev.target.value)}
                >
                  {choices([...new Set(e.drift.map((a) => a.scenario))])}
                </select>
              </h3>
              <table>
                <thead>
                  <tr>
                    {[
                      "Strategy",
                      "Accuracy",
                      "Wrong auto",
                      "Intervention",
                      "False shifts",
                      "Delay",
                      "Recovery",
                    ].map((a) => (
                      <th key={a}>{a}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {e.drift
                    .filter((a) => a.scenario === scenario)
                    .map((a) => (
                      <tr key={a.strategy}>
                        <td>{a.strategy}</td>
                        <td>{pct(a.accuracy)}</td>
                        <td>{pct(a.wrongAuto)}</td>
                        <td>{pct(a.intervention)}</td>
                        <td>{a.falseChanges}</td>
                        <td>{a.delay ?? "—"}</td>
                        <td>{a.recovery ?? "—"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </section>
          </>
        )}
      </>
    );
  }
  function config() {
    const attr = (k: string, opts: string[] | null = null) =>
      opts ? (
        <select
          value={
            typeof settings[k] === "string" || typeof settings[k] === "number"
              ? settings[k]
              : ""
          }
          onChange={(e) => edit({ ...settings, [k]: e.target.value })}
        >
          {choices(opts)}
        </select>
      ) : (
        <input
          type={typeof settings[k] === "number" ? "number" : "text"}
          value={
            typeof settings[k] === "string" || typeof settings[k] === "number"
              ? settings[k]
              : ""
          }
          onChange={(e) =>
            edit({
              ...settings,
              [k]:
                typeof settings[k] === "number"
                  ? +e.target.value
                  : e.target.value,
            })
          }
        />
      );
    return (
      <>
        <section>
          <h3>
            Authorized folders<div className="ml-auto">{add}</div>
          </h3>
          {folders.map((a) => (
            <div key={a.id} className="line">
              <Folder />
              <span className="grow">{a.path}</span>
              <button
                onClick={() =>
                  confirm(
                    "Revoke access and clear this index and its rules?",
                  ) && run("revoke", { folder: a.id })
                }
              >
                Revoke
              </button>
            </div>
          ))}
        </section>
        <section>
          <h3>Indexing & automation</h3>
          <div className="fields">
            {field(
              "Exclude names or relative paths, comma separated",
              attr("exclude"),
            )}
            {field("Exclude extensions, comma separated", attr("extensions"))}
            {field(
              "Classification",
              attr("model", [
                "Best validation",
                "Lightweight",
                "Logistic regression",
                "Naive Bayes",
                "Random forest",
                "XGBoost",
                "MiniLM",
              ]),
            )}
            {field("Ollama model · blank for offline rules", attr("ollama"))}
            {field(
              "Monitoring for authorized folders",
              attr("mode", ["Manual", "Watch", "Scheduled", "Automatic"]),
            )}
            {field("Scheduled scan interval (minutes)", attr("minutes"))}
            {field("Drift prompts per day", attr("budget"))}
            <label>
              <input
                type="checkbox"
                checked={settings.ocr}
                onChange={(e) => edit({ ...settings, ocr: e.target.checked })}
              />{" "}
              Enable OCR
            </label>
          </div>
          <p>
            MiniLM {state.semantic ? "installed" : "unavailable"} · Tesseract{" "}
            {state.ocr ? "available" : "missing"} · Rescan after changing
            extraction or model options.
          </p>
          <p>
            Watch and Scheduled modes index for review while open. Automatic
            moves high-confidence arrivals only under rules marked for
            auto-move.
          </p>
          <button
            className="primary"
            onClick={() =>
              (settings.mode !== "Automatic" ||
                confirm(
                  "Enable automatic moves for explicitly approved rules?",
                )) &&
              run("settings", { settings })
            }
          >
            Save settings
          </button>
        </section>
        <section>
          <h3>Local privacy</h3>
          <p>
            Clearing the index removes extracted content and vectors. Operation
            history is retained.
          </p>
          <div className="row">
            <button
              onClick={() =>
                confirm("Clear document index?") && run("clearIndex")
              }
            >
              Clear index
            </button>
            <button
              onClick={() =>
                confirm(
                  "Clear learned preferences, corrections and feedback?",
                ) && run("clearFeedback")
              }
            >
              Clear feedback
            </button>
          </div>
        </section>
      </>
    );
  }
  const views = [
    dashboard,
    explorer,
    organize,
    duplicates,
    smart,
    learning,
    () => <section>{history(state.history)}</section>,
    lab,
    config,
  ];
  return (
    <div className="app">
      <aside>
        <div className="brand">
          <span>
            <Layers3 />
          </span>
          DocSort <em>AI</em>
        </div>
        {tabs.map((tab, i) => {
          const I = icons[i];
          return (
            <React.Fragment key={tab}>
              {[0, 5, 8].includes(i) && (
                <div className="navtitle">
                  {i === 0 ? "Workspace" : i === 5 ? "Intelligence" : "System"}
                </div>
              )}
              <button
                className={page === i ? "active" : ""}
                onClick={() => navigate(i)}
              >
                <I />
                {tab}
                {i === 2 && review.length > 0 && (
                  <span className="count">{review.length}</span>
                )}
              </button>
            </React.Fragment>
          );
        })}
        <div className="local">
          <ShieldCheck />
          <div>
            <strong>Local storage</strong>
            <small>On this device only</small>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <span className="row">
            <FolderOpen size={17} /> Workspace <ChevronRight size={15} />{" "}
            <strong>{tabs[page]}</strong>
          </span>
          <div className="row">
            <span className="status">
              <i />
              {state.settings.mode === "Manual"
                ? "Local only"
                : state.settings.mode}
            </span>
            <Button
              icon={Search}
              label="Smart search"
              onClick={() => navigate(4)}
            />
            <Button
              icon={dark ? Sun : Moon}
              label="Switch theme"
              onClick={() => theme(!dark)}
            />
          </div>
        </header>
        <div className="content">
          <div className="heading">
            <div>
              <h1>{tabs[page]}</h1>
              {page === 0 && (
                <small>
                  {folders.length} authorized folder
                  {folders.length === 1 ? "" : "s"} ·{" "}
                  {state.notice || "Private workspace"}
                </small>
              )}
            </div>
            {[1, 2, 4, 5].includes(page) ? tools : page === 0 && add}
          </div>
          <motion.div
            className="stack"
            key={page}
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            {!fid && [1, 2, 4, 5].includes(page) ? (
              <section>
                <Empty>Add a folder to get started.</Empty>
              </section>
            ) : (
              views[page]()
            )}
          </motion.div>
        </div>
      </main>
      {focus && (
        <div className="overlay" onClick={() => peek(null)}>
          <section
            className="drawer"
            role="dialog"
            aria-label="Document preview"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="row">
              <Icon path={focus.path} />
              <h3 className="grow">{leaf(focus.path)}</h3>
              <Button icon={X} label="Close" onClick={() => peek(null)} />
            </div>
            <p>{location(focus)}</p>
            <div className="row">
              <button onClick={() => run("open", { id: focus.id })}>
                <ExternalLink />
                Open
              </button>
              <button onClick={() => run("reveal", { id: focus.id })}>
                Reveal
              </button>
              <button
                className="danger"
                onClick={() =>
                  confirm(
                    "Move " +
                      focus.path +
                      " to system Trash? Restore manually from Trash.",
                  ) &&
                  run("trash", { id: focus.id, text: focus.sha }, () =>
                    peek(null),
                  )
                }
              >
                <Trash2 />
                Trash
              </button>
            </div>
            <p>
              {focus.category} · {size(focus.size)} ·{" "}
              {focus.language ?? "Unknown"} · {(focus.dates ?? []).join(", ")}
            </p>
            <small>
              {focus.model ?? "Unknown model"} · {pct(focus.score ?? 0)} ·{" "}
              {focus.keywords.join(" · ")}
            </small>
            {focus.thumbnail && (
              <img
                className="mt-4 w-full rounded-xl"
                src={focus.thumbnail}
                alt="Document preview"
              />
            )}
            <pre>
              {focus.issue}
              {"\n"}
              {focus.text}
            </pre>
          </section>
        </div>
      )}
      {busy && (
        <div className="overlay busy">
          <section>
            {progress[0] || "Working…"}
            <progress value={progress[1] || undefined} max="100" />
          </section>
        </div>
      )}
      {message && (
        <button className="toast" onClick={() => say("")}>
          {message}
          <X />
        </button>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
