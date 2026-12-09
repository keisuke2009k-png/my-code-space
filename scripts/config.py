"""
設定・定数モジュール
動画生成パイプライン全体で共有する設定値を定義
"""

from dataclasses import dataclass
from typing import Dict, Tuple
from pathlib import Path

# ============================================================
# 基本設定
# ============================================================
BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
EPISODES_DIR = BASE_DIR / "episodes"
OUTPUT_DIR = BASE_DIR / "output"

# 解像度・フレームレート（ショート動画標準：9:16 縦長）
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30

# ============================================================
# カラーパレット（series_bible.md 準拠）
# ============================================================
@dataclass(frozen=True)
class ColorPalette:
    # フェーズ別背景色
    PHASE_BG: Dict[str, str] = None  # type: ignore

    # アクセント色
    ACCENT: Dict[str, str] = None  # type: ignore

    # テロップ色
    TELOP: Dict[str, str] = None  # type: ignore


def _default_colors() -> ColorPalette:
    """ColorPaletteのデフォルト値を生成（mutable default回避）"""
    return ColorPalette(
        PHASE_BG={
            "平穏": "#1A1A2E",      # クールグレー
            "違和感": "#0F0F23",    # ディープブルー
            "崩壊": "#2D0A0A",      # ダークレッド
            "偽のエンド": "#0A2D1A", # ソフトグリーン
            "正体判明": "#000000",   # モノクロ基調
            "目標とカウントダウン": "#000000", # 真っ黒
            "衝突と暗転": "#1A0A1A", # 高コントラスト
            "静かな生還": "#F5F0E8", # ウォームホワイト
            "新たな謎": "#0A0A0A",   # 徐々に暗転
            "次回予告": "#000000",   # 真っ黒
        },
        ACCENT={
            "シアン": "#00FFFF",
            "パープル": "#8A2BE2",
            "赤": "#FF0000",
            "ゴールド": "#FFD700",
            "白": "#FFFFFF",
            "緑": "#00FF7F",
        },
        TELOP={
            "normal": "#FFFFFF",
            "emphasis": "#FF0000",
            "prophecy": "#FF0000",
            "countdown": "#FF0000",
            "title": "#FFFFFF",
            "ending": "#FFFFFF",
            "green": "#00FF7F",
            "cyan": "#00FFFF",
        }
    )


COLORS = _default_colors()

# ============================================================
# テロップスタイル定義
# ============================================================
@dataclass(frozen=True)
class TeletextStyle:
    font_family: str = "Noto Sans JP Black"
    font_size: int = 96  # ベースサイズ（画面幅85%に自動調整）
    line_height: float = 1.3
    stroke_width: int = 4
    stroke_color: str = "#000000"
    shadow_offset: Tuple[int, int] = (3, 3)
    shadow_color: str = "#00000080"
    position_y_ratio: float = 0.15  # 上から15%
    max_width_ratio: float = 0.85
    vertical_stretch: float = 1.2

TELOP_STYLE = TeletextStyle()

# スタイル別オーバーライド
TELOP_VARIANTS = {
    "normal": {},
    "emphasis": {"font_size": 110, "stroke_width": 6},
    "prophecy": {"font_size": 100, "stroke_width": 5, "letter_spacing": 2},
    "countdown": {"font_size": 200, "font_family": "JetBrains Mono", "stroke_width": 8},
    "title": {"font_size": 140, "stroke_width": 6, "position_y_ratio": 0.35},
    "ending": {"font_size": 160, "stroke_width": 8, "position_y_ratio": 0.45},
    "none": {"font_size": 0},
}

# ============================================================
# タイミング・テンポ設定
# ============================================================
@dataclass(frozen=True)
class TimingConfig:
    # フェーズ別デフォルト秒数（カットあたり）
    PHASE_DEFAULT_DURATION: Dict[str, float] = None  # type: ignore

    # 加速カーブ（崩壊・クライマックス用）
    ACCELERATION_CURVE: Dict[str, float] = None  # type: ignore

    # 「間」の無音黒画面最小秒数
    MIN_PAUSE_DURATION: float = 1.0

    # カット間トランジション
    CUT_TRANSITION_FRAMES: int = 3  # 0.1秒クロスフェード


def _default_timing() -> TimingConfig:
    """TimingConfigのデフォルト値を生成"""
    return TimingConfig(
        PHASE_DEFAULT_DURATION={
            "平穏": 2.0,
            "違和感": 1.5,
            "崩壊": 1.2,
            "偽のエンド": 2.0,
            "正体判明": 1.5,
            "目標とカウントダウン": 1.2,
            "衝突と暗転": 1.0,
            "静かな生還": 2.2,
            "新たな謎": 2.0,
            "次回予告": 3.0,
        },
        ACCELERATION_CURVE={
            "linear": 1.0,
            "ease_in": 0.7,
            "ease_out": 1.3,
            "sharp": 0.5,
        }
    )


TIMING = _default_timing()

