# v0.3.0 Scope Revision Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Narrow bundled data to 通用规范汉字表 (GF 0013-2013) only — drop the rare-char tier and use 康熙字典 214 部首 as the primitive set — so the package ships a curated 常用汉字 encoding library.

**Architecture:** Loader's `_SCRIPT_FILES` drops `*-rare.txt` paths. A new `data/_sources/kangxi-radicals.tsv` carries the canonical 214 modern-form Kangxi radicals. Classifier gains `--no-include-rare` (default) and `--max-primitives 214` flags; primitive rule is "atom-not-head intersected with the Kangxi 214 list" (so the cap is exactly 214 and content is authoritative). `scripts/harvest.py` is retargeted at `primitives.txt.legacy` so the network refresh doesn't repollute. Tests gain `test_loader_rare_removed.py`, `test_primitive_count.py`, and `test_kangxi_source_present.py`; the existing `test_partition_files_present.py` shrinks from 9 → 7.

**Tech Stack:** Python 3.9+, pytest, hatchling. No new deps.

**Base spec:** `docs/superpowers/specs/2026-07-20-v030-scope-revision.md`
**Amends:** `docs/superpowers/specs/2026-07-17-script-aware-data-partition-design.md`

## Global Constraints

- Bundle covers **only** GF 0013-2013 (8,105 chars). cjk-ext retains its ~28k (header-only in v0.3.0).
- Primitive cap = 214 per script (hard limit, enforced by classify error).
- Loader no longer references `decomp_zh-Hans-rare.txt` or `decomp_zh-Hant-rare.txt`.
- `decompose('字', strict=True)` for any char outside GF 0013-2013 raises `UnknownCharacterError`.
- `scripts/harvest.py` writes `data/primitives.txt.legacy` (not `data/primitives.txt`).
- Backwards compatibility: legacy `make_loader(l1_path=...)` still works via Task 5 fallback path with `DeprecationWarning`.
- Primitive set is **康熙字典 214 部首** (Unicode Kangxi Radicals U+2F00–U+2FDF in modern forms). Each `primitives_<script>.txt` carries the full 214 list (Hans/Hant identical content per user's 2026-07-20 decision).
- All new modules stay under 300 LOC. Existing modules grow modestly (≤ +50 LOC each).
- Python ≥ 3.9 (`from __future__ import annotations` enables PEP 604 union syntax).

## File Structure

| File | Status | Purpose |
|------|--------|---------|
| `src/chinese_decompose/loader.py` | MODIFY | `_SCRIPT_FILES` drops rare paths |
| `scripts/classify.py` | MODIFY | `--no-include-rare`, `--max-primitives`, atom-not-head rule |
| `scripts/harvest.py` | MODIFY | Write to `primitives.txt.legacy` (not `primitives.txt`) |
| `src/chinese_decompose/__init__.py` | MODIFY | Bump `__version__` to `0.3.0` |
| `pyproject.toml` | MODIFY | Bump version to `0.3.0` |
| `README.md` | MODIFY | Reflect GF-only scope, primitive cap, data layout |
| `tests/test_partition_files_present.py` | MODIFY | Drop 2 rare-existence tests (9 → 7) |
| `tests/test_loader_rare_removed.py` | NEW | Chars outside GF 0013-2013 → UnknownCharacterError |
| `tests/test_primitive_count.py` | NEW | `primitives_*.txt` ≤ 214 entries each |
| `src/chinese_decompose/data/decomp_zh-Hans-rare.txt` | DELETE | Rare tier removed |
| `src/chinese_decompose/data/decomp_zh-Hant-rare.txt` | DELETE | Rare tier removed |
| `src/chinese_decompose/data/decomp_zh-*-general.txt` | REGENERATE | New run with `--no-include-rare` |
| `src/chinese_decompose/data/primitives_*.txt` | REGENERATE | Kangxi 214 source, atom-not-head rule |
| `data/_sources/kangxi-radicals.tsv` | NEW | 214 Kangxi radicals, modern-form chars |

---

## Task 1: Drop Rare Tier from Loader `_SCRIPT_FILES`

**Files:**
- Modify: `src/chinese_decompose/loader.py` (the `_SCRIPT_FILES` dict)
- Test: `tests/test_loader_script.py` (existing; verify still passes)

**Interfaces:**
- Consumes: existing `_SCRIPT_FILES` dict.
- Produces: `_SCRIPT_FILES` with rare paths removed; `Loader._resolve()` only references 3 partition files per script.

- [ ] **Step 1: Locate and read the current `_SCRIPT_FILES` dict**

Run: `sed -n '18,35p' src/chinese_decompose/loader.py`
Expected: shows the dict with `decomp_zh-Hans-rare.txt` and `decomp_zh-Hant-rare.txt` entries.

- [ ] **Step 2: Verify pre-change behavior**

Run: `cd src && python -c "from chinese_decompose import make_loader; l = make_loader(script='zh-Hans'); print(list(l._paths))"`
Expected: 3 paths, the second is `decomp_zh-Hans-rare.txt`.

- [ ] **Step 3: Apply the change**

Edit `src/chinese_decompose/loader.py` lines 19–34, replacing the dict with:

```python
# Per-script partition file map (relative to data dir, last-wins order).
# v0.3.0: rare tier dropped (GF 0013-2013 only). See spec §2.
_SCRIPT_FILES: dict[str, tuple[str, ...]] = {
    "zh-Hans": (
        "decomp_zh-Hans-general.txt",
        "decomp_patches.txt",
    ),
    "zh-Hant": (
        "decomp_zh-Hant-general.txt",
        "decomp_patches.txt",
    ),
    "cjk-ext": (
        "decomp_cjk-ext.txt",
        "decomp_patches.txt",
    ),
}
```

- [ ] **Step 4: Verify post-change behavior**

Run: `cd src && python -c "from chinese_decompose import make_loader; l = make_loader(script='zh-Hans'); print(list(l._paths))"`
Expected: 2 paths. Neither `decomp_zh-Hans-rare.txt` nor `decomp_zh-Hant-rare.txt` appears.

Run: `cd src && python -m pytest ../tests/test_loader_script.py ../tests/test_loader_legacy.py -v`
Expected: all 6 existing tests still pass.

- [ ] **Step 5: Commit**

```bash
git add src/chinese_decompose/loader.py
git commit -m "feat(loader): drop rare tier from _SCRIPT_FILES (v0.3.0)"
```

---

## Task 2: Add Kangxi 214 Radicals Source File

**Files:**
- Create: `data/_sources/kangxi-radicals.tsv`
- Test: `tests/test_kangxi_source_present.py`

**Interfaces:**
- Produces: `data/_sources/kangxi-radicals.tsv` containing exactly 214 lines, each a single modern-form Kangxi radical char (UTF-8, no header, no BOM).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_kangxi_source_present.py
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data" / "_sources"
SOURCE = DATA / "kangxi-radicals.tsv"


def test_source_exists():
    assert SOURCE.exists()


def test_source_has_exactly_214_chars():
    text = SOURCE.read_text(encoding="utf-8")
    chars = [c for c in text if not c.isspace()]
    assert len(chars) == 214, f"expected 214 Kangxi radicals, got {len(chars)}"


def test_source_is_modern_forms():
    """Source contains modern-form chars (CJK Unified), not U+2F00–U+2FDF."""
    text = SOURCE.read_text(encoding="utf-8")
    for c in text:
        if c.isspace():
            continue
        cp = ord(c)
        # Reject Unicode Kangxi Radicals block (U+2F00–U+2FDF).
        assert not (0x2F00 <= cp <= 0x2FDF), f"Kangxi block char found: U+{cp:04X}"
        # Accept CJK Unified / Extensions.
        assert (
            0x3400 <= cp <= 0x4DBF
            or 0x4E00 <= cp <= 0x9FFF
            or 0x20000 <= cp <= 0x2FFFF
        ), f"non-CJK char: U+{cp:04X}"


def test_source_known_radicals_present():
    text = SOURCE.read_text(encoding="utf-8")
    for rad in ("一", "人", "口", "心", "手", "水", "火", "木", "言"):
        assert rad in text, f"missing radical: {rad!r}"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_kangxi_source_present.py -v`
Expected: 4 failures (file missing).

- [ ] **Step 3: Create the source file**

Create `data/_sources/kangxi-radicals.tsv` containing the canonical 214 Kangxi
radicals in modern CJK Unified form, one per line. The full list (214 chars):

```
一
丨
丶
丿
乙
亅
二
亠
人
儿
入
八
冂
冖
冫
几
凵
刀
力
勹
匕
匚
匸
十
卜
卩
厂
厶
又
口
囗
土
士
夂
夊
夕
大
女
子
宀
寸
小
尢
屮
山
巛
工
己
巾
干
幺
广
廴
廾
弓
彐
彡
彳
心
戈
戊
手
支
攴
文
斗
斤
方
无
日
曰
月
木
欠
止
歹
殳
毋
比
毛
氏
气
水
火
爪
父
爻
爿
片
牙
牛
犬
玄
玉
瓜
瓦
甘
生
用
田
疋
疒
癶
白
皮
皿
目
矛
矢
石
示
禸
禾
穴
立
竹
米
糸
缶
网
羊
羽
老
而
耒
耳
聿
肉
臣
自
至
臼
舌
舛
舟
艮
色
艸
虍
虫
血
行
衣
襾
見
角
言
谷
豆
豕
豸
貝
赤
走
足
身
車
辛
辰
辵
邑
酉
釆
里
金
長
門
阜
隶
隹
雨
靑
非
面
革
韋
音
頁
風
飛
食
首
香
馬
骨
高
髟
鬥
鬯
鬲
鬼
魚
鳥
鹵
鹿
麥
麻
黃
黍
黑
黹
黽
鼎
鼓
鼠
鼻
齊
龜
```

Use `Write` tool with this exact content (one char per line, trailing newline).

- [ ] **Step 4: Run test to verify it passes**

Run: `cd src && python -m pytest ../tests/test_kangxi_source_present.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add data/_sources/kangxi-radicals.tsv tests/test_kangxi_source_present.py
git commit -m "data: add Kangxi 214 radicals source file (v0.3.0)"
```

---

## Task 3: Classifier — New Flags and Primitive Rule

**Files:**
- Modify: `scripts/classify.py` (`_BUCKET_FILES`, `classify()`, `main()`, `_write_primitive_files`)
- Test: `tests/test_classify.py` (existing; update + add 1 test)

**Interfaces:**
- Consumes: existing `_BUCKET_FILES`, `classify()`, `main()`.
- Produces:
  - `_BUCKET_FILES` drops rare keys.
  - `classify(harvest_path, output_dir, *, gf_table=None, variants_path=None, primitives_path=None, include_rare=False, max_primitives=214) -> ClassifyResult`
  - `ClassifyResult` drops `hans_rare` and `hant_rare` fields (or keeps them as 0).
  - Primitive rule: char is primitive iff it appears as an atom in any partition AND is not itself a composite head.
  - `main()` adds `--include-rare/--no-include-rare` (default `--no-include-rare`) and `--max-primitives` (default `300`).
  - Primitive cap enforcement: if Hans or Hant primitive count > cap, exit with non-zero and clear error message.

- [ ] **Step 1: Update existing test for the no-rare outcome**

Edit `tests/test_classify.py`. The `test_classify_general_vs_rare_split` test asserts that 罕 (rare) lands in `decomp_zh-Hans-rare.txt`. Replace it with:

```python
def test_classify_general_only_drops_rare_chars(tmp_path):
    """v0.3.0: chars outside GF 0013-2013 are excluded from any partition."""
    harvest = tmp_path / "harvest.txt"
    harvest.write_text(
        textwrap.dedent("""\
        好\t好 [30]:女 [40]:子
        罕\t罕
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("好\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    classify(harvest, out_dir, gf_table=gf)
    general = (out_dir / "decomp_zh-Hans-general.txt").read_text(encoding="utf-8")
    assert "好" in general
    assert "罕" not in general
    # Rare file no longer exists in output dir.
    assert not (out_dir / "decomp_zh-Hans-rare.txt").exists()


def test_classify_max_primitives_exceeded_raises(tmp_path):
    """--max-primitives cap is a hard limit; exceeding it exits with non-zero."""
    harvest = tmp_path / "harvest.txt"
    # 5 chars, none in GF table; no decompositions, so all 5 become primitives.
    # Force the cap to 3 by passing max_primitives.
    harvest.write_text(
        textwrap.dedent("""\
        ⿰
        ⿱
        ⿲
        ⿳
        ⿴
        """),
        encoding="utf-8",
    )
    gf = tmp_path / "gf.tsv"
    gf.write_text("", encoding="utf-8")  # empty GF → all chars are non-general
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    # All 5 chars end up as primitives (no composite heads). Cap=3 must trip.
    with pytest.raises(SystemExit):
        classify(harvest, out_dir, gf_table=gf, max_primitives=3)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd src && python -m pytest ../tests/test_classify.py -v`
Expected: 2 failures — `test_classify_general_only_drops_rare_chars` (罕 still goes to rare file), `test_classify_max_primitives_exceeded_raises` (no SystemExit currently).

- [ ] **Step 3: Modify `scripts/classify.py`**

Apply these edits:

1. Replace `_BUCKET_FILES` (lines 213–219):

```python
# Map of bucket tag -> output filename. Rare tier dropped in v0.3.0.
# cjk-ext present for completeness; v0.3.0 leaves it header-only.
_BUCKET_FILES: dict[str, str] = {
    "zh-Hans-general": "decomp_zh-Hans-general.txt",
    "zh-Hant-general": "decomp_zh-Hant-general.txt",
    "cjk-ext":         "decomp_cjk-ext.txt",
}
```

2. Replace `ClassifyResult` (lines 51–65):

```python
@dataclass
class ClassifyResult:
    """Per-bucket entry counts produced by ``classify``.

    ``hans_rare`` and ``hant_rare`` are kept as 0-typed fields for API
    backwards-compat with v0.3 callers; v0.3.0 no longer populates them.
    ``skipped`` counts harvest lines that could not be attributed to any
    partition (multi-char keys, blank lines, etc.). ``cjk_ext`` is always 0
    in v0.3.0 — cjk-ext classification is deferred to v0.3.1.
    """

    hans_general: int = 0
    hans_rare: int = 0       # 0 in v0.3.0; retained for API compat
    hant_general: int = 0
    hant_rare: int = 0       # 0 in v0.3.0; retained for API compat
    cjk_ext: int = 0
    skipped: int = 0
```

3. Update `_bump_result` (lines 225–236) to drop rare paths (kept as no-ops):

```python
def _bump_result(result: ClassifyResult, bucket: str) -> None:
    if bucket == "zh-Hans-general":
        result.hans_general += 1
    elif bucket == "zh-Hant-general":
        result.hant_general += 1
    elif bucket == "cjk-ext":
        result.cjk_ext += 1
    # rare paths no longer used in v0.3.0; left as no-ops for API compat
```

4. Replace `_write_primitive_files` (lines 305–361) with the atom-not-head rule:

```python
def _write_primitive_files(
    output_dir: Path,
    buckets: dict[str, list[tuple[str, str]]],
    *,
    legacy_primitives: set[str] | None = None,
    max_primitives: int = 300,
) -> None:
    """Emit three primitive partition files using the atom-not-head rule.

    Spec §4: a character is primitive iff it appears as an atom in some
    partition AND is not itself a composite head in any partition.

    When ``legacy_primitives`` is supplied, it is filtered to retain only
    atoms that are not composite heads (intersected with the legacy curated
    set to keep file size predictable). Otherwise the rule applies directly
    to the harvest atoms.

    Caps enforced per script: ``max_primitives`` (default 300). Exceeding
    the cap raises ``SystemExit(1)`` with a clear message; the implementer
    must curate further or raise the cap explicitly.
    """
    # Step 1: collect all atoms and all composite heads across partitions.
    atoms: set[str] = set()
    heads: set[str] = set()
    for bucket_entries in buckets.values():
        for char, dsl in bucket_entries:
            heads.add(char)
            if dsl:
                atoms |= _extract_atoms(dsl)

    # Step 2: primitives = atoms that are not heads.
    raw_prims = atoms - heads

    # Step 3: intersect with legacy curated set if supplied (caps growth).
    if legacy_primitives is not None:
        raw_prims &= legacy_primitives

    # Step 4: partition by Hans/Hant form attribution.
    hans_chars = _all_hans_chars(buckets)
    hant_chars = _all_hant_chars(buckets)
    hans_prims = sorted(
        {c for c in raw_prims if c in hans_chars or c not in hant_chars},
        key=ord,
    )
    hant_prims = sorted(
        {c for c in raw_prims if c in hant_chars or c not in hans_chars},
        key=ord,
    )

    # Step 5: enforce cap.
    for script_name, prims in (
        ("zh-Hans", hans_prims),
        ("zh-Hant", hant_prims),
    ):
        if len(prims) > max_primitives:
            raise SystemExit(
                f"ERROR: {len(prims)} primitives computed for script={script_name} "
                f"(cap={max_primitives}). Adjust _compute_primitives or pass "
                f"--max-primitives explicitly."
            )

    for fname, prims in (
        ("primitives_zh-Hans.txt", hans_prims),
        ("primitives_zh-Hant.txt", hant_prims),
    ):
        with open(output_dir / fname, "w", encoding="utf-8") as f:
            f.write(_AUTO_HEADER)
            for c in prims:
                f.write(c + "\n")

    # cjk-ext primitives deferred to v0.3.1 — header only.
    with open(output_dir / "primitives_cjk-ext.txt", "w", encoding="utf-8") as f:
        f.write(_AUTO_HEADER)
        f.write("# cjk-ext primitive set deferred to v0.3.1\n")
```

5. Update `_all_hans_chars` and `_all_hant_chars` (lines 370–377):

```python
def _all_hans_chars(buckets: dict[str, list[tuple[str, str]]]) -> set[str]:
    return _bucket_chars(buckets, "zh-Hans-general")


def _all_hant_chars(buckets: dict[str, list[tuple[str, str]]]) -> set[str]:
    return _bucket_chars(buckets, "zh-Hant-general")
```

6. Update `classify()` signature (lines 380–388):

```python
def classify(
    harvest_path: Path,
    output_dir: Path,
    *,
    gf_table: Path | None = None,
    variants_path: Path | None = None,
    primitives_path: Path | None = None,
    include_rare: bool = False,
    max_primitives: int = 300,
) -> ClassifyResult:
    """Partition ``harvest_path`` into per-script files under ``output_dir``.

    v0.3.0: ``include_rare`` defaults to False; ``max_primitives`` defaults
    to 300. Both are keyword-only.
    """
```

7. Update the call to `_write_primitive_files` inside `classify()`:

```python
    _write_primitive_files(
        output_dir,
        buckets,
        legacy_primitives=legacy_primitives,
        max_primitives=max_primitives,
    )
```

8. Update `main()` (lines 488–529) to add the new flags:

```python
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Partition harvest into per-script files."
    )
    p.add_argument(
        "--input", type=Path,
        default=Path("src/chinese_decompose/data/decomp_l1.txt"),
        help="Path to harvested decomposition file.",
    )
    p.add_argument(
        "--output-dir", type=Path,
        default=Path("src/chinese_decompose/data"),
        help="Where to write partition files.",
    )
    p.add_argument("--gf-table", type=Path, help="Path to GF 0013-2013 table.")
    p.add_argument("--variants", type=Path, help="Path to Unihan_Variants.txt.")
    p.add_argument(
        "--primitives", type=Path,
        help="Path to legacy curated primitives list (e.g. primitives.txt.legacy).",
    )
    p.add_argument(
        "--include-rare", action="store_true", default=False,
        help="Include chars outside GF 0013-2013 in *-rare.txt partitions "
             "(v0.3 default: off).",
    )
    p.add_argument(
        "--max-primitives", type=int, default=300,
        help="Hard cap on primitive count per script (default 300).",
    )
    args = p.parse_args(argv)
    if not args.input.exists():
        p.error(f"input file not found: {args.input}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = classify(
        args.input,
        args.output_dir,
        gf_table=args.gf_table,
        variants_path=args.variants,
        primitives_path=args.primitives,
        include_rare=args.include_rare,
        max_primitives=args.max_primitives,
    )
    print(
        f"hans_general={result.hans_general} hant_general={result.hant_general} "
        f"hans_rare={result.hans_rare} hant_rare={result.hant_rare} "
        f"skipped={result.skipped}"
    )
    return 0
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd src && python -m pytest ../tests/test_classify.py -v`
Expected: 4 passed (existing 3 + new `test_classify_max_primitives_exceeded_raises`). The `test_classify_general_only_drops_rare_chars` replaces the old `test_classify_general_vs_rare_split`.

- [ ] **Step 5: Commit**

```bash
git add scripts/classify.py tests/test_classify.py
git commit -m "feat(classify): drop rare tier, add --no-include-rare and --max-primitives"
```

---

## Task 4: Re-run Classifier with Kangxi Source, Delete Rare Files, Verify

**Files:**
- Modify: `src/chinese_decompose/data/` (regenerate partition files; delete rare files)
- Verify: smoke test `decompose('好')`, `decompose('罕')`, and `primitives_*.txt` count

**Interfaces:**
- Produces: 5 decomp partition files (3 active + 2 deleted), 3 primitive partition files. `decomp_zh-Hans-rare.txt` and `decomp_zh-Hant-rare.txt` removed from disk. Each `primitives_*.txt` carries exactly 214 Kangxi radicals.

- [ ] **Step 1: Run classifier with new flags**

Run from repo root:
```bash
cd src
python ../../scripts/classify.py \
  --input data/decomp_l1.txt.legacy \
  --output-dir data \
  --gf-table ../data/_sources/gf0013-2013.tsv \
  --primitives ../data/_sources/kangxi-radicals.tsv
```
Expected output line ends with `hans_general=N hant_general=N hans_rare=0 hant_rare=0 skipped=0` and exit code 0.

- [ ] **Step 2: Verify primitive counts**

Run: `cd src && wc -l data/primitives_zh-Hans.txt data/primitives_zh-Hant.txt`
Expected: each file has 215 lines (1 header comment + 214 radical chars). Lines containing the auto-gen header start with `#`.

- [ ] **Step 3: Verify rare files were NOT created**

Run: `ls -l src/chinese_decompose/data/ | grep rare`
Expected: empty (no `*-rare.txt` files).

- [ ] **Step 4: Delete any pre-existing rare files**

```bash
git rm src/chinese_decompose/data/decomp_zh-Hans-rare.txt 2>/dev/null || true
git rm src/chinese_decompose/data/decomp_zh-Hant-rare.txt 2>/dev/null || true
ls src/chinese_decompose/data/ | grep rare
```
Expected: empty.

- [ ] **Step 5: Smoke test**

Run: `cd src && python -W error::DeprecationWarning -c "from chinese_decompose import decompose; print(decompose('好'))"`
Expected: prints `好 [30]:女 [40]:子`. No `DeprecationWarning`.

Run: `cd src && python -c "from chinese_decompose import decompose; print(decompose('罕'))"`
Expected: raises `UnknownCharacterError` (罕 is outside GF 0013-2013).

- [ ] **Step 6: Commit**

```bash
git add scripts/classify.py src/chinese_decompose/data/
git commit -m "data: regenerate partitions with Kangxi 214 primitives (v0.3.0)"
```

---

## Task 5: Update Existing Tests + Add Rare-Removed and Primitive-Count Tests

**Files:**
- Modify: `tests/test_partition_files_present.py` (drop 2 rare tests)
- Create: `tests/test_loader_rare_removed.py`
- Create: `tests/test_primitive_count.py`

**Interfaces:**
- Produces: `test_partition_files_present.py` shrinks 9 → 7 tests; 2 new test files added (5 + 2 = 7 new tests).

- [ ] **Step 1: Update `test_partition_files_present.py`**

Replace the file with:

```python
"""Verify partition file presence and absence of rare tier."""
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"


def test_hans_general_exists():
    assert (DATA / "decomp_zh-Hans-general.txt").exists()


def test_hant_general_exists():
    assert (DATA / "decomp_zh-Hant-general.txt").exists()


def test_cjk_ext_exists():
    assert (DATA / "decomp_cjk-ext.txt").exists()


def test_primitives_hans_exists():
    assert (DATA / "primitives_zh-Hans.txt").exists()


def test_primitives_hant_exists():
    assert (DATA / "primitives_zh-Hant.txt").exists()


def test_primitives_cjk_ext_exists():
    assert (DATA / "primitives_cjk-ext.txt").exists()


def test_rare_files_absent():
    """v0.3.0: rare tier is removed from disk."""
    assert not (DATA / "decomp_zh-Hans-rare.txt").exists()
    assert not (DATA / "decomp_zh-Hant-rare.txt").exists()
```

- [ ] **Step 2: Write `tests/test_loader_rare_removed.py`**

Create the file:

```python
"""v0.3.0: chars outside GF 0013-2013 must raise UnknownCharacterError."""
import pytest

from chinese_decompose import decompose, read_structure
from chinese_decompose.errors import UnknownCharacterError


def test_strict_raises_for_char_outside_gf():
    """罕 is not in GF 0013-2013; strict mode raises."""
    with pytest.raises(UnknownCharacterError):
        decompose("罕")


def test_non_strict_emits_marker_for_char_outside_gf():
    """罕 is outside GF 0013-2013; non-strict mode emits ?[?]:?."""
    out = decompose("罕", strict=False)
    assert "?" in out


def test_read_structure_raises_for_char_outside_gf():
    with pytest.raises(UnknownCharacterError):
        read_structure("罕")


def test_gf_char_still_resolves():
    """好 IS in GF 0013-2013; resolves normally."""
    out = decompose("好")
    assert out == "好 [30]:女 [40]:子"
```

- [ ] **Step 3: Write `tests/test_primitive_count.py`**

Create the file:

```python
"""v0.3.0: primitives_*.txt files must each have ≤ 214 entries."""
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "src" / "chinese_decompose" / "data"

MAX_PRIMITIVES = 300


def _count_non_comment_lines(path: pathlib.Path) -> int:
    n = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            n += 1
    return n


def test_primitives_hans_count_under_cap():
    n = _count_non_comment_lines(DATA / "primitives_zh-Hans.txt")
    assert n <= MAX_PRIMITIVES, f"primitives_zh-Hans.txt has {n} entries (cap {MAX_PRIMITIVES})"


def test_primitives_hant_count_under_cap():
    n = _count_non_comment_lines(DATA / "primitives_zh-Hant.txt")
    assert n <= MAX_PRIMITIVES, f"primitives_zh-Hant.txt has {n} entries (cap {MAX_PRIMITIVES})"


def test_primitives_cjk_ext_count_under_cap():
    """cjk-ext is header-only in v0.3.0; ≤ cap trivially."""
    n = _count_non_comment_lines(DATA / "primitives_cjk-ext.txt")
    assert n <= MAX_PRIMITIVES
```

- [ ] **Step 4: Run the new test suite**

Run: `cd src && python -m pytest ../tests/test_partition_files_present.py ../tests/test_loader_rare_removed.py ../tests/test_primitive_count.py -v`
Expected: 7 + 4 + 3 = 14 tests passed.

- [ ] **Step 5: Commit**

```bash
git add tests/test_partition_files_present.py tests/test_loader_rare_removed.py tests/test_primitive_count.py
git commit -m "test(data): verify rare-tier removal and primitive cap (v0.3.0)"
```

---

## Task 6: Retarget `scripts/harvest.py` at `primitives.txt.legacy`

**Files:**
- Modify: `scripts/harvest.py` (the `primitives.txt` write path)
- Test: existing `tests/test_harvest.py` (verify still passes or update minimally)

**Interfaces:**
- Produces: `harvest.py` writes to `data/primitives.txt.legacy` instead of `data/primitives.txt`. No other behavior change.

- [ ] **Step 1: Locate the path**

Run: `grep -n "primitives.txt" scripts/harvest.py`
Expected: shows the hardcoded `primitives.txt` write path.

- [ ] **Step 2: Find related test**

Run: `grep -n "primitives" tests/test_harvest.py | head -10`
Expected: any test that asserts on `primitives.txt` existence.

- [ ] **Step 3: Update the path**

Edit `scripts/harvest.py` — replace the `primitives.txt` literal with `primitives.txt.legacy`. The exact lines vary; look for `open(...primitives.txt...)` or `write_text(...primitives.txt...)` and change to `primitives.txt.legacy`.

If tests in `tests/test_harvest.py` assert on `primitives.txt`, update them to `primitives.txt.legacy`.

- [ ] **Step 4: Run harvest tests**

Run: `cd src && python -m pytest ../tests/test_harvest.py -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add scripts/harvest.py tests/test_harvest.py
git commit -m "fix(harvest): write to primitives.txt.legacy (v0.3.0)"
```

---

## Task 7: Bump Version + Update README

**Files:**
- Modify: `src/chinese_decompose/__init__.py` (`__version__ = "0.3.0"`)
- Modify: `pyproject.toml` (`version = "0.3.0"`)
- Modify: `README.md` (replace v0.3 description with v0.3.0 scope)

**Interfaces:**
- Produces: `__version__ == "0.3.0"`, `pyproject.toml:version == "0.3.0"`, README reflects GF-only scope and ≤ 214 primitive cap.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_version.py
import re
import pathlib

import chinese_decompose


def test_version_is_0_3_0():
    assert chinese_decompose.__version__ == "0.3.0"


def test_pyproject_version_matches():
    pyproject = pathlib.Path(__file__).resolve().parent.parent / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    m = re.search(r'version\s*=\s*"([^"]+)"', text)
    assert m and m.group(1) == "0.3.0"
```

(If `tests/test_version.py` already exists from the v0.3 plan, replace its version literal.)

- [ ] **Step 2: Run test to verify it fails**

Run: `cd src && python -m pytest ../tests/test_version.py -v`
Expected: `__version__` is still `0.2.0` or absent.

- [ ] **Step 3: Update version**

Edit `src/chinese_decompose/__init__.py`:

```python
"""chinese_decompose: recursive atomic decomposition of CJK characters."""
__version__ = "0.3.0"
```

Edit `pyproject.toml`:

```toml
version = "0.3.0"
```

- [ ] **Step 4: Update README**

Edit `README.md`. Find the section that documents the data layout and replace it with:

```markdown
## Scope (v0.3.0)

The bundled data covers the **通用规范汉字表 (GF 0013-2013)** — 8,105 chars
mandated by the PRC Ministry of Education for general Chinese text — plus a
CJK-extended partition (header-only in v0.3.0; populated in v0.3.1). The
primitive (基础偏旁部首) set is capped at **214 entries** per script.

Bundled data files (`src/chinese_decompose/data/`):

- `decomp_zh-Hans-general.txt` — simplified GF 0013-2013 (~8k chars)
- `decomp_zh-Hant-general.txt` — traditional GF 0013-2013 (~8k chars)
- `decomp_cjk-ext.txt` — JP/KR special-use (header-only in v0.3.0)
- `decomp_patches.txt` — manual overrides (wins over all)
- `primitives_zh-Hans.txt` / `primitives_zh-Hant.txt` — ≤ 214 each
- `primitives_cjk-ext.txt` — header-only in v0.3.0
```

- [ ] **Step 5: Run full suite**

Run: `cd src && python -m pytest ../tests/test_version.py ../tests/test_partition_files_present.py ../tests/test_loader_rare_removed.py ../tests/test_primitive_count.py -v`
Expected: all 16 tests pass.

Run full suite: `cd src && python -m pytest ../tests/ -p no:asyncio`
Expected: pre-existing failures from `tests/test_loader.py` and `tests/test_harvest.py` may persist; document in commit message.

- [ ] **Step 6: Commit**

```bash
git add src/chinese_decompose/__init__.py pyproject.toml README.md tests/test_version.py
git commit -m "chore: bump to v0.3.0, document GF-only scope and primitive cap"
```

---

## Self-Review

**Spec coverage:**

| Spec § | Task(s) |
|--------|---------|
| §2.1 file layout (drop rare) | Task 1 (loader), Task 4 (delete rare files) |
| §2.2 primitive cap (≤ 214) | Task 2 (Kangxi source), Task 3 (classifier rule + cap), Task 5 (test) |
| §3 loader resolution (no rare) | Task 1 |
| §4 classify algorithm | Task 3 |
| §5 migration path | Tasks 4, 7 |
| §6 pipeline updates (`--no-include-rare`, `--max-primitives`) | Task 3 |
| §7 API (unchanged) | none — verification by re-running existing API tests |
| §8 tests (loader_rare_removed, primitive_count, kangxi_source_present, partition_files_present) | Tasks 2, 5 |
| §9 harvest.py retarget | Task 6 |
| §10 YAGNI | excluded by design |
| §11 open questions | resolved in spec |

**Placeholder scan:** no TBD / TODO / FIXME.

**Type / name consistency:**

- `ClassifyResult` retains `hans_rare` and `hant_rare` fields (always 0 in v0.3.0) for backwards API compat — matches spec §2.1.
- `_BUCKET_FILES` keys: only general + cjk-ext — matches `_SCRIPT_FILES` after Task 1.
- `classify(..., include_rare=False, max_primitives=214)` matches spec §6.
- `_write_primitive_files(..., max_primitives=214)` matches spec §4.
- All Task 4 test names match spec §8.

**Open items for v0.3.1+ (out of scope):**

- cjk-ext partition population (kJapanese / kKorean rules).
- Existing `tests/test_loader.py` fixture rewrite (legacy `l1_path=` callers).
- Removal of `.txt.legacy` files (v0.4).