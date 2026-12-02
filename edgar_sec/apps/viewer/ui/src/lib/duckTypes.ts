/**
 * DuckDB type-string forms for the schema UI: `shortType` is the compact
 * badge label (the full string stays one hover away in the badge title),
 * `hasTypeArgs` decides whether the badge opens the detail popup, and
 * `prettyType` is that popup's indented rendering. Types are parsed, not
 * regex-trimmed: argument lists nest (STRUCT of MAP of LIST ...), and only a
 * nesting-aware split keeps the head and the arguments straight.
 */

const ALIASES: Record<string, string> = {
  "TIMESTAMP WITH TIME ZONE": "TIMESTAMPTZ",
  "TIME WITH TIME ZONE": "TIMETZ",
  "DOUBLE PRECISION": "DOUBLE",
};

/** Multi-word heads the field-name split must never mistake for a field. */
const MULTI_WORD_HEADS = Object.keys(ALIASES);

/** Heads whose argument lists hold nested types rather than scalar params. */
const COMPOSITE_HEADS = new Set(["STRUCT", "MAP", "UNION", "LIST", "ARRAY"]);

interface TypeNode {
  /** Struct field name when this node is a named member of a STRUCT. */
  field?: string;
  head: string;
  /** Argument text for scalar-parameter heads (DECIMAL(18, 4) and kin). */
  params?: string;
  args?: TypeNode[];
  arrayDims: number;
}

function splitTopLevel(text: string): string[] {
  const parts: string[] = [];
  let depth = 0;
  let start = 0;
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === "'") quoted = false;
    } else if (ch === "'") {
      quoted = true;
    } else if (ch === "(" || ch === "[") {
      depth++;
    } else if (ch === ")" || ch === "]") {
      depth--;
    } else if (ch === "," && depth === 0) {
      parts.push(text.slice(start, i).trim());
      start = i + 1;
    }
  }
  parts.push(text.slice(start).trim());
  return parts.filter((part) => part.length > 0);
}

/** Index of the `)` closing the `(` at `open`, or -1 when unbalanced. */
function matchingParen(text: string, open: number): number {
  let depth = 0;
  let quoted = false;
  for (let i = open; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === "'") quoted = false;
    } else if (ch === "(") {
      depth++;
    } else if (ch === ")") {
      depth--;
      if (depth === 0) return i;
    }
  }
  return -1;
}

function parseNode(text: string): TypeNode {
  let rest = text.trim();

  // Array dimensions trail the whole type, arguments included: STRUCT(...)[].
  let arrayDims = 0;
  while (rest.endsWith("[]")) {
    arrayDims++;
    rest = rest.slice(0, -2).trim();
  }

  const open = rest.indexOf("(");
  const headText = (open === -1 ? rest : rest.slice(0, open)).trim().toUpperCase();
  if (open === -1 && MULTI_WORD_HEADS.includes(headText)) {
    return { head: headText, arrayDims };
  }

  // A STRUCT member may carry a field name: bare, "double-quoted", or `backticked`.
  // The split applies only when a type follows the name — a lone head word is
  // the type itself, and a multi-word head is protected above.
  let field: string | undefined;
  if (open !== 0) {
    const fieldMatch = /^("(?:[^"]+)"|`(?:[^`]+)`|[A-Za-z_][A-Za-z0-9_$]*)\s+([\s\S]+)$/.exec(rest);
    if (fieldMatch && !MULTI_WORD_HEADS.some((head) => headText.startsWith(head))) {
      field = fieldMatch[1];
      rest = fieldMatch[2].trim();
    }
  }

  const paren = rest.indexOf("(");
  if (paren === -1) {
    return { field, head: rest.toUpperCase(), arrayDims };
  }
  const close = matchingParen(rest, paren);
  const head = rest.slice(0, paren).trim().toUpperCase();
  const inner = close === -1 ? rest.slice(paren + 1) : rest.slice(paren + 1, close);
  if (COMPOSITE_HEADS.has(head)) {
    return { field, head, args: splitTopLevel(inner).map(parseNode), arrayDims };
  }
  return { field, head, params: splitTopLevel(inner).join(", "), arrayDims };
}

function shortNode(node: TypeNode): string {
  const base = ALIASES[node.head] ?? node.head;
  return base + "[]".repeat(node.arrayDims);
}

function prettyNode(node: TypeNode, indent: number): string {
  const pad = "  ".repeat(indent);
  const name = node.field ? `${node.field} ` : "";
  const suffix = "[]".repeat(node.arrayDims);
  if (node.args) {
    const lines = node.args.map((arg) => `${pad}  ${prettyNode(arg, indent + 1)}`);
    return `${name}${node.head}(\n${lines.join(",\n")}\n${pad})${suffix}`;
  }
  if (node.params !== undefined) {
    return `${name}${node.head}(${node.params})${suffix}`;
  }
  return `${name}${ALIASES[node.head] ?? node.head}${suffix}`;
}

/** True when the type carries an argument list or an array dimension. */
export function hasTypeArgs(duckdbType: string): boolean {
  const node = parseNode(duckdbType);
  return node.args !== undefined || node.params !== undefined || node.arrayDims > 0;
}

/** Compact badge form: the head name (plus array marks), arguments elided. */
export function shortType(duckdbType: string): string {
  return shortNode(parseNode(duckdbType));
}

/** Indented multi-line rendering for composite types; scalars pass through. */
export function prettyType(duckdbType: string): string {
  return prettyNode(parseNode(duckdbType), 0);
}
