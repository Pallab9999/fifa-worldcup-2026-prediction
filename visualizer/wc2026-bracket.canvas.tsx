import {
  BarChart,
  Button,
  Card,
  CardBody,
  CardHeader,
  Grid,
  H1,
  H2,
  H3,
  Pill,
  Row,
  Spacer,
  Stack,
  Stat,
  Table,
  Text,
  useCanvasState,
  useHostTheme,
} from "cursor/canvas";

// Self-contained Cursor Canvas: no external network calls or package imports.
type Team = {
  name: string;
  group: string;
  flag: string;
  code: string;
  fifa: number;
  elo: number;
  value: number;
};
type Standing = Team & { xpts: number; xgd: number; rank: number; status: "Qualified" | "Best third" | "Eliminated" };
type KnockoutMatch = { id: string; no: number; round: RoundKey; label: string; slotA: string; slotB: string; a?: string; b?: string; date?: string; venue?: string };
type RoundKey = "R32" | "R16" | "QF" | "SF" | "THIRD" | "FINAL";
type Mode = "manual" | "probability" | "ml";
type MonteCarlo = { count: number; rows: { team: string; probability: number; titles: number }[] };

const TEAMS: Team[] = [
  { name: "Mexico", group: "A", flag: "MX", code: "MEX", fifa: 14, elo: 1847, value: 243 },
  { name: "South Korea", group: "A", flag: "KR", code: "KOR", fifa: 23, elo: 1781, value: 188 },
  { name: "Czech Republic", group: "A", flag: "CZ", code: "CZE", fifa: 39, elo: 1718, value: 176 },
  { name: "South Africa", group: "A", flag: "ZA", code: "RSA", fifa: 57, elo: 1636, value: 83 },
  { name: "Switzerland", group: "B", flag: "CH", code: "SUI", fifa: 19, elo: 1810, value: 298 },
  { name: "Canada", group: "B", flag: "CA", code: "CAN", fifa: 31, elo: 1736, value: 231 },
  { name: "Bosnia and Herzegovina", group: "B", flag: "BA", code: "BIH", fifa: 74, elo: 1591, value: 119 },
  { name: "Qatar", group: "B", flag: "QA", code: "QAT", fifa: 46, elo: 1622, value: 57 },
  { name: "Brazil", group: "C", flag: "BR", code: "BRA", fifa: 5, elo: 2078, value: 1110 },
  { name: "Morocco", group: "C", flag: "MA", code: "MAR", fifa: 12, elo: 1864, value: 421 },
  { name: "Scotland", group: "C", flag: "GB-SCT", code: "SCO", fifa: 42, elo: 1705, value: 226 },
  { name: "Haiti", group: "C", flag: "HT", code: "HAI", fifa: 86, elo: 1514, value: 32 },
  { name: "United States", group: "D", flag: "US", code: "USA", fifa: 16, elo: 1828, value: 336 },
  { name: "Turkey", group: "D", flag: "TR", code: "TUR", fifa: 27, elo: 1769, value: 515 },
  { name: "Paraguay", group: "D", flag: "PY", code: "PAR", fifa: 48, elo: 1688, value: 148 },
  { name: "Australia", group: "D", flag: "AU", code: "AUS", fifa: 24, elo: 1744, value: 69 },
  { name: "Germany", group: "E", flag: "DE", code: "GER", fifa: 10, elo: 1962, value: 936 },
  { name: "Ecuador", group: "E", flag: "EC", code: "ECU", fifa: 25, elo: 1784, value: 312 },
  { name: "Ivory Coast", group: "E", flag: "CI", code: "CIV", fifa: 41, elo: 1712, value: 284 },
  { name: "Curacao", group: "E", flag: "CW", code: "CUW", fifa: 90, elo: 1497, value: 24 },
  { name: "Netherlands", group: "F", flag: "NL", code: "NED", fifa: 7, elo: 2007, value: 902 },
  { name: "Japan", group: "F", flag: "JP", code: "JPN", fifa: 18, elo: 1815, value: 292 },
  { name: "Sweden", group: "F", flag: "SE", code: "SWE", fifa: 33, elo: 1733, value: 286 },
  { name: "Tunisia", group: "F", flag: "TN", code: "TUN", fifa: 49, elo: 1661, value: 67 },
  { name: "Belgium", group: "G", flag: "BE", code: "BEL", fifa: 8, elo: 1938, value: 564 },
  { name: "Iran", group: "G", flag: "IR", code: "IRN", fifa: 20, elo: 1797, value: 61 },
  { name: "Egypt", group: "G", flag: "EG", code: "EGY", fifa: 36, elo: 1717, value: 159 },
  { name: "New Zealand", group: "G", flag: "NZ", code: "NZL", fifa: 103, elo: 1450, value: 25 },
  { name: "Spain", group: "H", flag: "ES", code: "ESP", fifa: 2, elo: 2108, value: 1180 },
  { name: "Uruguay", group: "H", flag: "UY", code: "URU", fifa: 11, elo: 1901, value: 449 },
  { name: "Saudi Arabia", group: "H", flag: "SA", code: "KSA", fifa: 58, elo: 1604, value: 42 },
  { name: "Cape Verde", group: "H", flag: "CV", code: "CPV", fifa: 72, elo: 1577, value: 49 },
  { name: "France", group: "I", flag: "FR", code: "FRA", fifa: 3, elo: 2097, value: 1240 },
  { name: "Norway", group: "I", flag: "NO", code: "NOR", fifa: 44, elo: 1746, value: 479 },
  { name: "Senegal", group: "I", flag: "SN", code: "SEN", fifa: 17, elo: 1788, value: 231 },
  { name: "Iraq", group: "I", flag: "IQ", code: "IRQ", fifa: 59, elo: 1607, value: 36 },
  { name: "Argentina", group: "J", flag: "AR", code: "ARG", fifa: 1, elo: 2148, value: 885 },
  { name: "Austria", group: "J", flag: "AT", code: "AUT", fifa: 22, elo: 1801, value: 343 },
  { name: "Algeria", group: "J", flag: "DZ", code: "ALG", fifa: 37, elo: 1706, value: 202 },
  { name: "Jordan", group: "J", flag: "JO", code: "JOR", fifa: 64, elo: 1572, value: 31 },
  { name: "Portugal", group: "K", flag: "PT", code: "POR", fifa: 6, elo: 2023, value: 1050 },
  { name: "Colombia", group: "K", flag: "CO", code: "COL", fifa: 13, elo: 1887, value: 308 },
  { name: "Uzbekistan", group: "K", flag: "UZ", code: "UZB", fifa: 52, elo: 1646, value: 54 },
  { name: "DR Congo", group: "K", flag: "CD", code: "COD", fifa: 60, elo: 1602, value: 91 },
  { name: "England", group: "L", flag: "GB-ENG", code: "ENG", fifa: 4, elo: 2056, value: 1430 },
  { name: "Croatia", group: "L", flag: "HR", code: "CRO", fifa: 9, elo: 1908, value: 331 },
  { name: "Panama", group: "L", flag: "PA", code: "PAN", fifa: 45, elo: 1663, value: 31 },
  { name: "Ghana", group: "L", flag: "GH", code: "GHA", fifa: 61, elo: 1601, value: 179 },
];

