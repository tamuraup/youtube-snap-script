import os
import subprocess
from yt_dlp import YoutubeDL
from dotenv import load_dotenv
import tempfile
import shutil

# .env 読み込み
load_dotenv()
CAPTURE_DIR = os.getenv("CAPTURE_DIR")


def capture_youtube_frames(video_url: str, start_time: float, duration: float, interval: float,
                           output_dir=CAPTURE_DIR) -> bool:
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
        # mp4_formats = list(reversed([mp[k] for k in sorted(mp.keys())]))
        mp4_formats = [mp[k] for k in sorted(mp.keys())]

    for _format in mp4_formats[:3]:
        try:
            stream_url = _format['url']
            video_id = info.get('id', 'video')

            temp_dir = tempfile.TemporaryDirectory()
            try:
                capture_process(stream_url, video_id, start_time, duration, interval, temp_dir.name)
                _rename_capture_files(temp_dir.name, start_time, interval)
                # 全部正常に完了したら最終ディレクトリへ移動
                for file_name in os.listdir(temp_dir.name):
                    src_path = os.path.join(temp_dir.name, file_name)
                    dst_path = os.path.join(output_dir, file_name)
                    shutil.move(src_path, dst_path)

                return True
            finally:
                # 一時ディレクトリを削除
                temp_dir.cleanup()

        except Exception as e:
            print("処理中にエラーが発生:", e)
            pass

    return False


def capture_process(stream_url: str,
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


if __name__ == '__main__':
    capture_youtube_frames(
        "https://www.youtube.com/watch?v=Bq4rmeIvJbs",
        start_time=2394,
        duration=3,
        interval=0.5
    )
