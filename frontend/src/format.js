export const count = (n) => n.toLocaleString("en");
export const plural = (n, word, many = `${word}s`) => `${count(n)} ${n === 1 ? word : many}`;
export const percent = (x) => `${Math.round(x * 100)}%`;
export const score = (x) => x.toFixed(3);

/** A change in chance, in percentage points: +18, −3, or +0.4 when it is small. */
export function points(x) {
  const p = x * 100;
  const size = Math.abs(p) < 0.95 ? Math.abs(p).toFixed(1) : String(Math.round(Math.abs(p)));
  return Number(size) === 0 ? "0" : `${p < 0 ? "−" : "+"}${size}`;
}

/** Any value from a table, as short as it can be without losing its meaning. */
export function value(v) {
  if (v === null || v === undefined || v === "") return "missing";
  if (typeof v !== "number") return String(v);
  if (Number.isInteger(v)) return v >= 10000 || v <= -10000 ? count(v) : String(v);
  return String(Number(v.toPrecision(4)));
}

export function seconds(s) {
  if (s < 0.095) return `${Math.max(1, Math.round(s * 1000))} ms`;
  if (s < 9.95) return `${s.toFixed(1)} s`;
  return s < 90 ? `${Math.round(s)} s` : `${Math.round(s / 60)} minutes`;
}

export function timeLeft(s) {
  if (s === null || s === undefined) return "Working out how long this takes";
  if (s < 50) return "Less than a minute left";
  return `At most ${plural(Math.ceil(s / 60), "minute")} left`;
}

/** "half the rows", "a quarter of the rows" or "40% of the rows". Small tables can't be halved exactly. */
export function rowsLeft(rows, all) {
  if (rows === all) return "";
  const share = Math.round((rows / all) * 100);
  if (Math.abs(share - 50) <= 3) return "half the rows";
  if (Math.abs(share - 25) <= 3) return "a quarter of the rows";
  return `${share}% of the rows`;
}

export function versionName(v, whole) {
  if (v.kind === "whole") return "Whole table";
  if (v.kind === "again") return "Whole table, run again";
  const rows = rowsLeft(v.rows, whole.rows);
  return `${plural(v.columns, "column")}${rows ? `, ${rows}` : ""}`;
}

export function when(iso) {
  return new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function save(name, content, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type }));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function toCsv(rows) {
  const cell = (v) => {
    const text = v === null || v === undefined ? "" : String(v);
    return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  return `\ufeff${rows.map((row) => row.map(cell).join(",")).join("\r\n")}\r\n`;
}
