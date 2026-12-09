# standards

Seven engineering standards an agent reads in every session, and two checks that
catch the ways a codebase drifts apart while it changes.

```sh
ilk add gh:coflounder/ilk/layers/standards@standards-v0.1.0 --allow-exec
```

## What it adds

- **Instructions.** The standards themselves: no backward compatibility kept for
  its own sake, the simplest implementation that meets the requirements, growth in
  layers on a product that already works, clear module boundaries, established
  libraries over hand-rolled code, the project's own dependencies first, and
  long-term decisions over stopgaps. They are the same text in every repository, so
  a hand edit fails `ilk.drift` and a change to them is a version each repository
  takes on purpose.
- **`standards.retired-names`.** A repository's `GLOSSARY.md` may end with a
  "Retired names" table, `| Retired | Use instead | Allowed in |`. The check fails
  wherever a tracked file still writes a retired name, outside the glossary and the
  paths its row allows. One word per thing stays one word.
- **`standards.migrations`.** A plan in `docs/plans` (the `plans_dir` variable)
  whose frontmatter names a `system:` is a migration, and lists under `retires:`
  the globs where the old way lives. The check fails when two open plans name the
  same system, when an open plan has no `retires:`, and when a plan marked done
  still has files under `retires:`. A second transition does not start before the
  first one finishes.

```markdown
---
title: Move sessions from KV to D1
status: active
system: sessions
retires: [src/sessions/kv/**]
---
```

## What it does not do

The checks see what is written, not what is meant. A retired name spelled
differently, or a migration with no plan, passes. The layer makes the agreed
vocabulary and the open transitions visible and enforceable; agreeing on them is
still work people do.
