"""Regression test: Korean-field purification removes Latin leaks from the script API.

Covers _purify_korean (strip Latin, keep Hangul/**brand**) and the
to_accurate_romaja fallback converter.

Run with the standard library only:
    python test_purify.py        # exit 0 = pass, exit 1 = fail
"""
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import podcast_generator as pg

FAILURES = []


def check(name, got, must_have=(), must_missing=()):
    for s in must_have:
        if s not in got:
            FAILURES.append("%s: missing %r in %r" % (name, s, got))
    for s in must_missing:
        if s in got:
            FAILURES.append("%s: leaked %r in %r" % (name, s, got))


# 1. Latin leak inside highlight markers is removed (empty markers go too).
out = pg._purify_korean("알림을 끄고 싶으면, **tto** 후에 확인해요.")
check("leak-in-highlight", out, ("알림을", "후에"), ("tto", "****"))

# 2. Plain Latin words mixed into Hangul are removed.
out = pg._purify_korean("빵을 골라요, sseom 소리를 골라요.")
check("leak-plain", out, ("빵을", "소리를"), ("sseom",))

# 3. The brand name survives purification untouched.
brand = "안녕하세요. Velocity Korean에 오신 것을 환영합니다."
if pg._purify_korean(brand) != brand:
    FAILURES.append("brand: damaged -> %r" % pg._purify_korean(brand))

# 4. Clean input passes through unchanged.
clean = "오늘 주제는 정말 **재미있습니다**. 시작합시다."
if pg._purify_korean(clean) != clean:
    FAILURES.append("clean-passthrough: changed -> %r" % pg._purify_korean(clean))

# 5. Romaja converter sanity (Revised Romanization, nasal assimilation).
r = pg.to_accurate_romaja("안녕하세요, 준입니다.")
check("romaja-basic", r, ("Annyeonghaseyo", "junimnida"))
r2 = pg.to_accurate_romaja("오늘 주제는 정말 재미있습니다.")
check("romaja-assimilation", r2, ("jaemiitseumnida",))

# 6. End-to-end fragment of the generate_script guarantee loop.
turn = {"korean": "알림을 끄고 싶으면, **tto** 후에 확인해요.", "romaji": ""}
ja = pg._purify_korean(turn.get("korean", ""))
turn["korean"] = ja
check("guarantee-writeback", turn["korean"], ("알림을",), ("tto", "****"))

# 7. Spacing regression: wrapped Korean lines keep original word spacing.
from PIL import Image, ImageDraw
_tmp_img = Image.new("RGB", (10, 10))
_tmp_d = ImageDraw.Draw(_tmp_img)
_sp_font = pg.load_korean_font(40, bold=True)
for _src in ("오늘 주제는 정말 재미있습니다.",
             "오늘 주제는 정말 **재미있습니다**. 시작합시다."):
    _toks = pg._cjk_tokens(_src, _sp_font, _tmp_d)
    _wl = pg._wrap_tokens(_toks, 10000)
    if len(_wl) != 1:
        FAILURES.append("spacing: unexpected wrap of %r" % _src)
        continue
    _line = pg._join_tokens(_wl[0][0], highlight=True)
    _rt = pg._cjk_tokens(_line, _sp_font, _tmp_d)
    _want = [(_t, _h) for _t, _h, _x in _wl[0][0]]
    _got = [(_t, _h) for _t, _h, _x in _rt]
    if _got != _want:
        FAILURES.append("spacing: %r round-tripped to %r" % (_src, _line))

# 8. Bold Korean font carries more ink than Regular (variation applies).
def _ink(_font, _text):
    _im = Image.new("RGB", (600, 120), (0, 0, 0))
    ImageDraw.Draw(_im).text((10, 10), _text, fill=(255, 255, 255), font=_font)
    return sum(1 for _px in _im.get_flattened_data() if _px[0] > 128)

_ink_bold = _ink(pg.load_korean_font(64, bold=True), "한글 테스트")
_ink_reg = _ink(pg.load_korean_font(64, bold=False), "한글 테스트")
if not _ink_bold > _ink_reg * 1.5:
    FAILURES.append("bold: no weight difference (%d vs %d)" % (_ink_bold, _ink_reg))

# 9. Karaoke marked lines preserve spacing exactly at every highlight step.
_ktoks = pg.karaoke_tokens_for_text("오늘 주제는 정말 재미있습니다. 시작합시다.")
_kplain = "오늘 주제는 정말 재미있습니다. 시작합시다."
if not _ktoks:
    FAILURES.append("karaoke-marked: no tokens")
else:
    for _k in range(len(_ktoks)):
        _m = pg._karaoke_marked(_ktoks, _k)
        if _m.replace("**", "") != _kplain:
            FAILURES.append("karaoke-marked: spacing lost at step %d: %r" % (_k, _m))
            break

# 10. Tokenizer keeps spaces around highlight runs (exact round-trip).
for _src in ("오늘 주제는 정말 **재미있습니다**. 시작합시다.",
             "오늘 **주제는 정말** 재미있습니다."):
    _toks = pg._cjk_tokens(_src, _sp_font, _tmp_d)
    _rt = "".join(_t[0] for _t in _toks)
    if _rt != _src.replace("**", ""):
        FAILURES.append("tokenizer-space: %r became %r" % (_src, _rt))

# 11. Wrapped subtitle lines never shift between highlight steps.
_wraps = []
for _k in range(len(_ktoks)):
    _mk = pg._karaoke_marked(_ktoks, _k)
    _tk = pg._cjk_tokens(_mk, _sp_font, _tmp_d)
    _w = pg._wrap_tokens(_tk, 400)
    _wraps.append([[_x[0] for _x in _line] for _line, _wd in _w])
if any(_w != _wraps[0] for _w in _wraps):
    FAILURES.append("wrap-stable: lines shift between steps: %r" % (_wraps,))

if FAILURES:
    print("FAIL (%d):" % len(FAILURES))
    for f in FAILURES:
        print("  - " + f)
    sys.exit(1)
print("PASS: purify+render regression (11 checks)")