# ============================================================
# 効果音キュー・音声設定
# ============================================================
@dataclass(frozen=True)
class AudioConfig:
    sample_rate: int = 48000
    bitrate: str = "192k"

    # 音量（dB）
    VOLUME: Dict[str, float] = None  # type: ignore

    # フェード
    FADE_IN_MS: int = 100
    FADE_OUT_MS: int = 200

    # 背景音ループ設定
    AMBIENT_LOOP: bool = True


def _default_audio() -> AudioConfig:
    """AudioConfigのデフォルト値を生成"""
    return AudioConfig(
        VOLUME={
            "sfx_notify": -6,
            "sfx_glitch": -12,
            "sfx_heartbeat": -18,
            "sfx_silence": -60,
            "sfx_ambient_day": -24,
            "sfx_ambient_night": -20,
            "sfx_app_open": -10,
            "sfx_countdown": -8,
            "sfx_signal_beep": -6,
            "sfx_static": -12,
            "sfx_transmit": -8,
            "sfx_alarm_low": -10,
            "sfx_ambient_hum": -20,
            "sfx_ambient_mars": -22,
        }
    )


AUDIO = _default_audio()

# ============================================================
# キャラクター・アセット設定
# ============================================================
CHARACTER_STATES = {
    "kaito": [
        "idle_phone", "scroll", "tired", "react", "peek", "confused",
        "dismiss", "shock", "panic", "desperate", "reboot", "relief",
        "sleep", "classroom", "pocket", "horror", "determined",
        "decision", "eye_closeup", "waiting", "phone_check", "walk_relief"
    ],
    "misaki": ["photo", "appear", "worried", "call"],
    "professor": ["speak", "write"],
    "system": ["glitch", "text_only"],
    # SIGNAL:VOID characters
    "mira": [
        "idle", "typing", "tired", "react", "peek", "shock", "horror",
        "determine", "relief", "grief", "eye_closeup", "old", "elder",
        "pod_entry", "wake", "amnesia", "new"
    ],
    "valerie": [
        "appear", "react", "shock", "determine", "horror", "grief",
        "eye_closeup", "return", "typing", "idle", "old", "sacrifice"
    ],
    "dr_chen": ["scan", "shock"],
    "commander": [
        "young", "idle", "typing", "react", "shock", "horror",
        "determine", "defiance", "plea", "relief", "middle", "old",
        "new", "amnesia", "smile"
    ],
    "mira18": ["emerge", "advisor", "elder", "fade", "final_log", "warning"],
    "shuttle_pilot": ["pilot"],
    "rover_descent": ["descent"]
}