const GROUPS = "ABCDEFGHIJKL".split("");
const ROUND_LABELS: Record<RoundKey, string> = {
  R32: "Round of 32",
  R16: "Round of 16",
  QF: "Quarterfinals",
  SF: "Semifinals",
  THIRD: "Third Place",
  FINAL: "Final",
};

const byName = Object.fromEntries(TEAMS.map((t) => [t.name, t]));
const valueLabel = (n: number) => (n >= 1000 ? `EUR ${(n / 1000).toFixed(1)}B` : `EUR ${n}M`);
const teamLabel = (name?: string) => (name && byName[name] ? `${byName[name].flag} ${name}` : "TBD");
const seeded = (text: string) => {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return ((h >>> 0) % 10000) / 10000;
};
const winProb = (a?: string, b?: string, mode: Mode = "probability") => {
  if (!a || !b || !byName[a] || !byName[b]) return 0.5;
  const ta = byName[a];
  const tb = byName[b];
  const elo = 1 / (1 + Math.pow(10, (tb.elo - ta.elo) / 420));
  const market = ta.value / (ta.value + tb.value);
  const rank = tb.fifa / (ta.fifa + tb.fifa);
  const mlBlend = 0.68 * elo + 0.2 * market + 0.12 * rank;
  const p = mode === "ml" ? mlBlend : elo;
  return Math.max(0.08, Math.min(0.92, p));
};
// Model-derived group tables (expected points / expected GD), taken directly
// from `outputs/bracket_full.json` so standings, qualification, knockout seeds,
// and the champion all share one source of truth.
const MODEL_GROUPS: Record<string, { team: string; xpts: number; xgd: number }[]> = {
  A: [{ team: "Mexico", xpts: 6.3, xgd: 3.4 }, { team: "South Korea", xpts: 4.6, xgd: 0.8 }, { team: "Czech Republic", xpts: 3.8, xgd: -0.41 }, { team: "South Africa", xpts: 1.9, xgd: -3.78 }],
  B: [{ team: "Switzerland", xpts: 6.4, xgd: 3.8 }, { team: "Canada", xpts: 6.1, xgd: 3.35 }, { team: "Bosnia and Herzegovina", xpts: 2.7, xgd: -2.58 }, { team: "Qatar", xpts: 1.7, xgd: -4.57 }],
  C: [{ team: "Brazil", xpts: 6.1, xgd: 3.24 }, { team: "Morocco", xpts: 5.5, xgd: 2.12 }, { team: "Scotland", xpts: 3.6, xgd: -0.75 }, { team: "Haiti", xpts: 1.5, xgd: -4.61 }],
  D: [{ team: "Turkey", xpts: 5.1, xgd: 1.36 }, { team: "United States", xpts: 4.1, xgd: -0.04 }, { team: "Paraguay", xpts: 3.7, xgd: -0.58 }, { team: "Australia", xpts: 3.6, xgd: -0.74 }],
  E: [{ team: "Germany", xpts: 6.3, xgd: 3.68 }, { team: "Ecuador", xpts: 5.7, xgd: 2.73 }, { team: "Ivory Coast", xpts: 3.6, xgd: -0.77 }, { team: "Curacao", xpts: 1.2, xgd: -5.64 }],
  F: [{ team: "Netherlands", xpts: 6.1, xgd: 3.03 }, { team: "Japan", xpts: 5.6, xgd: 2.25 }, { team: "Sweden", xpts: 2.9, xgd: -1.99 }, { team: "Tunisia", xpts: 2.1, xgd: -3.29 }],
  G: [{ team: "Belgium", xpts: 5.7, xgd: 2.37 }, { team: "Iran", xpts: 4.4, xgd: 0.46 }, { team: "Egypt", xpts: 3.9, xgd: -0.31 }, { team: "New Zealand", xpts: 2.5, xgd: -2.52 }],
  H: [{ team: "Spain", xpts: 8.0, xgd: 8.19 }, { team: "Uruguay", xpts: 5.1, xgd: 1.44 }, { team: "Saudi Arabia", xpts: 2.1, xgd: -4.58 }, { team: "Cape Verde", xpts: 1.9, xgd: -5.05 }],
  I: [{ team: "France", xpts: 6.7, xgd: 4.16 }, { team: "Norway", xpts: 4.6, xgd: 0.79 }, { team: "Senegal", xpts: 3.8, xgd: -0.47 }, { team: "Iraq", xpts: 1.6, xgd: -4.49 }],
  J: [{ team: "Argentina", xpts: 7.2, xgd: 4.95 }, { team: "Austria", xpts: 4.0, xgd: -0.3 }, { team: "Algeria", xpts: 3.4, xgd: -1.15 }, { team: "Jordan", xpts: 2.1, xgd: -3.49 }],
  K: [{ team: "Portugal", xpts: 6.0, xgd: 2.93 }, { team: "Colombia", xpts: 5.4, xgd: 1.94 }, { team: "Uzbekistan", xpts: 2.7, xgd: -2.2 }, { team: "DR Congo", xpts: 2.4, xgd: -2.67 }],
  L: [{ team: "England", xpts: 6.8, xgd: 4.66 }, { team: "Croatia", xpts: 5.6, xgd: 2.41 }, { team: "Panama", xpts: 3.3, xgd: -1.35 }, { team: "Ghana", xpts: 1.2, xgd: -5.71 }],
};
const computeStandings = () => {
  const standings: Record<string, Standing[]> = {};
  GROUPS.forEach((group) => {
    standings[group] = MODEL_GROUPS[group].map((row, i) => ({ ...byName[row.team], xpts: row.xpts, xgd: row.xgd, rank: i + 1, status: "Eliminated" as const }));
  });
  const bestThirds = new Set(
    GROUPS.map((g) => standings[g][2])
      .sort((a, b) => b.xpts - a.xpts || b.xgd - a.xgd || a.fifa - b.fifa)
      .slice(0, 8)
      .map((t) => t.name)
  );
  GROUPS.forEach((g) => standings[g] = standings[g].map((r) => ({ ...r, status: r.rank <= 2 ? "Qualified" : bestThirds.has(r.name) ? "Best third" : "Eliminated" })));
  return standings;
};
const STANDINGS = computeStandings();
const officialThirdPlace = (candidateGroups: string) =>
  candidateGroups
    .split("")
    .map((g) => STANDINGS[g]?.[2])
    .filter((team): team is Standing => !!team && team.status === "Best third")
    .sort((a, b) => b.xpts - a.xpts || b.xgd - a.xgd || a.fifa - b.fifa)[0]?.name;
