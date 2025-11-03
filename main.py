import os
import subprocess
from yt_dlp import YoutubeDL
from dotenv import load_dotenv

# .env 読み込み
load_dotenv()
CAPTURE_DIR = os.getenv("CAPTURE_DIR")
if not CAPTURE_DIR:
    raise EnvironmentError("CAPTURE_DIR が設定されていません")
os.makedirs(CAPTURE_DIR, exist_ok=True)


def capture_youtube_frames(video_url: str, start_time: float, duration: float, interval: float):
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
        mp4_formats = [mp[k] for k in sorted(mp.keys())]

        stream_url = mp4_formats[-1]['url']
        video_id = info.get('id', 'video')

    # 保存ファイルパターン
    filename_pattern = os.path.join(CAPTURE_DIR, f"{video_id}_%03d.png")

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
    print(f"✅ キャプチャ完了: {CAPTURE_DIR}")


if __name__ == '__main__':
    capture_youtube_frames(
        "https://www.youtube.com/watch?v=Bq4rmeIvJbs",
        start_time=2394,
        duration=2,
        interval=0.5
    )
