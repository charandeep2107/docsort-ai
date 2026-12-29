import React from "react";
import {
  FolderOpen,
  FileText,
  FileSpreadsheet,
  FileImage,
  FileChartColumn,
  File,
  ChevronRight,
  ArrowUpRight,
} from "lucide-react";
export function size(n: number) {
  let i = 0;
  while (n >= 1024 && i < 4) {
    n /= 1024;
    i++;
  }
  return (i ? n.toFixed(1) : n) + " " + ["B", "KB", "MB", "GB", "TB"][i];
}
export const leaf = (s: string) => s.split(/[\\/]/).pop();
export function Icon({ path }: { path: string }) {
  let ext = path.split(".").pop()?.toLowerCase() || "",
    [I, c]: any =
      ext === "pdf"
        ? [FileText, "#ed6058"]
        : ["jpg", "jpeg", "png", "webp", "tif"].includes(ext)
          ? [FileImage, "#9861db"]
          : ["csv", "xlsx"].includes(ext)
            ? [FileSpreadsheet, "#11996e"]
            : ext === "pptx"
              ? [FileChartColumn, "#eb8639"]
              : [FileText, "#5184ed"];
  return (
    <span className="icon" style={{ color: c, background: c + "16" }}>
      <I size={19} />
    </span>
  );
}
export function Empty({ children, action = null }: any) {
  return (
    <div className="empty">
      <span className="icon">
        <FolderOpen size={24} />
      </span>
      <div>{children}</div>
      {action}
    </div>
  );
}
export function HeroArt() {
  return (
    <svg className="art" viewBox="0 0 400 200" aria-hidden="true">
      <defs>
        <linearGradient id="front" x2="0.3" y2="1">
          <stop stopColor="#d6d2ff" />
          <stop offset="1" stopColor="#9692ff" />
        </linearGradient>
        <linearGradient id="back" x2="1" y2="1">
          <stop stopColor="#a8a6ff" />
          <stop offset="1" stopColor="#7167ec" />
        </linearGradient>
      </defs>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <ellipse
          key={i}
          cx="210"
          cy="100"
          rx={155 + i * 18}
          ry={65 + i * 14}
          fill="none"
          stroke="#ffffff24"
          transform="rotate(-21 210 100)"
        />
      ))}
      <g transform="rotate(-9 220 100)">
        <path
          d="M135 155V54Q135 45 146 45H193L209 62H295Q305 62 305 73V155Z"
          fill="url(#back)"
          stroke="#d5ceff"
        />
        {[
          [-12, 155, 50],
          [12, 190, 32],
          [3, 168, 47],
        ].map(([r, x, y], i) => (
          <g
            key={i}
            transform={"translate(" + x + " " + y + ") rotate(" + r + ")"}
          >
            <rect
              width="100"
              height="113"
              rx="7"
              fill={["#d2cfff", "#ecebff", "white"][i]}
              stroke="#cac6ff"
            />
            <rect x="13" y="14" width="22" height="16" rx="4" fill="#7964ef" />
            {[40, 49, 58, 67].map((y) => (
              <path
                key={y}
                d={"M14 " + y + "h69"}
                stroke="#dad8fa"
                strokeWidth="4"
                strokeLinecap="round"
              />
            ))}
          </g>
        ))}
        <path
          d="M130 160L147 94Q150 85 160 85H311Q322 85 320 95L304 160Q302 169 290 169H141Q129 169 130 160"
          fill="url(#front)"
          stroke="#eeefff"
          strokeWidth="2"
        />
        <path
          d="M224 104Q223 124 202 126Q220 128 218 148Q222 128 242 126Q223 124 224 104"
          fill="white"
        />
      </g>
      {[
        [110, 63, 1],
        [329, 120, 0.65],
        [296, 27, 0.6],
        [90, 147, 0.45],
      ].map(([x, y, s]) => (
        <path
          key={x}
          transform={"translate(" + x + " " + y + ") scale(" + s + ")"}
          d="M0 -15 Q1 -1 14 0 Q1 1 0 15 Q-1 1 -14 0 Q-1 -1 0 -15"
          fill="white"
        />
      ))}
    </svg>
  );
}
