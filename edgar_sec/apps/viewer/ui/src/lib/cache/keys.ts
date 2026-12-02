/**
 * Cache key grammar for the viewer's persistent payload cache. Every key is
 * `<family>:<dataset id>:<revision>:...` — the family prefix is what
 * `recordRevisions` in `api.ts` prunes by when a listing revision moves, so
 * the prefix shape is a contract, not a detail.
 */

/** Structural subset of `ColumnFilter` (api.ts) the rows key needs. */
export interface RowsKeyFilter {
  column: string;
  op: string;
  value?: string;
}

export function metaKey(id: string, revision: string, kind: string): string {
  return `meta:${id}:${revision}:${kind}`;
}

/**
 * Rows windows are offset-independent (one entry serves every page of a
 * view), so the key carries the view identity only: sort, direction, and
 * the filter set in declaration order.
 */
export function rowsKey(
  id: string,
  revision: string,
  sort?: string,
  dir?: "asc" | "desc",
  filters?: readonly RowsKeyFilter[],
): string {
  const filterPart = (filters ?? [])
    .map((filter) => `${filter.column}:${filter.op}:${filter.value ?? ""}`)
    .join(",");
  return `rows:${id}:${revision}:${sort ?? ""}:${dir ?? ""}:${filterPart}`;
}

export function sqlKey(id: string, revision: string, query: string): string {
  return `sql:${id}:${revision}:${query}`;
}