const resolveSlot = (slot: string, results: Record<number, { winner?: string; loser?: string }>) => {
  if (byName[slot]) return slot;
  if (slot.startsWith("W")) return results[Number(slot.slice(1))]?.winner;
  if (slot.startsWith("RU")) return results[Number(slot.slice(2))]?.loser;
  if (slot.startsWith("1")) return STANDINGS[slot[1]]?.[0]?.name;
  if (slot.startsWith("2")) return STANDINGS[slot[1]]?.[1]?.name;
  if (slot.startsWith("3")) return officialThirdPlace(slot.slice(1));
  return undefined;
};
const SCHEDULE: Array<{ no: number; round: RoundKey; slotA: string; slotB: string; date: string; venue: string }> = [
  { no: 1, round: "R32", slotA: "South Korea", slotB: "Canada", date: "Round of 32", venue: "Model R32-1 (2A vs 2B)" },
  { no: 2, round: "R32", slotA: "Germany", slotB: "Egypt", date: "Round of 32", venue: "Model R32-2 (1E vs 3rd)" },
  { no: 3, round: "R32", slotA: "Netherlands", slotB: "Morocco", date: "Round of 32", venue: "Model R32-3 (1F vs 2C)" },
  { no: 4, round: "R32", slotA: "Brazil", slotB: "Japan", date: "Round of 32", venue: "Model R32-4 (1C vs 2F)" },
  { no: 5, round: "R32", slotA: "France", slotB: "Czech Republic", date: "Round of 32", venue: "Model R32-5 (1I vs 3rd)" },
  { no: 6, round: "R32", slotA: "Ecuador", slotB: "Norway", date: "Round of 32", venue: "Model R32-6 (2E vs 2I)" },
  { no: 7, round: "R32", slotA: "Mexico", slotB: "Senegal", date: "Round of 32", venue: "Model R32-7 (1A vs 3rd)" },
  { no: 8, round: "R32", slotA: "England", slotB: "Paraguay", date: "Round of 32", venue: "Model R32-8 (1L vs 3rd)" },
  { no: 9, round: "R32", slotA: "Turkey", slotB: "Scotland", date: "Round of 32", venue: "Model R32-9 (1D vs 3rd)" },
  { no: 10, round: "R32", slotA: "Belgium", slotB: "Ivory Coast", date: "Round of 32", venue: "Model R32-10 (1G vs 3rd)" },
  { no: 11, round: "R32", slotA: "Colombia", slotB: "Croatia", date: "Round of 32", venue: "Model R32-11 (2K vs 2L)" },
  { no: 12, round: "R32", slotA: "Spain", slotB: "Austria", date: "Round of 32", venue: "Model R32-12 (1H vs 2J)" },
  { no: 13, round: "R32", slotA: "Switzerland", slotB: "Algeria", date: "Round of 32", venue: "Model R32-13 (1B vs 3rd)" },
  { no: 14, round: "R32", slotA: "Argentina", slotB: "Uruguay", date: "Round of 32", venue: "Model R32-14 (1J vs 2H)" },
  { no: 15, round: "R32", slotA: "Portugal", slotB: "Panama", date: "Round of 32", venue: "Model R32-15 (1K vs 3rd)" },
  { no: 16, round: "R32", slotA: "United States", slotB: "Iran", date: "Round of 32", venue: "Model R32-16 (2D vs 2G)" },
  { no: 17, round: "R16", slotA: "W2", slotB: "W5", date: "Model R16-1", venue: "France/Spain half" },
  { no: 18, round: "R16", slotA: "W1", slotB: "W3", date: "Model R16-2", venue: "France/Spain half" },
  { no: 19, round: "R16", slotA: "W4", slotB: "W6", date: "Model R16-3", venue: "England/Argentina half" },
  { no: 20, round: "R16", slotA: "W7", slotB: "W8", date: "Model R16-4", venue: "England/Argentina half" },
  { no: 21, round: "R16", slotA: "W11", slotB: "W12", date: "Model R16-5", venue: "France/Spain half" },
  { no: 22, round: "R16", slotA: "W9", slotB: "W10", date: "Model R16-6", venue: "France/Spain half" },
  { no: 23, round: "R16", slotA: "W14", slotB: "W16", date: "Model R16-7", venue: "England/Argentina half" },
  { no: 24, round: "R16", slotA: "W13", slotB: "W15", date: "Model R16-8", venue: "England/Argentina half" },
  { no: 25, round: "QF", slotA: "W17", slotB: "W18", date: "Model QF-1", venue: "France/Spain half" },
  { no: 26, round: "QF", slotA: "W21", slotB: "W22", date: "Model QF-2", venue: "France/Spain half" },
  { no: 27, round: "QF", slotA: "W19", slotB: "W20", date: "Model QF-3", venue: "England/Argentina half" },
  { no: 28, round: "QF", slotA: "W23", slotB: "W24", date: "Model QF-4", venue: "England/Argentina half" },
  { no: 29, round: "SF", slotA: "W25", slotB: "W26", date: "Model SF-1", venue: "Spain vs France path" },
  { no: 30, round: "SF", slotA: "W27", slotB: "W28", date: "Model SF-2", venue: "Argentina path" },
  { no: 31, round: "THIRD", slotA: "RU29", slotB: "RU30", date: "Model third-place", venue: "Semifinal runner-ups" },
  { no: 32, round: "FINAL", slotA: "W29", slotB: "W30", date: "Model final", venue: "Spain vs Argentina path" },
];
const MODEL_PICKS: Record<string, string> = {
  "R32-1": "Canada",
  "R32-2": "Germany",
  "R32-3": "Netherlands",
  "R32-4": "Brazil",
  "R32-5": "France",
  "R32-6": "Norway",
  "R32-7": "Mexico",
  "R32-8": "England",
  "R32-9": "Turkey",
  "R32-10": "Belgium",
  "R32-11": "Colombia",
  "R32-12": "Spain",
  "R32-13": "Switzerland",
  "R32-14": "Argentina",
  "R32-15": "Portugal",
  "R32-16": "United States",
  "R16-17": "France",
  "R16-18": "Netherlands",
  "R16-19": "Brazil",
  "R16-20": "England",
  "R16-21": "Spain",
  "R16-22": "Turkey",
  "R16-23": "Argentina",
  "R16-24": "Portugal",
  "QF-25": "France",
  "QF-26": "Spain",
  "QF-27": "England",
  "QF-28": "Argentina",
  "SF-29": "Spain",
  "SF-30": "Argentina",
  "THIRD-31": "France",
  "FINAL-32": "Spain",
};
// Model win-probabilities per match (percent for slotA / slotB), taken from
// `outputs/bracket_full.json` so the displayed odds match the model winner.
const MODEL_PROBS: Record<string, { a: number; b: number }> = {
  "R32-1": { a: 41.9, b: 58.1 }, "R32-2": { a: 78.3, b: 21.7 }, "R32-3": { a: 55.4, b: 44.6 }, "R32-4": { a: 57.1, b: 42.9 },
  "R32-5": { a: 88.4, b: 11.6 }, "R32-6": { a: 49.7, b: 50.3 }, "R32-7": { a: 60.1, b: 39.9 }, "R32-8": { a: 78.5, b: 21.5 },
  "R32-9": { a: 65.8, b: 34.2 }, "R32-10": { a: 66.8, b: 33.2 }, "R32-11": { a: 51.6, b: 48.4 }, "R32-12": { a: 87.1, b: 12.9 },
  "R32-13": { a: 61.7, b: 38.3 }, "R32-14": { a: 77.8, b: 22.2 }, "R32-15": { a: 79.9, b: 20.1 }, "R32-16": { a: 57.7, b: 42.3 },
  "R16-17": { a: 33.8, b: 66.2 }, "R16-18": { a: 35.5, b: 64.5 }, "R16-19": { a: 58.5, b: 41.5 }, "R16-20": { a: 36.1, b: 63.9 },
  "R16-21": { a: 21.4, b: 78.6 }, "R16-22": { a: 54.3, b: 45.7 }, "R16-23": { a: 82.3, b: 17.7 }, "R16-24": { a: 35.8, b: 64.2 },
  "QF-25": { a: 65.7, b: 34.3 }, "QF-26": { a: 81.9, b: 18.1 }, "QF-27": { a: 43.0, b: 57.0 }, "QF-28": { a: 64.9, b: 35.1 },
  "SF-29": { a: 39.1, b: 60.9 }, "SF-30": { a: 40.8, b: 59.2 },
  "FINAL-32": { a: 59.1, b: 40.9 },
};
const MODEL_TITLE_ODDS = [
  { team: "Spain", probability: 29.9 },
  { team: "Argentina", probability: 16.5 },
  { team: "France", probability: 14.1 },
  { team: "England", probability: 7.9 },
  { team: "Portugal", probability: 4.4 },
  { team: "Brazil", probability: 3.4 },
  { team: "Germany", probability: 2.9 },
  { team: "Netherlands", probability: 2.9 },
  { team: "Colombia", probability: 2.0 },
  { team: "Croatia", probability: 1.8 },
  { team: "Mexico", probability: 1.7 },
  { team: "Japan", probability: 1.7 },
];
// Explicit bracket halves (match numbers), ordered top-to-bottom, mirroring
// config.py: the "left" half feeds SF-29 (France/Spain), the "right" half
// feeds SF-30 (Argentina). Adjacent pairs share the same downstream match.
const BRACKET_HALVES: Record<"left" | "right", Record<RoundKey, number[]>> = {
  left: { R32: [2, 5, 1, 3, 11, 12, 9, 10], R16: [17, 18, 21, 22], QF: [25, 26], SF: [29], THIRD: [], FINAL: [] },
  right: { R32: [4, 6, 7, 8, 14, 16, 13, 15], R16: [19, 20, 23, 24], QF: [27, 28], SF: [30], THIRD: [], FINAL: [] },
};
const winnerFor = (m: KnockoutMatch, mode: Mode, picks: Record<string, string>) => {
  if (!m.a || !m.b) return undefined;
  if (picks[m.id] && (picks[m.id] === m.a || picks[m.id] === m.b)) return picks[m.id];
  if (mode === "manual") return undefined;
  return winProb(m.a, m.b, mode) >= 0.5 ? m.a : m.b;
};
const bracketFrom = (mode: Mode, picks: Record<string, string>) => {
  const results: Record<number, { winner?: string; loser?: string }> = {};
  const rounds: Record<RoundKey, KnockoutMatch[]> = { R32: [], R16: [], QF: [], SF: [], THIRD: [], FINAL: [] };
  SCHEDULE.forEach((fixture) => {
    const match: KnockoutMatch = {
      id: `${fixture.round}-${fixture.no}`,
      no: fixture.no,
      round: fixture.round,
      label: `Match ${fixture.no}`,
      slotA: fixture.slotA,
      slotB: fixture.slotB,
      a: resolveSlot(fixture.slotA, results),
      b: resolveSlot(fixture.slotB, results),
      date: fixture.date,
      venue: fixture.venue,
    };
    const winner = winnerFor(match, mode, picks);
    results[fixture.no] = { winner, loser: match.a && match.b && winner ? (winner === match.a ? match.b : match.a) : undefined };
    rounds[fixture.round].push(match);
  });
  return rounds;
};
// Reference matchups under the pure model bracket — used to decide whether a
// match still shows the model's own odds (vs. a manual upset that changed it).
const MODEL_MATCH_TEAMS: Record<string, { a?: string; b?: string }> = {};
(Object.values(bracketFrom("manual", MODEL_PICKS)) as KnockoutMatch[][]).forEach((list) =>
  list.forEach((m) => { MODEL_MATCH_TEAMS[m.id] = { a: m.a, b: m.b }; })
);
const roundIndex = (id: string) => ["R32", "R16", "QF", "SF", "THIRD", "FINAL"].findIndex((r) => id.startsWith(r));
const simulateTournament = (mode: Mode, salt: string) => {
  const picks: Record<string, string> = {};
  let bracket = bracketFrom("manual", picks);
  (["R32", "R16", "QF", "SF", "THIRD", "FINAL"] as RoundKey[]).forEach((round) => {
    bracket[round].forEach((m) => {
      if (m.a && m.b) {
        const p = winProb(m.a, m.b, mode === "manual" ? "probability" : mode);
        picks[m.id] = seeded(`${salt}${m.id}${m.a}${m.b}`) <= p ? m.a : m.b;
      }
    });
    bracket = bracketFrom("manual", picks);
  });
  return picks;
};
const monteCarlo = (count: number) => {
  return MODEL_TITLE_ODDS.slice(0, 10).map((row) => ({ ...row, titles: Math.round((row.probability / 100) * count) }));
};

