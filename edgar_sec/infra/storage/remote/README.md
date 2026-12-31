# `edgar_sec/infra/storage/remote` — a snapshot DAG whose objects live elsewhere

A remote catalog root lets a consumer read a published snapshot DAG that is
held by an external store instead of a local snapshots directory: the catalog
index is fetched once into a local cache, parts are pruned through the index,
and only the pruned parts are fetched, so a ranged lookup moves the index plus
the parts covering the range rather than the whole snapshot.

## Purpose

One resolver core, `RemoteCatalogRoot`, materializes a provider-held DAG into
a local snapshots-root cache. Providers are interchangeable implementations of
the fetch-by-path protocol in `provider.py`: `local.py` serves a plain
directory (restore-from-disk and offline tests), and `huggingface.py` serves a
Hugging Face dataset repository (kind `huggingface`) and a Hugging Face
storage bucket (kind `huggingface-bucket`). `factory.py` builds a root from the
`storage.remote_root` settings group.

## Contracts

- **The core names no provider, store, or location.** Provider kind, locator,
  revision, branch, cache root, and token all arrive through the settings
  registry (`storage.remote_root.*`); the resolver logic contains none of
  them, and a new store is a new provider implementation, not a core change.
- **Fetched parts are verified exactly like local parts.** A part enters the
  cache only at its catalog-relative path, and resolution checks the
  catalog-recorded sha256 before returning the path, so a corrupted fetch is
  rejected with the same digest-mismatch failure a local store raises.
- **A verified cache entry is never re-fetched.** A part already in the cache
  whose digest matches the catalog is served from disk; the index is fetched
  once per root instance.
- **Fetch failures name the provider and the path.** Providers raise
  `RemoteFetchError` carrying both, and no provider failure is swallowed into
  an empty result.
- **Vendor SDKs stay optional and lazy.** `huggingface_hub` is imported inside
  the provider's fetch, so importing this package never requires it; a missing
  SDK surfaces as a `RemoteFetchError` naming the provider and path.

## Deliberate gaps

- **No index refresh or cache eviction.** The index is fetched when absent and
  trusted for the life of the process; a republished remote catalog is picked
  up by clearing the cache directory, not by this package.
- **No listing or existence protocol.** Providers expose fetch only; the
  catalog index is the sole directory the resolver consults, so a store that
  cannot fetch a named object by path cannot serve as a remote root.
- **Buckets carry no revision.** A storage bucket is unversioned, so the
  bucket provider ignores the settings group's revision; a fetch reads the
  bucket's current object, and the resolver's digest check is what pins the
  bytes a catalog part may enter the cache with.
