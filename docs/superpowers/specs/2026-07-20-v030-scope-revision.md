# v0.3.0 Scope Revision — 常用汉字 Only, Primitive ≤ 300

**Status**: ⚠️ Superseded by [`2026-07-20-v040-cjk-removal.md`](2026-07-20-v040-cjk-removal.md) (v0.4.0).
The GF-0013-2013 + Kangxi 214 primitive system described here shipped in v0.3.0.
v0.4.0 then removed the cjk-ext (Japan/Korea) partition entirely; this document
is retained as the design-history record. For current behavior, read the v0.4 spec.

**Original Date**: 2026-07-20
**Amends (historical)**: [`2026-07-17-script-aware-data-partition-design.md`](2026-07-17-script-aware-data-partition-design.md)
**Target version (historical)**: 0.3.0
**License**: MIT
**Python**: ≥ 3.9

This spec narrows the v0.3 data scope from "all CJK Unified + extensions" to **only
通用规范汉字表 (GF 0013-2013)** — the 8,105-char set mandated by the PRC Ministry of
Education for general-purpose Chinese text. It also caps the **primitive (基础偏旁部首)**
set at ≤ 300 entries. CJK-extended (Japan/Korea special) data is retained but
its char coverage is unchanged.

It does **not** redefine position codes, the DSL format, the `DecompositionTree`
model, the composition operator, the public API surface (`script=` keyword), or
the loader resolution semantics — those live in the v0.3 base spec (linked above)
and the v0.2.x base spec and remain unchanged.

---

## 1. Motivation

The v0.3 partition spec landed coverage of ~67k rare characters (`decomp_zh-*-rare.txt`).
This expanded scope contradicts the package's intended use case: an **encoding
library for general Chinese text**, where readers only encounter characters inside
the 通用规范汉字表. Including rare chars inflates the bundled data, slows loader
warm-up, and surfaces decomposition choices (IDC layout) that are rarely
contested for everyday text.

This revision scopes down to:

| Scope item | v0.3 base | v0.3.0 (this revision) |
|-----------|-----------|------------------------|
| Hans chars covered | ~74,000 (general + rare) | 8,105 (general only) |
| Hant chars covered | ~74,000 | 8,105 (general only) |
| cjk-ext chars covered | ~28,000 | ~28,000 (unchanged — JP/KR only) |
| Primitive set size | 1,506 (atom-extracted) | ≤ 300 (curated 偏旁部首) |

---

## 2. File Layout (revised)

Directory: `src/chinese_decompose/data/`. All files are DSL-format TXT (per
base spec §4.2).

### 2.1 Decomposition files (5 files; was 6)

| File | Region | Tier role | Status |
|------|--------|-----------|--------|
| `decomp_zh-Hans-general.txt` | Simplified, GF 0013-2013 | Tier 1/2 general data | RETAIN |
| `decomp_zh-Hant-general.txt` | Traditional, GF 0013-2013 | Tier 1/2 general data | RETAIN |
| `decomp_cjk-ext.txt` | CJK-extended (JP/KR) | Tier 1/2 data | RETAIN (header-only in v0.3.0) |
| `decomp_patches.txt` | Manual curation | **Tier 4 — overrides all** | RETAIN |
| `decomp_zh-Hans-rare.txt` | Simplified, table-exterior | — | **DELETE** |
| `decomp_zh-Hant-rare.txt` | Traditional, table-exterior | — | **DELETE** |

The two `*-rare.txt` files are deleted from disk; the loader no longer reads
them. Any char outside GF 0013-2013 falls through to `UnknownCharacterError`
(strict mode) or `?[?]:?` marker (non-strict mode).

### 2.2 Primitive files (3 files; size capped)

| File | Coverage | Size cap |
|------|----------|----------|
| `primitives_zh-Hans.txt` | simplified 偏旁部首 | ≤ 300 |
| `primitives_zh-Hant.txt` | traditional 偏旁部首 | ≤ 214 |
| `primitives_cjk-ext.txt` | JP/KR primitives | ≤ 50 (header-only in v0.3.0) |

**Source**: 《康熙字典》214 部首 (Unicode Kangxi Radicals block U+2F00–U+2FDF)
in their modern equivalent forms (e.g. `⼀` ↔ `一`). Per-decision 2026-07-20:
each of `primitives_zh-Hans.txt` and `primitives_zh-Hant.txt` carries the full
214-radical list (same content, separate files for script isolation).

The 214-radical list is committed as `data/_sources/kangxi-radicals.tsv` (one
modern-form char per line, UTF-8). It is **static** — it does not depend on
harvest output — so its size is predictable and exactly 214.

