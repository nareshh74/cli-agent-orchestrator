# memory-and-graph

Code citations in this entry were checked against commit `13a73beb7b3f5372f98ede3bacc5da4730b44aba`.
This entry covers only the optional EverOS bridge so far; the rest of memory is still to come.

## What exists

- **EverOS bridge** (`services/everos_memory.py`): off by default. When `CAO_EVEROS_URL` is
  set, memories stored through `memory_gateway.store_memory` are also posted to EverOS
  (`/api/v2/memory/add`, then `/flush`), and `memory_context_for_terminal` appends matching
  EverOS episodes under an `## EverOS memory` heading.
- `CAO_EVEROS_USER_ID`: the EverOS user id. Defaults to `default`.

## How a user reaches it

Set `CAO_EVEROS_URL=http://localhost:18791` in the environment of `cao-server`, then use
memory as usual (`cao memory`, the `memory_store` MCP tool, terminal memory injection).

## How to drive it

1. Start EverOS and check `curl localhost:18791/health` returns `"status":"ok"`.
2. Start `cao-server` with `CAO_EVEROS_URL` set and store a memory with a unique marker.
3. Wait for extraction, then search EverOS for the marker. Expect an episode containing it.

## What usually lies

- **Nothing in EverOS right after a store.** Cause: episode extraction runs after the call
  returns, so recall can be empty for several seconds. Fix: retry.
- **The store call times out.** Cause: `/add` can take well over 5s. The bridge uses 30s
  for `/add` and 60s for `/flush`.
- **EverOS is down but CAO works.** By design: failures log a warning and never break CAO memory.
- **No EverOS content with `CAO_MEMORY_API_URL` set.** The bridge only covers the local path;
  the remote path bypasses it.
