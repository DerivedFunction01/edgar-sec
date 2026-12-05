/**
 * Regex-classed SQL tokenizer for the console's highlight overlay. The
 * overlay renders the tokens in place of the textarea text, so the token
 * texts must concatenate back to the input exactly — every character lands
 * in some token, whitespace included (as `plain`). Kinds map one-to-one to
 * the `.tok-*` classes in the console stylesheet.
 */

export type SqlTokenKind =
  | "keyword"
  | "string"
  | "number"
  | "comment"
  | "function"
  | "type"
  | "operator"
  | "punctuation"
  | "plain";

export interface SqlToken {
  kind: SqlTokenKind;
  text: string;
}

const KEYWORDS = new Set([
  "ALL",
  "AND",
  "AS",
  "ASC",
  "BETWEEN",
  "BY",
  "CASE",
  "CREATE",
  "CROSS",
  "DELETE",
  "DESC",
  "DISTINCT",
  "DROP",
  "ELSE",
  "END",
  "EXCEPT",
  "EXISTS",
  "FROM",
  "FULL",
  "GROUP",
  "HAVING",
  "IN",
  "INNER",
  "INSERT",
  "INTERSECT",
  "INTO",
  "IS",
  "JOIN",
  "LEFT",
  "LIKE",
  "ILIKE",
  "LIMIT",
  "NOT",
  "NULL",
  "NULLS",
  "OFFSET",
  "ON",
  "OR",
  "ORDER",
  "OUTER",
  "RECURSIVE",
  "RIGHT",
  "SELECT",
  "SET",
  "TABLE",
  "THEN",
  "UNION",
  "UPDATE",
  "VALUES",
  "VIEW",
  "WHEN",
  "WHERE",
  "WITH",
]);

const TYPES = new Set([
  "BIGINT",
  "BLOB",
  "BOOLEAN",
  "BOOL",
  "CHAR",
  "DATE",
  "DECIMAL",
  "DOUBLE",
  "ENUM",
  "FLOAT",
  "HUGEINT",
  "INTEGER",
  "INT",
  "INTERVAL",
  "JSON",
  "LIST",
  "MAP",
  "NUMERIC",
  "REAL",
  "SMALLINT",
  "STRING",
  "STRUCT",
  "TEXT",
  "TIME",
  "TIMESTAMP",
  "TIMESTAMPTZ",
  "TINYINT",
  "UBIGINT",
  "UINTEGER",
  "UUID",
  "VARCHAR",
]);

const OPERATORS = [
  "<=",
  ">=",
  "<>",
  "!=",
  "||",
  "::",
  "->>",
  "->",
  ":=",
  "=",
  "<",
  ">",
  "+",
  "-",
  "*",
  "/",
  "%",
];

const WORD = /^[A-Za-z_][A-Za-z0-9_$]*/;
const NUMBER = /^(?:0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)/;

export function tokenizeSql(sql: string): SqlToken[] {
  const tokens: SqlToken[] = [];
  const push = (kind: SqlTokenKind, text: string) => {
    if (text) tokens.push({ kind, text });
  };

  let i = 0;
  while (i < sql.length) {
    const rest = sql.slice(i);
    const ch = sql[i];

    if (ch === "-" && sql[i + 1] === "-") {
      const end = rest.indexOf("\n");
      const text = end === -1 ? rest : rest.slice(0, end);
      push("comment", text);
      i += text.length;
      continue;
    }
    if (ch === "/" && sql[i + 1] === "*") {
      const end = rest.indexOf("*/");
      const text = end === -1 ? rest : rest.slice(0, end + 2);
      push("comment", text);
      i += text.length;
      continue;
    }
    if (ch === "'" || ch === '"' || ch === "`") {
      // '' and "" are escaped quotes inside their own literal form.
      let j = i + 1;
      while (j < sql.length) {
        if (sql[j] === ch) {
          if (sql[j + 1] === ch) {
            j += 2;
            continue;
          }
          j++;
          break;
        }
        j++;
      }
      push("string", sql.slice(i, j));
      i = j;
      continue;
    }
    if (/\s/.test(ch)) {
      const text = /^\s+/.exec(rest)![0];
      push("plain", text);
      i += text.length;
      continue;
    }
    const number = NUMBER.exec(rest);
    if (number && /[0-9.]/.test(ch)) {
      push("number", number[0]);
      i += number[0].length;
      continue;
    }
    const word = WORD.exec(rest);
    if (word) {
      const upper = word[0].toUpperCase();
      const followedByParen = sql[i + word[0].length] === "(";
      if (KEYWORDS.has(upper)) push("keyword", word[0]);
      else if (TYPES.has(upper)) push("type", word[0]);
      else if (followedByParen) push("function", word[0]);
      else push("plain", word[0]);
      i += word[0].length;
      continue;
    }
    const operator = OPERATORS.find((candidate) => rest.startsWith(candidate));
    if (operator) {
      push("operator", operator);
      i += operator.length;
      continue;
    }
    if ("(),;.".includes(ch)) {
      push("punctuation", ch);
      i++;
      continue;
    }
    push("plain", ch);
    i++;
  }
  return tokens;
}
