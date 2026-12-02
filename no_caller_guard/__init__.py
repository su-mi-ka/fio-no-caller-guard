# -*- coding: utf-8 -*-
"""配線の受け口が在るのに、呼び手が居ない形を AST で見つける。

Find functions that look like wiring (startup hooks, "connect this" entry points) but are never
referenced anywhere in the tree. They never fail: no exception, every test passes — they are simply
never called. Counting the real tree is the only way to see them.

自律エージェント「フィオ」の柵（fio/tests/test_呼び手の居ない口.py）を切り出した物です。
2026-09-08、引き継ぎ書を信じずに木を数え直したら、一件のつもりが四件だった——
焼き手の起動フックは一度も呼ばれず、印だけが積もっていた。

- 見るのは「配線の形をした名前」だけ（全関数を見ると雑音になる）。形は正規表現で変えられる。
- 飾り（デコレータ）の付いた関数は数えない。`@app.route` や `@client.event` は名前で呼ばれない配線。
- 参照は名前・属性・import（`as` の別名と元の名の両方）で数える。同じ名前がどこかに出れば呼び手が居るとみなす。
- 意図して置く受け口は `許す` に理由つきで足す。理由の無い許可は受け付けない（柵を外すのと同じ）。
"""
from __future__ import annotations

import ast
import os
import re
from typing import Iterable, Mapping

__all__ = ["既定の形", "既定の避ける", "孤児を探す", "find_orphans", "許可の理由が足りない"]

#: 配線の形をした名前。フィオで使っている形に、よくある英語の形を足した既定。
既定の形 = re.compile(
    r"^(起動時に|停止時に).+|.+(を促す|を配線|へ移る|を繋ぐ)$"
    r"|^run_startup.*|^wire_.+|^.+_hook$|^on_start.*"
)
#: 触らない所。
既定の避ける = re.compile(
    r"(^|[\\/])(__pycache__|\.venv|venv|\.git|node_modules|site-packages|build|dist|\.tox)([\\/]|$)"
)
最短の理由 = 10


def _pyたち(根たち: Iterable[str], 避ける: re.Pattern[str]) -> list[str]:
    出: list[str] = []
    for 根 in 根たち:
        if os.path.isfile(根) and 根.endswith(".py"):
            出.append(根)
            continue
        for 元, 群, 名たち in os.walk(根):
            if 避ける.search(元):
                群[:] = []
                continue
            群[:] = [g for g in 群 if not 避ける.search(os.path.join(元, g))]
            出.extend(os.path.join(元, f) for f in 名たち if f.endswith(".py"))
    return sorted(出)


def _読む(道: str) -> ast.Module | None:
    try:
        with open(道, encoding="utf-8") as f:
            return ast.parse(f.read())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None


def 定義と参照(根たち: Iterable[str], *, 形: re.Pattern[str] = 既定の形,
           避ける: re.Pattern[str] = 既定の避ける) -> tuple[dict[str, str], set[str]]:
    """(配線の形をした定義 {名: 道:行}, 木で参照されている名前の集合)。"""
    根たち = list(根たち)
    基 = os.path.commonpath([os.path.abspath(r) for r in 根たち]) if 根たち else os.getcwd()
    if os.path.isfile(基):
        基 = os.path.dirname(基)
    定義: dict[str, str] = {}
    参照: set[str] = set()
    for 道 in _pyたち(根たち, 避ける):
        木 = _読む(道)
        if 木 is None:
            continue
        相対 = os.path.relpath(os.path.abspath(道), 基).replace("\\", "/")
        for n in ast.walk(木):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if n.name.startswith("test"):
                    continue                      # pytest が呼び手
                if n.decorator_list:
                    continue                      # 飾りで配線される口は対象外
                if 形.match(n.name):
                    定義.setdefault(n.name, f"{相対}:{n.lineno}")
            elif isinstance(n, ast.Attribute):
                参照.add(n.attr)
            elif isinstance(n, ast.Name):
                参照.add(n.id)
            elif isinstance(n, ast.alias):
                参照.add((n.asname or n.name).rpartition(".")[2])
                参照.add(n.name.rpartition(".")[2])  # `as` で呼んでも元の名の呼び手
    return 定義, 参照


def 許可の理由が足りない(許す: Mapping[str, str]) -> list[str]:
    """理由が空か短すぎる許可の名前。"""
    return sorted(名 for 名, 訳 in 許す.items() if not 訳 or len(訳.strip()) < 最短の理由)


def 孤児を探す(根たち: Iterable[str], *, 形: re.Pattern[str] = 既定の形, 避ける: re.Pattern[str] = 既定の避ける,
            許す: Mapping[str, str] | None = None) -> dict[str, str]:
    """配線の形をしているのに、木のどこからも参照されていない関数 {名: 道:行}。"""
    許す = dict(許す or {})
    足りない = 許可の理由が足りない(許す)
    if 足りない:
        raise ValueError("許す には理由が要ります（10 字以上）: " + ", ".join(足りない))
    定義, 参照 = 定義と参照(根たち, 形=形, 避ける=避ける)
    return {名: 場 for 名, 場 in sorted(定義.items()) if 名 not in 許す and 名 not in 参照}


find_orphans = 孤児を探す
