/**
 * Persistent payload cache behind `api.ts`'s revision gating. Entries live
 * in IndexedDB (an in-memory map stands in where IndexedDB is unavailable),
 * are admitted per-entry by `MAX_ENTRY_BYTES`, and are evicted
 * least-recently-read once the store passes `MAX_TOTAL_BYTES` — `touch` is
 * what keeps a served entry recent. Payloads are the JSON shapes the API
 * returned; the store treats them as opaque.
 */

export interface CacheEntry {
  key: string;
  kind: string;
  revision: string;
  payload: unknown;
  bytes: number;
  storedAt: number;
  lastReadAt: number;
}

export interface CacheStore {
  get(key: string): Promise<CacheEntry | null>;
  getByKeyPrefix(prefix: string): Promise<CacheEntry | null>;
  put(entry: CacheEntry): Promise<void>;
  touch(key: string): Promise<void>;
  deleteByPrefix(prefix: string): Promise<void>;
}

/** Largest single payload the cache admits (8 MiB of JSON). */
export const MAX_ENTRY_BYTES = 8 * 1024 * 1024;

/** Whole-store budget; eviction by `lastReadAt` enforces it on `put`. */
const MAX_TOTAL_BYTES = 128 * 1024 * 1024;

const DB_NAME = "edgar-viewer-cache";
const STORE_NAME = "entries";

/** UTF-8 size of the payload's JSON form; unserializable counts as infinite. */
export function estimateBytes(payload: unknown): number {
  try {
    const json = JSON.stringify(payload);
    if (json === undefined) return 0;
    return new TextEncoder().encode(json).length;
  } catch {
    return Number.MAX_SAFE_INTEGER;
  }
}

function freshest(entries: CacheEntry[]): CacheEntry | null {
  let best: CacheEntry | null = null;
  for (const entry of entries) {
    if (
      best === null ||
      entry.storedAt > best.storedAt ||
      (entry.storedAt === best.storedAt && entry.lastReadAt > best.lastReadAt)
    ) {
      best = entry;
    }
  }
  return best;
}

class MemoryCacheStore implements CacheStore {
  private readonly entries = new Map<string, CacheEntry>();

  async get(key: string): Promise<CacheEntry | null> {
    return this.entries.get(key) ?? null;
  }

  async getByKeyPrefix(prefix: string): Promise<CacheEntry | null> {
    return freshest([...this.entries.values()].filter((entry) => entry.key.startsWith(prefix)));
  }

  async put(entry: CacheEntry): Promise<void> {
    this.entries.set(entry.key, entry);
    await this.evict(entry.key);
  }

  async touch(key: string): Promise<void> {
    const entry = this.entries.get(key);
    if (entry) this.entries.set(key, { ...entry, lastReadAt: Date.now() });
  }

  async deleteByPrefix(prefix: string): Promise<void> {
    for (const key of [...this.entries.keys()]) {
      if (key.startsWith(prefix)) this.entries.delete(key);
    }
  }

  private async evict(keepKey: string): Promise<void> {
    let total = [...this.entries.values()].reduce((sum, entry) => sum + entry.bytes, 0);
    if (total <= MAX_TOTAL_BYTES) return;
    const byAge = [...this.entries.values()]
      .filter((entry) => entry.key !== keepKey)
      .sort((a, b) => a.lastReadAt - b.lastReadAt);
    for (const victim of byAge) {
      if (total <= MAX_TOTAL_BYTES) break;
      this.entries.delete(victim.key);
      total -= victim.bytes;
    }
  }
}

class IndexedDbCacheStore implements CacheStore {
  private dbPromise: Promise<IDBDatabase> | null = null;
  private readonly fallback = new MemoryCacheStore();

  private db(): Promise<IDBDatabase> {
    if (!this.dbPromise) {
      this.dbPromise = new Promise((resolve, reject) => {
        const request = indexedDB.open(DB_NAME, 1);
        request.onupgradeneeded = () => {
          request.result.createObjectStore(STORE_NAME, { keyPath: "key" });
        };
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
    }
    return this.dbPromise;
  }

  private async transact<T>(
    mode: IDBTransactionMode,
    run: (store: IDBObjectStore) => IDBRequest<T>,
  ): Promise<T> {
    const db = await this.db();
    return new Promise((resolve, reject) => {
      const request = run(db.transaction(STORE_NAME, mode).objectStore(STORE_NAME));
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  /** IndexedDB can be present but unusable (private modes); degrade, never throw. */
  private async guard<T>(op: (store: CacheStore) => Promise<T>, memory: () => Promise<T>) {
    try {
      return await op(this.idbOps);
    } catch {
      return memory();
    }
  }

  private readonly idbOps: CacheStore = {
    get: async (key) => (await this.transact("readonly", (s) => s.get(key))) ?? null,
    getByKeyPrefix: async (prefix) => {
      const all = await this.transact("readonly", (s) => s.getAll());
      return freshest(all.filter((entry) => entry.key.startsWith(prefix)));
    },
    put: async (entry) => {
      await this.transact("readwrite", (s) => s.put(entry));
      const all = await this.transact("readonly", (s) => s.getAll());
      let total = all.reduce((sum, item) => sum + item.bytes, 0);
      if (total <= MAX_TOTAL_BYTES) return;
      const byAge = all
        .filter((item) => item.key !== entry.key)
        .sort((a, b) => a.lastReadAt - b.lastReadAt);
      for (const victim of byAge) {
        if (total <= MAX_TOTAL_BYTES) break;
        await this.transact("readwrite", (s) => s.delete(victim.key));
        total -= victim.bytes;
      }
    },
    touch: async (key) => {
      const entry = await this.idbOps.get(key);
      if (entry) {
        await this.transact("readwrite", (s) => s.put({ ...entry, lastReadAt: Date.now() }));
      }
    },
    deleteByPrefix: async (prefix) => {
      const all = await this.transact("readonly", (s) => s.getAll());
      for (const entry of all) {
        if (entry.key.startsWith(prefix)) {
          await this.transact("readwrite", (s) => s.delete(entry.key));
        }
      }
    },
  };

  get(key: string): Promise<CacheEntry | null> {
    return this.guard(
      (s) => s.get(key),
      () => this.fallback.get(key),
    );
  }

  getByKeyPrefix(prefix: string): Promise<CacheEntry | null> {
    return this.guard(
      (s) => s.getByKeyPrefix(prefix),
      () => this.fallback.getByKeyPrefix(prefix),
    );
  }

  put(entry: CacheEntry): Promise<void> {
    return this.guard(
      (s) => s.put(entry),
      () => this.fallback.put(entry),
    );
  }

  touch(key: string): Promise<void> {
    return this.guard(
      (s) => s.touch(key),
      () => this.fallback.touch(key),
    );
  }

  deleteByPrefix(prefix: string): Promise<void> {
    return this.guard(
      (s) => s.deleteByPrefix(prefix),
      () => this.fallback.deleteByPrefix(prefix),
    );
  }
}

export const cache: CacheStore =
  typeof indexedDB === "undefined" ? new MemoryCacheStore() : new IndexedDbCacheStore();
