# YouTube キャプチャツール

指定した YouTube 動画の任意の秒数から、指定した間隔で画像をキャプチャし、ローカルに保存するツールです。

**一部のコード・ドキュメントは OpenAI ChatGPT によって生成されました。**

## 必要なライブラリ

- `yt-dlp`: YouTube の動画ストリームを取得するライブラリ
- `ffmpeg`: 動画からフレームを抽出するツール
- `python-dotenv`: `.env` ファイルから設定を読み込むためのライブラリ

## インストール

1. 必要なライブラリをインストールします。

   ```bash
   pip install -r requirements.txt
   ```

2. `ffmpeg` をインストールします。

   ```bash
   sudo apt install ffmpeg
   ```

## `.env` 設定

キャプチャ画像を保存するディレクトリを `.env` ファイルで設定します。

```bash
# .env
CAPTURE_DIR=/path/to/save/captures
```

## 使用方法

以下のように動画 URL とキャプチャ設定を指定して実行します。

```python
from capture_tool import capture_youtube_frames

capture_youtube_frames(
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # YouTube 動画のURL
    start_time=60,  # キャプチャ開始秒数
    duration=5,  # キャプチャする秒数
    interval=0.5  # キャプチャ間隔（秒）
)
```

- `start_time`: キャプチャを開始する秒数
- `duration`: キャプチャする期間（秒）
- `interval`: キャプチャ間隔（秒）

キャプチャされた画像は、`.env` で指定したディレクトリに保存されます。
