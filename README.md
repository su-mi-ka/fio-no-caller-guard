# fio-no-caller-guard

**受け口が在るのに、呼び手が居ない**関数を、木全体の AST を数えて見つけます。
起動フックや「これを繋ぐ」口は、誰にも呼ばれなくても例外を出さず、テストも全部通ります。
赤くならない形なので、機械で数える以外に見つける方法がありません。

Finds functions that look like wiring — startup hooks, "connect this" entry points — but are never
referenced anywhere in the tree. They raise nothing and every test stays green; they are simply never
called. Counting the real tree is the only way to see them.

自律エージェント「フィオ」の柵（テスト）を、そのまま切り出した物です。
フィオでは、一件見つけて木を数え直したら四件ありました。起動時の焼き手は一度も呼ばれず、
「焼き待ち」の印だけが積もっていました。

## 使い方 / Usage

```
pip install -e .
no-caller-guard src/ launcher/            # 0: all wired / 1: orphans listed / 2: bad arguments
no-caller-guard src/ --allow wire_plugin="a plugin host looks it up by name"
python -m no_caller_guard src/ --pattern "^(setup_|wire_).+"
```

pytest の柵として:

```python
from no_caller_guard import 孤児を探す   # find_orphans

許す = {"wire_plugin": "外のプラグインが名前で探して呼ぶ口"}

def test_配線の形をした名前は必ず呼ばれている():
    孤児 = 孤児を探す(["src", "launcher"], 許す=許す)
    assert not 孤児, 孤児        # {"起動時に焼く": "src/boot.py:12", ...}
```

## 何を数えるか / What counts

- 見るのは**配線の形をした名前**だけです。既定は `起動時に…` `停止時に…` `…を促す` `…を配線` `…へ移る`
  `…を繋ぐ` `run_startup…` `wire_…` `…_hook` `on_start…`。`形=`（`--pattern`）で変えられます。
- **飾り（デコレータ）の付いた関数は数えません。**`@app.route` や `@client.event` は名前で呼ばれない配線です。
- `test` で始まる関数は数えません（pytest が呼び手です）。
- 参照は名前・属性・import（`as` の別名と元の名の両方）で数えます。渡した木のどこかに同じ名前が一度でも
  出れば、呼び手が居るとみなします。
- 意図して置く受け口は `許す` に**理由つきで**足します。10 字未満の理由は受け付けません
  （「赤いから足す」は柵を外すのと同じです）。

## 見えない物 / Limits

- 名前で数えるので、`getattr(obj, "wire_" + x)` のような文字列での呼び出しは見えません。その口は `許す` へ。
- 同じ名前の別の関数が呼ばれていても「呼び手が居る」と数えます（見逃す側に倒れます。誤って赤くはしません）。
- 呼び手が別のリポジトリに居るなら、その木も一緒に渡してください。

## テスト

```
pip install -e .[dev]
pytest
```

依存はありません（標準ライブラリだけ）。

## License

MIT
