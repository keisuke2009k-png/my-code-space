"""
作曲・最終出力モジュール
カット連結・音声ミックス・エンコード・メタデータ埋め込み
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import subprocess
import shutil

from moviepy import (
    VideoClip, AudioClip, CompositeAudioClip, concatenate_audioclips,
    concatenate_videoclips, vfx, afx
)
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.audio.io.AudioFileClip import AudioFileClip
import numpy as np

from config import (
    VIDEO_WIDTH, VIDEO_HEIGHT, FPS, OUTPUT_CONFIG, AUDIO, DEBUG,
    OUTPUT_DIR
)
from renderer import render_episode, CutRenderer


@dataclass
class EpisodeMetadata:
    episode: int
    title: str
    subtitle: str
    duration: float
    cut_count: int
    key_prophecy: str
    next_prophecy: str
    characters: List[str]


class AudioMixer:
    """音声ミキサー（BGM・SE・環境音の統合）"""

    def __init__(self, assets_dir: Path):
        self.assets_dir = assets_dir
        self.bgm_cache: Dict[str, AudioClip] = {}

    def get_bgm(self, phase: str, duration: float) -> Optional[AudioClip]:
        """フェーズ別BGM取得"""
        bgm_map = {
            "平穏": "bgm_calm_ambient",
            "違和感": "bgm_tension_low",
            "崩壊": "bgm_tension_high",
            "偽のエンド": "bgm_relief",
            "正体判明": "bgm_reveal",
            "目標とカウントダウン": "bgm_countdown",
            "衝突と暗転": "bgm_climax",
            "静かな生還": "bgm_aftermath",
            "新たな謎": "bgm_mystery",
            "次回予告": "bgm_ending",
        }
        key = bgm_map.get(phase)
        if not key:
            return None

        path = self.assets_dir / "bgm" / f"{key}.wav"
        if path.exists():
            clip = AudioFileClip(str(path))
            if AUDIO.AMBIENT_LOOP:
                clip = clip.with_effects([afx.AudioLoop(duration=duration)])
            else:
                clip = clip.with_duration(duration)
            return clip.volumex(10**(AUDIO.VOLUME.get("bgm", -24)/20))

        # プログラマティック生成（簡易）
        return self._generate_bgm(phase, duration)

    def _generate_bgm(self, phase: str, duration: float) -> AudioClip:
        """フェーズ別簡易BGM生成"""
        sr = AUDIO.sample_rate

        def make_bgm(t):
            n = int(t * sr)
            wave = np.zeros(n)

            if phase == "平穏":
                # 穏やかなサイン波 + 微細ノイズ
                wave = 0.05 * np.sin(2 * np.pi * 110 * np.arange(n) / sr)
                wave += 0.01 * np.random.uniform(-1, 1, n)
            elif phase in ["違和感", "崩壊"]:
                # 不協和音・低周波ドローン
                wave = 0.1 * np.sin(2 * np.pi * 55 * np.arange(n) / sr)
                wave += 0.05 * np.sin(2 * np.pi * 82.4 * np.arange(n) / sr)  # 不協和
                wave *= np.exp(-np.arange(n) / (sr * 10))
            elif phase == "偽のエンド":
                # メジャーコード・安心感
                wave = 0.08 * (np.sin(2*np.pi*220*np.arange(n)/sr) +
                               0.5*np.sin(2*np.pi*330*np.arange(n)/sr) +
                               0.3*np.sin(2*np.pi*440*np.arange(n)/sr))
            elif phase == "目標とカウントダウン":
                # クリック音ベースのリズム
                wave = np.zeros(n)
                for i in range(int(duration)):
                    pos = int(i * sr)
                    if pos < n:
                        wave[pos:min(pos+int(0.05*sr), n)] = np.sin(2*np.pi*800*np.arange(min(int(0.05*sr), n-pos))/sr)
            elif phase in ["衝突と暗転", "正体判明"]:
                # カオティック・ハイテンション
                wave = 0.15 * np.random.uniform(-1, 1, n) * np.exp(-np.arange(n)/(sr*2))
            else:
                wave = 0.02 * np.random.uniform(-1, 1, n)

            return np.column_stack([wave, wave])

        return AudioClip(make_bgm, duration=duration, fps=sr).volumex(0.3)

    def mix_audio(self, clips: List[VideoClip], episode_data: Dict) -> CompositeAudioClip:
        """全カットの音声ミックス（環境音・BGM・SE統合）"""
        audio_tracks = []

        for i, clip in enumerate(clips):
            cut_data = episode_data["cuts"][i]
            phase = cut_data["phase"]
            duration = cut_data["duration"]

            # 1. カット自体の音声（SE）
            if clip.audio:
                audio_tracks.append(clip.audio.with_start(sum(c["duration"] for c in episode_data["cuts"][:i])))

            # 2. 環境音（継続的）
            ambient_key = "sfx_ambient_night" if "night" in str(cut_data.get("visual", "")).lower() else "sfx_ambient_day"
            # 環境音は別トラックで継続管理（簡易：各カットごと）

        # 簡易実装：全カット音声を連結
        all_audio = [c.audio for c in clips if c.audio]
        if all_audio:
            return CompositeAudioClip(all_audio)
        return None


class VideoComposer:
    """動画合成・出力"""

    def __init__(self, assets_dir: Path, output_dir: Path):
        self.assets_dir = assets_dir
        self.output_dir = output_dir
        self.audio_mixer = AudioMixer(assets_dir)
        self.cut_renderer = CutRenderer(assets_dir)

    def compose_episode(self, episode_json: Dict, preview: bool = False) -> Path:
        """エピソード合成・出力"""
        ep_num = episode_json["episode"]
        title = episode_json["title"]

        print(f"[Composer] Rendering Episode {ep_num}: {title}")

        # 1. カットごとレンダリング
        cuts = []
        for cut_data in episode_json["cuts"]:
            from renderer import CutSpec
            spec = CutSpec(**cut_data)
            cut_clip = self.cut_renderer.render_cut(spec)
            cuts.append(cut_clip)

        # 2. カット連結
        transition = 0.1  # 100ms クロスフェード
        if DEBUG.get("render_preview_only", False):
            transition = 0

        video = concatenate_videoclips(cuts, method="compose", padding=-transition)

        # 3. 音声ミックス
        audio = self.audio_mixer.mix_audio(cuts, episode_json)
        if audio:
            video = video.with_audio(audio)

        # 4. プレビュー用リサイズ
        if preview or DEBUG.get("render_preview_only", False):
            scale = DEBUG.get("preview_scale", 0.5)
            video = video.with_effects([vfx.Resize(scale)])

        # 5. 出力
        output_path = self.output_dir / f"ep{ep_num:02d}_{title}.mp4"
        self.output_dir.mkdir(parents=True, exist_ok=True)

        print(f"[Composer] Writing to {output_path}")

        # Handle skip_audio for resource-constrained environments
        skip_audio = DEBUG.get("skip_audio", False) or preview
        write_kwargs = {
            "fps": FPS,
            "codec": OUTPUT_CONFIG["codec"],
            "preset": OUTPUT_CONFIG["preset"],
            "bitrate": OUTPUT_CONFIG.get("bitrate", "5000k") if not preview else OUTPUT_CONFIG.get("preview_bitrate", "1000k"),
            "pixel_format": OUTPUT_CONFIG["pix_fmt"],
            "threads": OUTPUT_CONFIG["threads"],
            "logger": "bar" if not DEBUG.get("render_preview_only") else None
        }
        if not skip_audio:
            write_kwargs["audio_codec"] = OUTPUT_CONFIG["audio_codec"]
            write_kwargs["audio_bitrate"] = OUTPUT_CONFIG["audio_bitrate"]
        else:
            # Remove audio track if present
            if video.audio:
                video = video.without_audio()

        video.write_videofile(str(output_path), **write_kwargs)

        # 6. メタデータJSON出力
        meta = EpisodeMetadata(
            episode=ep_num,
            title=title,
            subtitle=episode_json.get("subtitle", ""),
            duration=video.duration,
            cut_count=len(cuts),
            key_prophecy=episode_json.get("metadata", {}).get("key_prophecy", ""),
            next_prophecy=episode_json.get("metadata", {}).get("next_prophecy", ""),
            characters=list(set(c.get("char", "") for c in episode_json["cuts"] if c.get("char") != "none"))
        )
        meta_path = self.output_dir / f"ep{ep_num:02d}_meta.json"
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta.__dict__, f, ensure_ascii=False, indent=2)

        video.close()
        for c in cuts:
            c.close()

        return output_path

    def compose_series(self, episode_jsons: List[Dict], preview: bool = False) -> List[Path]:
        """シリーズ全話一括出力"""
        outputs = []
        for ep_json in episode_jsons:
            out = self.compose_episode(ep_json, preview)
            outputs.append(out)
        return outputs


def create_placeholder_assets(assets_dir: Path):
    """プレースホルダーアセット自動生成（開発用）"""
    dirs = [
        "fonts", "sfx", "bgm", "bg", "char/kaito", "char/misaki",
        "char/professor", "char/system", "ui"
    ]
    for d in dirs:
        (assets_dir / d).mkdir(parents=True, exist_ok=True)

    # フォント情報ファイル
    (assets_dir / "fonts" / "README.txt").write_text(
        "Place NotoSansJP-Black.ttf and JetBrainsMono-Regular.ttf here\n"
        "Download from: https://github.com/googlefonts/noto-cjk / https://github.com/JetBrains/JetBrainsMono"
    )

    # 簡易効果音生成（無音wavプレースホルダー）
    import wave
    for sfx in ["notify", "glitch", "heartbeat", "ambient_day", "ambient_night", "app_open", "countdown"]:
        path = assets_dir / "sfx" / f"sfx_{sfx}.wav"
        if not path.exists():
            with wave.open(str(path), 'wb') as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(48000)
                wf.writeframes(b'\x00' * 48000 * 2 * 2)  # 1秒無音

    print(f"[Assets] Placeholder structure created at {assets_dir}")


if __name__ == "__main__":
    # 単体テスト用
    assets = Path(__file__).parent / "assets"
    create_placeholder_assets(assets)