# -*- coding: utf-8 -*-
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from no_caller_guard import 孤児を探す, find_orphans, 既定の形
from no_caller_guard.__main__ import main

ROOT = Path(__file__).resolve().parents[1]


def 書く(根: Path, 名: str, 中身: str) -> None:
    道 = 根 / 名
    道.parent.mkdir(parents=True, exist_ok=True)
    道.write_text(textwrap.dedent(中身), encoding="utf-8")


def test_呼ばれていない起動フックは孤児(tmp_path):
    書く(tmp_path, "app/boot.py", """
        def 起動時に焼く():
            pass
        def run_startup_preflight():
            pass
        def ふつうの関数():
            pass
    """)
    出 = 孤児を探す([str(tmp_path)])
    assert set(出) == {"起動時に焼く", "run_startup_preflight"}
    assert 出["起動時に焼く"] == "app/boot.py:2"


def test_名前でも属性でもimportでも呼び手と数える(tmp_path):
    書く(tmp_path, "app/hooks.py", """
        def wire_db(): pass
        def on_start_cache(): pass
        def 起動時に温める(): pass
        def 鍵を繋ぐ(): pass
    """)
    書く(tmp_path, "app/main.py", """
        from app.hooks import wire_db
        from app.hooks import 起動時に温める as 温める
        import app.hooks as h
        wire_db()
        h.on_start_cache()
        温める()
        callbacks = [h.鍵を繋ぐ]
    """)
    assert 孤児を探す([str(tmp_path)]) == {}


def test_別の木に居る呼び手も数える(tmp_path):
    書く(tmp_path, "lib/x.py", "def wire_logging():\n    pass\n")
    書く(tmp_path, "launcher/run.py", "import x\nx.wire_logging()\n")
    assert 孤児を探す([str(tmp_path / "lib")]) == {"wire_logging": "x.py:1"}
    assert 孤児を探す([str(tmp_path / "lib"), str(tmp_path / "launcher")]) == {}


def test_飾りの付いた口とテストは数えない(tmp_path):
    書く(tmp_path, "app/routes.py", """
        import functools
        @functools.cache
        def wire_routes(): pass
        def test_wire_hook(): pass
    """)
    assert 孤児を探す([str(tmp_path)]) == {}


def test_避ける所は読まない(tmp_path):
    書く(tmp_path, ".venv/lib/pkg.py", "def wire_x(): pass\n")
    書く(tmp_path, "node_modules/a/b.py", "def wire_y(): pass\n")
    書く(tmp_path, "src/ok.py", "x = 1\n")
    assert 孤児を探す([str(tmp_path)]) == {}


def test_許すには理由が要る(tmp_path):
    書く(tmp_path, "app/a.py", "def wire_plugin(): pass\n")
    assert 孤児を探す([str(tmp_path)], 許す={"wire_plugin": "外のプラグインが名前で探して呼ぶ口"}) == {}
    with pytest.raises(ValueError):
        孤児を探す([str(tmp_path)], 許す={"wire_plugin": ""})
    with pytest.raises(ValueError):
        孤児を探す([str(tmp_path)], 許す={"wire_plugin": "short"})


def test_形は変えられる(tmp_path):
    書く(tmp_path, "app/a.py", "def setup_mail(): pass\ndef wire_mail(): pass\n")
    assert set(孤児を探す([str(tmp_path)], 形=re.compile(r"^setup_.+"))) == {"setup_mail"}
    assert find_orphans is 孤児を探す


def test_読めないファイルは飛ばす(tmp_path):
    書く(tmp_path, "app/broken.py", "def wire_x(:\n")
    書く(tmp_path, "app/ok.py", "def wire_y(): pass\n")
    assert 孤児を探す([str(tmp_path)]) == {"wire_y": "app/ok.py:1"}


def test_CLIは孤児が居れば1で名前と場所を出す(tmp_path, capsys):
    書く(tmp_path, "app/a.py", "def wire_queue(): pass\n")
    assert main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "wire_queue" in out and "app/a.py:1" in out
    assert main([str(tmp_path), "--allow", "wire_queue=キューの外から名前で呼ばれる"]) == 0
    assert main([str(tmp_path), "--allow", "wire_queue="]) == 2


def test_python_mで動く(tmp_path):
    書く(tmp_path, "app/a.py", "def 起動時に掃く(): pass\n")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}   # Windows consoles default to cp932
    r = subprocess.run([sys.executable, "-m", "no_caller_guard", str(tmp_path)], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 1 and "起動時に掃く" in r.stdout


def test_このリポジトリ自身に孤児は居ない():
    assert 孤児を探す([str(ROOT / "no_caller_guard")]) == {}


def test_既定の形はフィオの形を含む():
    for 名 in ("起動時に焼く", "停止時に畳む", "_焼きを促す", "記憶を配線", "次へ移る", "鍵を繋ぐ",
              "run_startup_preflight", "wire_db", "reload_hook", "on_start_x"):
        assert 既定の形.match(名), 名
    for 名 in ("main", "load", "hook", "起動時"):
        assert not 既定の形.match(名), 名
