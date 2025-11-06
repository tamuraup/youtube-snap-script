import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy import create_engine, text
from dotenv import load_dotenv

from capture import capture_youtube_frames

# .env 読み込み
load_dotenv()

# 環境変数から接続URL取得
DATABASE_URL = os.getenv("DATABASE_URL")
OUTPUT_DIR = os.getenv("CAPTURE_DIR")

QUEUE_TABLE_NAME = "queues"


@dataclass
class Queue:
    id: str
    url: str
    position: int
    failed_at: Optional[datetime] = None


def register_video_data(engine, queue: Queue, video_id: str):
    # register or update details
    pass


def _update_for_success(engine, queue: Queue, video_id: str):
    with engine.connect() as conn:
        _result = conn.execute(
            text(f"delete from f{QUEUE_TABLE_NAME} WHERE id = :id"),
            {"id": queue.id}
        )

        conn.commit()


def _update_for_failed(engine, _id: str):
    with engine.connect() as conn:
        _result = conn.execute(
            text(f"update f{QUEUE_TABLE_NAME} set failed_at = NOW() WHERE id = :id"),
            {"id": _id}
        )
        conn.commit()


def retreave_que_data(engine, limit=1) -> [Queue]:
    # SELECT クエリ
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT * FROM f{QUEUE_TABLE_NAME} where failed_at is null limit {limit}"))
        rows = result.fetchall()
        rows = [Queue(id=row.id, url=row.url, position=row.position) for row in rows]
        return rows


if __name__ == '__main__':
    engine = create_engine(DATABASE_URL)
    for que in retreave_que_data(engine):
        start_time = max(0, que.position - 2)
        try:
            video_id = capture_youtube_frames(que.url, start_time, 4, 1, OUTPUT_DIR)
        except:
            _update_for_failed(engine, que.id)
            continue
        _update_for_success(engine, que.id, video_id)