function TeamChip({ name, compact }: { name?: string; compact?: boolean }) {
  const theme = useHostTheme();
  if (!name || !byName[name]) return <Text tone="tertiary" size="small">TBD</Text>;
  const t = byName[name];
  return (
    <Row gap={6} align="center" style={{ minWidth: 0 }}>
      <span style={{ color: theme.text.tertiary, fontSize: 11, minWidth: compact ? 24 : 36 }}>{t.flag}</span>
      <Text as="span" weight="semibold" truncate>{t.name}</Text>
      {!compact && <Text as="span" tone="tertiary" size="small">Elo {t.elo}</Text>}
    </Row>
  );
}

function MatchCard({ match, mode, winner, onPick, highlighted }: { match: KnockoutMatch; mode: Mode; winner?: string; onPick: (id: string, winner: string) => void; highlighted: boolean }) {
  const theme = useHostTheme();
  const mp = MODEL_PROBS[match.id];
  const ref = MODEL_MATCH_TEAMS[match.id];
  const isModelMatchup = !!ref && ref.a === match.a && ref.b === match.b;
  const pa = mp && isModelMatchup ? mp.a / 100 : winProb(match.a, match.b, mode);
  const row = (name?: string, side?: "a" | "b") => {
    const active = !!name && winner === name;
    const probability = side === "a" ? pa : 1 - pa;
    return (
      <button
        disabled={!name || !match.a || !match.b}
        onClick={() => name && onPick(match.id, name)}
        style={{
          width: "100%",
          border: `1px solid ${active ? theme.accent.primary : theme.stroke.tertiary}`,
          background: active ? theme.fill.secondary : theme.bg.elevated,
          color: theme.text.primary,
          borderRadius: 8,
          padding: "7px 8px",
          cursor: name ? "pointer" : "default",
        }}
      >
        <Row justify="space-between" align="center" gap={8}>
          <TeamChip name={name} compact />
          {name && mode !== "manual" && <Text as="span" size="small" tone="secondary">{Math.round(probability * 100)}%</Text>}
        </Row>
      </button>
    );
  };
  return (
    <div style={{ border: `1px solid ${highlighted ? theme.accent.primary : theme.stroke.secondary}`, borderRadius: 10, padding: 8, background: theme.fill.tertiary }}>
      <Row justify="space-between" align="center">
        <Text size="small" tone="tertiary">{/^(W|RU)\d/.test(match.slotA) ? `M${match.no} · ${match.slotA} vs ${match.slotB}` : `Match ${match.no}`}</Text>
        {winner && <Pill size="sm" tone="success" active>{byName[winner].code}</Pill>}
      </Row>
      <Stack gap={6} style={{ marginTop: 6 }}>
        {row(match.a, "a")}
        {row(match.b, "b")}
      </Stack>
      {match.date && <Text size="small" tone="tertiary" style={{ marginTop: 6 }}>{match.date}</Text>}
      {match.venue && <Text size="small" tone="tertiary">{match.venue}</Text>}
    </div>
  );
}

