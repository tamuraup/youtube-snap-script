import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict

from yt_dlp import YoutubeDL
from PIL import Image

from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import glob
from capture import capture_youtube_frames

# .env 読み込み
load_dotenv()

# 環境変数から接続URL取得
DATABASE_URL = os.getenv("DATABASE_URL")
OUTPUT_DIR = os.getenv("CAPTURE_DIR")
THUMBNAIL_DIR = os.getenv("THUMBNAIL_DIR")

QUEUE_TABLE_NAME = "queues"
VIDEO_TABLE_NAME = "videos"


@dataclass
class Queue:
    id: str
    url: str
    position: int
    failed_at: Optional[datetime] = None


def make_thumbnail(input_path, output_path, max_size=(300, 300), quality=85):
    """
    画像ファイルのサムネイルを作成する。

    Parameters:
        input_path: 元画像のパス
        output_path: 出力サムネイルのパス
        max_size: サムネイルの最大サイズ (幅, 高さ)
        quality: JPEG保存時の品質（1〜95）
    """
    with Image.open(input_path) as img:
        # 縦横比を保ったままリサイズ
        img.thumbnail(max_size)

        # RGBA 画像などを JPEG で保存できるよう変換
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        # JPEG 形式で保存（ファイル拡張子に合わせて自動判定も可能）
        img.save(output_path, "JPEG", quality=quality, optimize=True)


def register_video(conn, queue: Queue):
    info = get_video_info(queue.url, THUMBNAIL_DIR)
    thumbnail_path = info.get('thumbnail')
    if thumbnail_path:
        thumbnail_name = os.path.basename(thumbnail_path)
    else:
        thumbnail_name = None
    _result = conn.execute(
        text(
            f"insert into {VIDEO_TABLE_NAME}(id,url,thumbnail_name,youtube_id,title) values(:id,:url,:thumbnail,:youtube_id,:title)"),
        {"id": queue.id,
         "url": queue.url,
         "thumbnail": thumbnail_name,
         "youtube_id": info["youtube_id"],
         "title": info["title"]}
    )


def _update_for_success(engine, queue: Queue, video_id: str):
    with engine.connect() as conn:
        _result = conn.execute(
            text(f"delete from {QUEUE_TABLE_NAME} WHERE id = :id"),
            {"id": queue.id}
        )

        result = conn.execute(
            text(f"select from {VIDEO_TABLE_NAME} WHERE youtube_id = :id"),
            {"id": video_id}
        )
        rows = result.fetchall()
        if len(rows) == 0:
            register_video(conn, queue)

        conn.commit()


def _update_for_failed(engine, _id: str):
    with engine.connect() as conn:
        _result = conn.execute(
            text(f"update {QUEUE_TABLE_NAME} set failed_at = NOW() WHERE id = :id"),
            {"id": _id}
        )
        conn.commit()


def retrieve_que_data(engine, limit=1) -> [Queue]:
    # SELECT クエリ
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT * FROM {QUEUE_TABLE_NAME} where failed_at is null limit {limit}"))
        rows = result.fetchall()
        rows = [Queue(id=row.id, url=row.url, position=row.position) for row in rows]
        return rows


def get_video_info(url: str, thumbnail_dir: str) -> Dict:
    ydl_opts = {
        "skip_download": True,
        "writethumbnail": True,
        "outtmpl": f"{thumbnail_dir}/%(id)s.%(ext)s",
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        res = dict(
            youtube_id=info['id'],
            title=info["title"],
        )
        ydl.download([url])
        youtube_id = info['id']
        matches = glob.glob(f"{thumbnail_dir}/{youtube_id}.*")
        if matches:
            res["thumbnail"] = matches[0]

        return res


if __name__ == '__main__':
    engine = create_engine(DATABASE_URL)
    for que in retrieve_que_data(engine):
        start_time = max(0, que.position - 2)
        try:
            video_id = capture_youtube_frames(que.url, start_time, 4, 1, OUTPUT_DIR)
        except:
            _update_for_failed(engine, que.id)
            continue
        _update_for_success(engine, que, video_id)