# パララックス背景レイヤー構成
PARALLAX_LAYERS = {
    "bg_room_night": [
        {"file": "bg_room_night_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_room_night_mid.png", "speed": 0.3, "scale": 1.0},
        {"file": "bg_room_night_front.png", "speed": 0.6, "scale": 1.0},
    ],
    "bg_room_morning": [
        {"file": "bg_room_morning_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_room_morning_mid.png", "speed": 0.3, "scale": 1.0},
        {"file": "bg_room_morning_front.png", "speed": 0.6, "scale": 1.0},
    ],
    "bg_classroom": [
        {"file": "bg_classroom_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_classroom_mid.png", "speed": 0.2, "scale": 1.0},
    ],
    "bg_busstop": [
        {"file": "bg_busstop_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_busstop_mid.png", "speed": 0.4, "scale": 1.0},
    ],
    "bg_sunset": [
        {"file": "bg_sunset_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_sunset_mid.png", "speed": 0.2, "scale": 1.0},
    ],
    # SIGNAL:VOID parallax backgrounds
    "bg_comms_deck": [
        {"file": "bg_comms_deck_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_comms_deck_mid.png", "speed": 0.15, "scale": 1.0},
        {"file": "bg_comms_deck_front.png", "speed": 0.3, "scale": 1.0},
    ],
    "bg_command_deck": [
        {"file": "bg_command_deck_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_command_deck_mid.png", "speed": 0.15, "scale": 1.0},
        {"file": "bg_command_deck_front.png", "speed": 0.3, "scale": 1.0},
    ],
    "bg_mars_surface": [
        {"file": "bg_mars_surface_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_mars_surface_mid.png", "speed": 0.3, "scale": 1.0},
        {"file": "bg_mars_surface_front.png", "speed": 0.5, "scale": 1.0},
    ],
    "bg_docking_bay": [
        {"file": "bg_docking_bay_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_docking_bay_mid.png", "speed": 0.1, "scale": 1.0},
    ],
    "bg_kepler_orbit": [
        {"file": "bg_kepler_orbit_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_kepler_orbit_mid.png", "speed": 0.08, "scale": 1.0},
        {"file": "bg_kepler_orbit_front.png", "speed": 0.15, "scale": 1.0},
    ],
    "bg_surface_colony": [
        {"file": "bg_surface_colony_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_surface_colony_mid.png", "speed": 0.15, "scale": 1.0},
        {"file": "bg_surface_colony_front.png", "speed": 0.3, "scale": 1.0},
    ],
    "bg_surface_camp": [
        {"file": "bg_surface_camp_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_surface_camp_mid.png", "speed": 0.2, "scale": 1.0},
    ],
    "bg_valerie_end": [
        {"file": "bg_valerie_end_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_valerie_end_mid.png", "speed": 0.1, "scale": 1.0},
    ],
    "bg_unified_colony": [
        {"file": "bg_unified_colony_back.png", "speed": 0.03, "scale": 1.0},
        {"file": "bg_unified_colony_mid.png", "speed": 0.1, "scale": 1.0},
    ],
    "bg_new_world_dawn": [
        {"file": "bg_new_world_dawn_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_new_world_dawn_mid.png", "speed": 0.08, "scale": 1.0},
        {"file": "bg_new_world_dawn_front.png", "speed": 0.15, "scale": 1.0},
    ],
    "bg_kepler_final": [
        {"file": "bg_kepler_final_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_kepler_final_mid.png", "speed": 0.08, "scale": 1.0},
        {"file": "bg_kepler_final_front.png", "speed": 0.15, "scale": 1.0},
    ],
    "bg_new_system": [
        {"file": "bg_new_system_back.png", "speed": 0.02, "scale": 1.0},
        {"file": "bg_new_system_mid.png", "speed": 0.08, "scale": 1.0},
    ],
    "bg_shuttle_chase": [
        {"file": "bg_shuttle_chase_back.png", "speed": 0.2, "scale": 1.0},
        {"file": "bg_shuttle_chase_mid.png", "speed": 0.4, "scale": 1.0},
    ],
    "bg_surface_landing": [
        {"file": "bg_surface_landing_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_surface_landing_mid.png", "speed": 0.3, "scale": 1.0},
    ],
    "bg_planet_defense": [
        {"file": "bg_planet_defense_back.png", "speed": 0.1, "scale": 1.0},
        {"file": "bg_planet_defense_mid.png", "speed": 0.3, "scale": 1.0},
    ],
    "bg_ark18_landing": [
        {"file": "bg_ark18_landing_back.png", "speed": 0.05, "scale": 1.0},
        {"file": "bg_ark18_landing_mid.png", "speed": 0.15, "scale": 1.0},
    ],
    "bg_ftls_jump": [
        {"file": "bg_ftls_jump_back.png", "speed": 0.5, "scale": 1.0},
        {"file": "bg_ftls_jump_mid.png", "speed": 1.0, "scale": 1.0},
    ],
}

# UI要素テンプレート
UI_TEMPLATES = {
    "notification_popup": {
        "bg_color": "#1A1A2E",
        "border_color": "#00FFFF",
        "border_width": 3,
        "corner_radius": 16,
        "padding": 24,
        "animation": "slide_down_bounce",
    },
    "lockscreen_notification": {
        "bg_color": "#000000CC",
        "text_color": "#FFFFFF",
        "time_format": "HH:mm",
        "animation": "fade_in",
    },
    "app_icon": {
        "size": 180,
        "corner_radius": 36,
        "glow_color": "#FF0000",
        "animation": "pulse_glow",
    },
    "countdown": {
        "font": "JetBrains Mono",
        "size": 180,
        "color": "#FF0000",
        "bg": "#000000",
        "format": "HH:MM:SS",
        "animation": "tick_flip",
    },
    "prophecy_card": {
        "bg_color": "#0A0A0A",
        "border_color": "#FF0000",
        "border_width": 2,
        "text_color": "#FFFFFF",
        "accent_color": "#FF0000",
        "animation": "glitch_reveal",
    },
    "cost_display": {
        "bg_color": "#2D0A0A",
        "text_color": "#FF0000",
        "warning_icon": "⚠",
        "animation": "shake_glitch",
    },
    "choice_binary": {
        "option_a": {"text": "乗る", "color": "#FFFFFF"},
        "option_b": {"text": "忘れる", "color": "#FF0000"},
        "timer_bar": True,
        "animation": "split_reveal",
    },
    "title_card": {
        "bg_color": "#000000",
        "main_font_size": 160,
        "sub_font_size": 80,
        "main_color": "#FFFFFF",
        "sub_color": "#888888",
        "animation": "typewriter_glitch",
    },
}

# ============================================================
# 出力設定
# ============================================================
OUTPUT_CONFIG = {
    "codec": "libx264",
    "preset": "medium",
    "crf": 20,
    "pix_fmt": "yuv420p",
    "movflags": "+faststart",
    "audio_codec": "aac",
    "audio_bitrate": "192k",
    "threads": 4,
    "bitrate": "5000k",
    "preview_bitrate": "1000k",
}

# ============================================================
# 開発・デバッグ用
# ============================================================
DEBUG = {
    "render_preview_only": False,  # True: 低解像度・高速プレビュー
    "preview_scale": 0.5,
    "skip_audio": False,
    "show_cut_numbers": True,
    "show_phase_labels": True,
    "output_individual_cuts": False,
}