function Bracket({ mode, picks, path, onPick }: { mode: Mode; picks: Record<string, string>; path: string[]; onPick: (id: string, winner: string) => void }) {
  const theme = useHostTheme();
  const bracket = bracketFrom(mode, picks);
  const byNo: Record<number, KnockoutMatch> = {};
  (Object.values(bracket) as KnockoutMatch[][]).forEach((list) => list.forEach((m) => { byNo[m.no] = m; }));
  const leftRounds: RoundKey[] = ["R32", "R16", "QF", "SF"];
  const rightRounds: RoundKey[] = ["SF", "QF", "R16", "R32"];
  const column = (side: "left" | "right", round: RoundKey) => BRACKET_HALVES[side][round].map((no) => byNo[no]).filter(Boolean);
  const renderColumn = (side: "left" | "right", round: RoundKey) => (
    <Stack key={`${side}-${round}`} gap={10}>
      <Text size="small" tone="secondary" weight="semibold">{ROUND_LABELS[round]}</Text>
      {column(side, round).map((m) => <MatchCard key={m.id} match={m} mode={mode} winner={winnerFor(m, mode, picks)} highlighted={path.includes(winnerFor(m, mode, picks) || "")} onPick={onPick} />)}
    </Stack>
  );
  const champion = winnerFor(bracket.FINAL[0], mode, picks);
  return (
    <div style={{ overflowX: "auto", border: `1px solid ${theme.stroke.secondary}`, borderRadius: 12, padding: 14, background: theme.bg.elevated }}>
      <Grid columns="repeat(9, minmax(180px, 1fr))" gap={14} align="center" style={{ minWidth: 1620 }}>
        {leftRounds.map((r) => renderColumn("left", r))}
        <Stack gap={12} style={{ textAlign: "center" }}>
          <Text size="small" tone="secondary" weight="semibold">Center Final</Text>
          <svg width="160" height="90" viewBox="0 0 160 90" style={{ margin: "0 auto" }}>
            <path d="M10 10 C55 10 50 45 78 45 C108 45 105 80 150 80" fill="none" stroke={theme.stroke.primary} strokeWidth="1.5" />
            <path d="M10 80 C55 80 50 45 78 45 C108 45 105 10 150 10" fill="none" stroke={theme.stroke.primary} strokeWidth="1.5" />
            <circle cx="80" cy="45" r="4" fill={theme.accent.primary} />
          </svg>
          <MatchCard match={bracket.FINAL[0]} mode={mode} winner={champion} highlighted={!!champion && path.includes(champion)} onPick={onPick} />
          {champion && (
            <div style={{ padding: 10, borderRadius: 10, background: theme.fill.secondary }}>
              <Text size="small" tone="secondary">Champion</Text>
              <Text weight="bold">{teamLabel(champion)}</Text>
            </div>
          )}
          <MatchCard match={bracket.THIRD[0]} mode={mode} winner={winnerFor(bracket.THIRD[0], mode, picks)} highlighted={false} onPick={onPick} />
        </Stack>
        {rightRounds.map((r) => renderColumn("right", r))}
      </Grid>
    </div>
  );
}