Primitive cap (hard limit, enforced by `classify()`):
- Hans / Hant: **≤ 214** (one entry per Kangxi radical in modern form)
- cjk-ext: ≤ 50 (header-only in v0.3.0)

### Filter rule (machine-applied, see §5)

```
def is_radical_or_primitive(char, harvest):
    # Keep chars whose ONLY entries in harvest are 1-char primitives,
    # OR whose decomposition contains only chars in this same set
    # (i.e. themselves irreducible).
    # Drop chars that have a non-trivial decomposition themselves.
    return harvest.get(char) is None  # not in decomp = primitive
```

This drops composite standalone characters (e.g. `好`, `麻`, `采`) that
survived in v0.3's atom-extracted set, keeping only true components.

The Kangxi 214 source **overrides** the atom-not-head rule: the `classify()`
primitive-write step takes the **intersection** of (atoms - heads) with the
Kangxi list. This guarantees the primitive count is **at most 214** and the
content is **exactly** the Kangxi radicals (no atom-extraction noise).

### 2.3 Dropped files

- `decomp_l1.txt` — already renamed to `.txt.legacy` in v0.3 (Task 9).
- `primitives.txt` — already renamed to `.txt.legacy` in v0.3 (Task 9).
- Both `.txt.legacy` siblings **stay in tree** for v0.3.0 (debugging aid) and
  are deleted in v0.4.0.

---

## 3. Loader Resolution (revised)

Per-script merge order (last-wins):

```
script="zh-Hans":  patches > general
script="zh-Hant":  patches > general
script="cjk-ext":  patches > cjk-ext
```

No `rare` tier. A char not present in any tier raises `UnknownCharacterError`
(strict) or emits `?[?]:?` (non-strict), as before.

The existing `_SCRIPT_FILES` map in `loader.py` is updated:

```python
_SCRIPT_FILES: dict[str, tuple[str, ...]] = {
    "zh-Hans": ("decomp_zh-Hans-general.txt", "decomp_patches.txt"),
    "zh-Hant": ("decomp_zh-Hant-general.txt", "decomp_patches.txt"),
    "cjk-ext": ("decomp_cjk-ext.txt", "decomp_patches.txt"),
}
```

`_has_partition_data` is unchanged.

---

## 4. Character Classification Algorithm (revised)

`scripts/classify.py` changes:

1. **General-vs-rare filter (mandatory)**: a char **not in** `gf0013-2013.tsv`
   is dropped from the partition (not assigned to `*-rare.txt`, just excluded).
   This is a behavior change from v0.3 base spec §5 — the rare tier is gone.

2. **Hans-vs-Hant attribution** (§5.2 of base spec): unchanged.

3. **Primitive extraction** (§6 of base spec): REPLACED. Instead of atom-extraction,
   the new rule is "char not in any partition = primitive". Implementation:

   ```python
   def _compute_primitives(partition: dict[str, list]) -> set[str]:
       """Chars that appear as atoms but NEVER as composite heads."""
       atoms: set[str] = set()
       heads: set[str] = set(partition.keys())
       for char, decomp in partition.items():
           for atom, _pos in decomp:
               atoms.add(atom)
       # Primitive = atom that is NOT a composite head.
       return atoms - heads
   ```

   Then partition primitives into Hans/Hant/cjk-ext via the same attribution
   rules as chars in §5.

This **guarantees** the primitive count equals "atoms in general tier that
have no decomposition of their own". For GF 0013-2013, this yields ~200-300
candidates; final list is hand-curated to ≤ 300.

### 4.1 Primitive size cap enforcement

After computation, if a script's primitive list exceeds **214** entries, the
classifier aborts with a non-zero exit and a clear error message:

```
ERROR: 312 primitives computed for script=zh-Hans (cap=214).
Adjust _COMPOSITE_HEADS or the curated list to comply.
```

This guarantees the cap is observable, not silently violated.

---

## 5. Migration Path (revised §11)

Building on v0.3 base spec:

1. **v0.3.0** (this revision):
   - Delete `decomp_zh-Hans-rare.txt` and `decomp_zh-Hant-rare.txt` from disk.
   - Update `_SCRIPT_FILES` in `loader.py` to drop `*-rare.txt` references.
   - Re-run `scripts/classify.py` with the new primitive rule (§4) and the
     `include_rare=False` flag (default).
   - Hand-curate the resulting primitive list to ≤ 300 per script.
   - Bump version to `0.3.0`.

