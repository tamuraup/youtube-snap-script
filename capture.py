import os
import subprocess
from typing import List

from yt_dlp import YoutubeDL
from dotenv import load_dotenv
import tempfile
import shutil

# .env 読み込み
load_dotenv()
CAPTURE_DIR = os.getenv("CAPTURE_DIR")


def capture_youtube_frames(video_url: str, start_time: float, duration: float, interval: float,
                           output_dir=CAPTURE_DIR) -> str:
    """
    yt-dlpで動画のストリームURLを取得し、指定時間・指定間隔でキャプチャを保存
    """
    ydl_opts = {'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4', 'quiet': True}

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=False)
        mp4_formats = [x for x in info['formats'] if x.get('ext', None) == 'mp4' and x.get('protocol', None) == 'https']

        mp = dict()
        for f in mp4_formats:
            if f['format_note'] not in mp:
                mp[f['format_note'].zfill(12)] = f
        mp4_formats = list(reversed([mp[k] for k in sorted(mp.keys())]))
        # mp4_formats = [mp[k] for k in sorted(mp.keys())]

    for _format in mp4_formats[:3]:
        try:
            stream_url = _format['url']
            video_id = info.get('id', 'video')

            temp_dir = tempfile.TemporaryDirectory()
            temp_out_dir = os.path.join(temp_dir.name, video_id)
            os.makedirs(temp_out_dir, exist_ok=True)
            try:
                _capture_process(stream_url, video_id, start_time, duration, interval, temp_out_dir)
                _rename_capture_files(temp_out_dir, start_time, interval)
                # 全部正常に完了したら最終ディレクトリへ移動
                # file_names = [f for f in os.listdir(temp_dir.name) if f.endswith("jpg")]
                # for file_name in file_names:
                #     src_path = os.path.join(temp_dir.name, file_name)
                #     dst_path = os.path.join(output_dir, file_name)
                dst_path = os.path.join(output_dir, video_id)
                move_dir_merge(temp_out_dir, dst_path)

                return video_id
            finally:
                # 一時ディレクトリを削除
                temp_dir.cleanup()

        except Exception as e:
            print("処理中にエラーが発生:", e)
            pass

    err_msg = "処理できる動画フォーマットが見つかりませんでした"
    print(err_msg)
    raise Exception(err_msg)


def _capture_process(stream_url: str,
                     video_id: str,
                     start_time: float,
                     duration: float,
                     interval: float,
                     output_dir: str, ):
    filename_pattern = os.path.join(output_dir, f"{video_id}_%04d.jpg")

    # ffmpeg コマンド
    cmd = [
        "ffmpeg",
        "-ss", str(start_time),
        "-t", str(duration),
        "-i", stream_url,
        "-vf", f"fps=1/{interval}",
        "-q:v", "2",
        "-y",
        filename_pattern
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"キャプチャ完了:{video_id}")


def _rename_capture_files(d: str, start_time, interval):
    files = [f for f in sorted(list(os.listdir(d))) if f.endswith("jpg")]
    for i, file_name in enumerate(files):
        t = int((start_time + interval * i) * 1000)
        t = str(t).zfill(8)
        f = file_name.split('_')[0]
        new_file_name = f"{f}_{t}.jpg"
        src_path = os.path.join(d, file_name)
        dst_path = os.path.join(d, new_file_name)
        shutil.move(src_path, dst_path)


def move_dir_merge(src_dir: str, dst_dir: str):
    """
    src_dir の中身を dst_dir に移動（マージ）する。
    dst_dir が存在しなければ作成。
    ファイル名が重複した場合は上書き。
    ディレクトリは再帰的にマージ。
    """
    if not os.path.isdir(src_dir):
        raise ValueError(f"{src_dir} はディレクトリではありません")

    # 移動先ディレクトリがなければ作成
    os.makedirs(dst_dir, exist_ok=True)

    for item in os.listdir(src_dir):
        src_path = os.path.join(src_dir, item)
        dst_path = os.path.join(dst_dir, item)

        if os.path.isdir(src_path):
            continue
        else:
            # ファイルは上書きで移動
            shutil.move(src_path, dst_path)


if __name__ == '__main__':
    capture_youtube_frames(
        "https://www.youtube.com/watch?v=Bq4rmeIvJbs",
        start_time=200,
        duration=3,
        interval=1
    )