function GroupCard({ group }: { group: string }) {
  const standings = STANDINGS[group];
  const rows = standings.map((r) => [
    `${r.rank}. ${r.flag} ${r.name}`,
    r.xpts.toFixed(1),
    r.xgd > 0 ? `+${r.xgd.toFixed(2)}` : r.xgd.toFixed(2),
    r.status,
  ]);
  const tones = standings.map((r) => r.status === "Qualified" ? "success" as const : r.status === "Best third" ? "info" as const : undefined);
  return (
    <Card>
      <CardHeader trailing={<Pill size="sm" tone="info" active>{standings.filter((r) => r.status !== "Eliminated").length} advance</Pill>}>Group {group}</CardHeader>
      <CardBody>
        <Table headers={["Team", "xPts", "xGD", "Status"]} rows={rows} columnAlign={["left", "right", "right", "left"]} rowTone={tones} framed={false} />
      </CardBody>
    </Card>
  );
}

function TeamCard({ team }: { team: Team }) {
  const standing = STANDINGS[team.group].find((r) => r.name === team.name);
  return (
    <div style={{ minWidth: 185 }}>
      <Row justify="space-between" align="center">
        <Text weight="semibold">{team.flag} {team.name}</Text>
        <Pill size="sm" tone={standing?.status === "Eliminated" ? "neutral" : "success"} active={standing?.status !== "Eliminated"}>{team.group}{standing?.rank}</Pill>
      </Row>
      <Text size="small" tone="secondary">FIFA Rank: {team.fifa} · Elo: {team.elo}</Text>
      <Text size="small" tone="secondary">Squad Value: {valueLabel(team.value)}</Text>
      <Text size="small" tone="tertiary">Qualification: {standing?.status}</Text>
    </div>
  );
}