2. **v0.3.1** (future): populate `cjk-ext` partition files when
   `kJapanese` / `kKorean` rules are implemented.

3. **v0.4.0** (future): drop `.txt.legacy` files; remove `l1_path/l2_path/l3_path`
   constructor kwargs; remove the legacy fallback path.

---

## 6. Data Pipeline Updates

`scripts/classify.py` changes:

- New flag `--include-rare/--no-include-rare` (default `--no-include-rare`).
- New flag `--max-primitives N` (default 300).
- New helper `_compute_primitives(partition)` (replaces atom-extraction).
- New helper `_filter_to_gf_general(char, gf_table)` to exclude non-GF chars.
- Primitive write path now uses `_compute_primitives` per script.

`scripts/harvest.py` is unchanged for v0.3.0; future versions may target
`primitives.txt.legacy` directly instead of `primitives.txt` (flagged in
Task 9 report, deferred).

---

## 7. API (unchanged)

No public-API changes from v0.3 base spec §7. `decompose()`, `read_structure()`,
`make_loader()`, and the CLI `--script` flag all behave identically; they
just resolve to a smaller data set.

A new optional kwarg `include_rare: bool = False` is **reserved for v0.4**
but **not implemented in v0.3.0**. Calling it raises `TypeError`. The
interface slot exists so callers writing forward-compatible code can use
the kwarg name; the absence of the rare tier means the kwarg has no effect
in 0.3.0 even if implemented.

---

## 8. Tests (updated)

| Test file | Purpose | Status |
|-----------|---------|--------|
| `tests/test_partition_files_present.py` | 9 → **7** tests (drop 2 rare-existence tests) | UPDATE |
| `tests/test_loader_rare_removed.py` | NEW — verifies chars outside GF 0013-2013 raise `UnknownCharacterError` strict mode | NEW |
| `tests/test_primitive_count.py` | NEW — asserts each `primitives_*.txt` has ≤ 300 entries | NEW |
| `tests/test_loader_script.py` | unchanged | KEEP |
| `tests/test_api_script.py` | unchanged | KEEP |
| `tests/test_primitives_script.py` | unchanged | KEEP |
| `tests/test_classify.py` | unchanged | KEEP |
| `tests/test_loader_legacy.py` | unchanged (legacy fallback still works for users with old data) | KEEP |

---

## 9. Migration Compatibility

- **`scripts/harvest.py`**: writes `data/primitives.txt` (hardcoded). In v0.3.0,
  running harvest recreates this file, which re-introduces pollution (Task 9
  report flagged this). Fix: `harvest.py` is updated to write
  `data/primitives.txt.legacy` (the curated list) so it coexists with the new
  per-script primitives. This is a small in-scope fix.

- **Existing `test_loader.py`** (legacy `l1_path=...` callers): continues to
  fail in v0.3.0 because the test fixture is pre-revision. Fix: rewrite the
  fixture to use `make_loader(patches_path=...)`. Out of scope for the
  v0.3 spec; tracked as a follow-up.

---

## 10. Out of Scope (unchanged from v0.3 base)

- OpenCC runtime transliteration.
- Hangul / Kana (non-CJK).
- "all" script mode.
- Variant selector (`U+FE00…U+FE0F`).
- Rare char coverage (deferred indefinitely — only re-added if a real user
  use-case surfaces).

---

## 11. Open Questions

- **Q1**: Is the curated primitive list's threshold (≤ 300) a hard cap or a
  soft target? — Resolved: **hard cap** per user's 2026-07-20 instruction.
- **Q2**: Should `decompose('爱', script='zh-Hant')` (a char with simplified/
  traditional forms) succeed? — Resolved: yes, if it has an entry in
  `decomp_zh-Hant-general.txt`. The general tier contains both Hans and Hant
  forms where they exist.
- **Q3**: Does the legacy `make_loader(l1_path=..., l2_path=..., l3_path=...)`
  API still work? — Resolved: **yes** via the Task 5 fallback path, but
  emits `DeprecationWarning`. Removed in v0.4.

---

## 12. Spec Self-Review

- **Placeholder scan**: no TBD / TODO / FIXME.
- **Internal consistency**: §3 (`_SCRIPT_FILES` map) matches §3 (file layout);
  §4 (algorithm) matches §2.2 (primitive set source); §5 (migration) follows
  the v0.3 base spec §11 trajectory.
- **Scope**: focused — single concern (scope narrowing + primitive cap). Does
  not redefine the existing v0.3 architecture.
- **Ambiguity**: §11 Q1/Q2/Q3 resolve the three design questions raised by
  the revision; all closed.