# What to investigate

- Chart or report preparation. Count repeated formatter construction, parsing and scans. Try one formatter per batch with identical locale, timezone and options. Test empty, typical and large batches, date boundaries and mixed settings. Compare every label and order. Measure rendering separately.
- WordPress listings. Trace SQL and callback counts as rows grow. Try bulk priming only needed data or replacing repeated scans with keyed lookups. Check memory, pagination, filters, multisite boundaries and cold/warm caches. Confirm a repeated API call actually hits the database.
- WooCommerce. Profile repeated totals, shipping and product lookups. Respect CRUD APIs, hooks, tax rounding, coupons, currency, stock and session isolation. Never share personalised results across customers. Test two synthetic carts and invalidation after edits.
- Frontend. Inspect production chunks, unused dependencies and route-specific assets. Compare compressed bytes and interaction timing. Check first use, deferred failures and keyboard access.
- CI. Use comparable job histories and the critical path. Investigate duplicate builds, cache misses and uneven shards. Check clean builds, invalidation, total compute and unchanged test coverage. Do not infer p90 from a handful of runs.