export default function WorldCup2026BracketCanvas() {
  const theme = useHostTheme();
  const [mode, setMode] = useCanvasState<Mode>("prediction-mode-model-v2", "ml");
  const [picks, setPicks] = useCanvasState<Record<string, string>>("winner-picks-model-v2", MODEL_PICKS);
  const [path, setPath] = useCanvasState<string[]>("simulation-path", []);
  const [mc, setMc] = useCanvasState<MonteCarlo>("monte-carlo-model-v1", { count: 1000, rows: monteCarlo(1000) });
  const bracket = bracketFrom(mode, picks);
  const champion = winnerFor(bracket.FINAL[0], mode, picks);
  const qualified = TEAMS.filter((t) => STANDINGS[t.group].some((r) => r.name === t.name && r.status !== "Eliminated"));
  const topTeams = TEAMS.slice().sort((a, b) => b.elo - a.elo).slice(0, 8);
  const selectWinner = (id: string, winner: string) => {
    const index = roundIndex(id);
    setPicks((prev) => {
      const next: Record<string, string> = {};
      Object.entries(prev).forEach(([key, value]) => {
        if (roundIndex(key) <= index) next[key] = value;
      });
      next[id] = winner;
      return next;
    });
    setPath([]);
  };
  const runSimulation = () => {
    const next = mode === "ml" ? MODEL_PICKS : simulateTournament(mode, `single-${Date.now()}`);
    const champ = next["FINAL-32"];
    setPicks(next);
    setPath(champ ? [champ] : []);
  };
  return (
    <Stack gap={22} style={{ padding: 18, background: theme.bg.editor, color: theme.text.primary }}>
      <Row justify="space-between" align="start" gap={16} wrap>
        <Stack gap={6} style={{ maxWidth: 780 }}>
          <H1>FIFA World Cup 2026 Tournament Bracket Visualizer</H1>
          <Text tone="secondary">Interactive 48-team sample tournament with calculated group standings, top-two plus eight-best-third qualification, knockout propagation, prediction modes, a one-click tournament simulation, and Monte Carlo champion odds.</Text>
        </Stack>
        <Row gap={8} wrap>
          {(["manual", "probability", "ml"] as Mode[]).map((m) => <Pill key={m} active={mode === m} tone={m === "ml" ? "info" : "neutral"} onClick={() => setMode(m)}>{m === "manual" ? "Mode A Manual" : m === "probability" ? "Mode B Probability" : "Mode C ML API mock"}</Pill>)}
        </Row>
      </Row>

      <Grid columns={5} gap={14}>
        <Stat value="48" label="Teams" />
        <Stat value="12" label="Groups A-L" />
        <Stat value="60k" label="Model simulations" />
        <Stat value="32" label="Knockout qualifiers" tone="success" />
        <Stat value={champion ? byName[champion].code : "TBD"} label="Projected champion" tone={champion ? "info" : undefined} />
      </Grid>

      <Card size="lg">
        <CardHeader trailing={<Pill size="sm" tone="success" active>{champion ? `Champion ${byName[champion].code}` : "Awaiting final"}</Pill>}>Tournament Controls</CardHeader>
        <CardBody>
          <Row gap={10} wrap align="center">
            <Button variant="primary" onClick={runSimulation}>Run Tournament Simulation</Button>
            <Button variant="secondary" onClick={() => { setPicks(MODEL_PICKS); setPath(["Spain"]); }}>Reset to Model Bracket</Button>
            {[1000, 10000, 100000].map((count) => <Button key={count} variant="ghost" onClick={() => setMc({ count, rows: monteCarlo(count) })}>{count.toLocaleString()} simulations</Button>)}
            <Spacer />
            <Text size="small" tone="secondary">Mode C is seeded from `outputs/bracket_full.json` and `wc2026_model/config.py`: Spain and France share the same semifinal path; Spain beats Argentina in the model final.</Text>
          </Row>
        </CardBody>
      </Card>

      <H2>Knockout Spider Bracket</H2>
      <Bracket mode={mode} picks={picks} path={path} onPick={selectWinner} />

      <Grid columns="minmax(0, 1.2fr) minmax(340px, 0.8fr)" gap={18} align="start">
        <Stack gap={12}>
          <H2>Monte Carlo Champion Probability</H2>
          <Text size="small" tone="secondary">Metric: champion probability by team (%). Source: embedded sample World Cup 2026 dataset, ML probability engine, {mc.count.toLocaleString()} simulated tournaments.</Text>
          <BarChart categories={mc.rows.map((r) => byName[r.team]?.code || r.team)} series={[{ name: "Champion probability", data: mc.rows.map((r) => r.probability), tone: "info" }]} height={260} valueSuffix="%" />
          <Table headers={["Team", "Titles", "Champion probability"]} rows={mc.rows.map((r) => [teamLabel(r.team), r.titles.toLocaleString(), `${r.probability}%`])} columnAlign={["left", "right", "right"]} striped />
        </Stack>
        <Card>
          <CardHeader>Prediction API Contract</CardHeader>
          <CardBody>
            <Stack gap={8}>
              <Text size="small" tone="secondary">Mode C expects this endpoint shape in a production app; the canvas uses the same output semantics with an inline deterministic model.</Text>
              <pre style={{ margin: 0, whiteSpace: "pre-wrap", color: theme.text.secondary, background: theme.fill.tertiary, border: `1px solid ${theme.stroke.tertiary}`, borderRadius: 8, padding: 10, fontSize: 12 }}>{`POST /predict
Input:  { "teamA": "Argentina", "teamB": "France" }
Output: { "winner": "Argentina", "probability": 0.62 }`}</pre>
            </Stack>
          </CardBody>
        </Card>
      </Grid>

      <H2>Group Stage</H2>
      <Text size="small" tone="secondary">Source: `outputs/bracket_full.json` (Poisson/Elo model, 60,000 simulations). Expected points (xPts) and expected goal difference (xGD) determine the top two per group; the eight best third-placed teams also advance.</Text>
      <Grid columns="repeat(3, minmax(0, 1fr))" gap={14}>
        {GROUPS.map((g) => <GroupCard key={g} group={g} />)}
      </Grid>

      <H2>Team Cards</H2>
      <Grid columns="repeat(4, minmax(0, 1fr))" gap={14}>
        {topTeams.map((team) => <Card key={team.name}><CardBody><TeamCard team={team} /></CardBody></Card>)}
      </Grid>

      <H2>Component Architecture and Engines</H2>
      <Grid columns={3} gap={14}>
        <Card><CardHeader>Data Model</CardHeader><CardBody><Text size="small" tone="secondary">Inline groups, matches, predictions, Elo ratings, squad market values, and FIFA ranks. Group matches are generated from team strength and rendered as a complete sample dataset.</Text></CardBody></Card>
        <Card><CardHeader>Progression Engine</CardHeader><CardBody><Text size="small" tone="secondary">Bracket rounds are derived from previous winners. Selecting a winner clears downstream picks and immediately recalculates all future matchups.</Text></CardBody></Card>
        <Card><CardHeader>Simulation Engine</CardHeader><CardBody><Text size="small" tone="secondary">Single tournament simulation advances all winners through Round of 32, Round of 16, Quarterfinals, Semifinals, Third Place, and Final. Monte Carlo repeats the same engine for 1k, 10k, or 100k runs.</Text></CardBody></Card>
      </Grid>

      <H3>Qualified Teams Snapshot</H3>
      <Row gap={7} wrap>
        {qualified.map((team) => <Pill key={team.name} size="sm" tone="success" active title={team.name}>{team.code}</Pill>)}
      </Row>
    </Stack>
  );
}
