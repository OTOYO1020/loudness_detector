# Loudness Segment Detector

ローカルの動画/音声ファイル、または YouTube URL から、指定した RMS 音量しきい値以上の時間帯を抽出する Python CLI ツールです。

## 前提

- Python 3.10 以上
- `ffmpeg` がインストールされ、PATH から実行できること
- YouTube URL を使う場合は、`yt-dlp` がインストールされていること

macOS の例:

```bash
brew install ffmpeg
```

Ubuntu/Debian の例:

```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

## セットアップ

開発中にこのディレクトリから実行するだけなら、依存関係を入れます。

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

アプリケーションとしてインストールする場合は、次のようにします。

```bash
python -m venv .venv
source .venv/bin/activate
pip install .
```

開発しながら使う場合は、編集内容がすぐ反映される editable install が便利です。

```bash
pip install -e ".[dev]"
```

## 実行例

ローカルファイル:

```bash
python -m app.main --input sample.mp4 --threshold 0.12 --window 0.5 --min-duration 1.0 --merge-gap 0.5 --json-out result.json
```

インストール後は、同じ処理を `loudness-detect` コマンドで実行できます。

```bash
loudness-detect --input sample.mp4 --threshold 0.12 --window 0.5 --min-duration 1.0 --merge-gap 0.5 --json-out result.json
```

YouTube URL:

```bash
python -m app.main --url "https://www.youtube.com/watch?v=VIDEO_ID" --threshold 0.12 --window 0.5 --min-duration 1.0 --merge-gap 0.5 --json-out result.json
```

インストール後:

```bash
loudness-detect --url "https://www.youtube.com/watch?v=VIDEO_ID" --threshold 0.12 --window 0.5 --min-duration 1.0 --merge-gap 0.5 --json-out result.json
```

## Web フロント

YouTube リンク、音量しきい値、解析 Window をブラウザから指定するフロントも起動できます。

```bash
pip install .
loudness-detect-web
```

起動後、ブラウザで以下を開きます。

```text
http://127.0.0.1:8000
```

ポートを変える場合:

```bash
loudness-detect-web --port 8080
```

### デスクトップ起動アイコン

macOS では `scripts/start_loudness_detector.command` をデスクトップへコピーして実行権限を付けると、ダブルクリックで Web フロントを起動できます。

```bash
cp scripts/start_loudness_detector.command ~/Desktop/Loudness\ Detector.command
chmod +x ~/Desktop/Loudness\ Detector.command
```

Windows では `scripts/start_loudness_detector.bat` のショートカットをデスクトップへ作成してください。ショートカット名を `Loudness Detector` などにすると、ダブルクリックで起動できます。`.bat` 本体を移動する場合は、プロジェクト内の `scripts` フォルダにある状態を保つか、ショートカットを使ってください。

どちらの起動アイコンも `http://127.0.0.1:8000` を開き、サーバが未起動なら自動で `python -m app.web --host 127.0.0.1 --port 8000` 相当を実行します。共通処理は `scripts/start_loudness_detector.py` にあります。

対応入力形式:

- `.mp4`
- `.mp3`
- `.wav`

CLI は入力ファイルを `ffmpeg` で mono / 16kHz の WAV に変換し、0.5 秒ごとの RMS 音量を計算します。しきい値以上の区間を検出し、連続区間と 0.5 秒以内に離れた区間を結合し、1.0 秒未満の短い区間を除外します。

YouTube URL を指定した場合は、`yt-dlp` で一時ディレクトリへ音声/動画を取得してから同じ処理を行います。ダウンロードした一時ファイルは処理後に削除されます。

標準出力には以下のような一覧が表示されます。

```text
02:22 - 03:10
04:05 - 04:18
```

JSON 出力例:

```json
{
  "input": "sample.mp4",
  "threshold": 0.12,
  "window": 0.5,
  "segments": [
    {
      "start": "0:02:22",
      "end": "0:03:10",
      "label": "0:02:22 - 0:03:10"
    }
  ]
}
```

## テスト

```bash
pip install -e ".[dev]"
pytest
```

## 配布用パッケージの作成

wheel と source distribution を作る場合:

```bash
pip install build
python -m build
```

生成物は `dist/` に出力されます。

## エラーハンドリング

以下の場合はエラーメッセージを標準エラーに表示し、終了コード `1` で終了します。

- 入力ファイルが存在しない
- 入力形式が `.mp4`, `.mp3`, `.wav` 以外
- `ffmpeg` が見つからない
- `yt-dlp` が未インストール、または YouTube から取得できない
- `threshold` が 0 未満または 1 超過
