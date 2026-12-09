"""
描画エンジン（MoviePyベース）
カット単位の映像生成・テロップ合成・エフェクト適用
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json

from moviepy import (
    VideoClip, ImageClip, TextClip, ColorClip, CompositeVideoClip,
    AudioClip, concatenate_videoclips, CompositeAudioClip,
    vfx, afx
)
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.audio.io.AudioFileClip import AudioFileClip
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from config import (
    VIDEO_WIDTH, VIDEO_HEIGHT, FPS, COLORS, TELOP_STYLE, TELOP_VARIANTS,
    TIMING, AUDIO, PARALLAX_LAYERS, UI_TEMPLATES, CHARACTER_STATES, DEBUG
)


@dataclass
class CutSpec:
    """カット仕様（JSONからパース）"""
    cut: int
    phase: str
    text: str
    duration: float
    visual: str
    char: str
    sfx: str
    teletext_style: str
    teletext_color: str = "white"


class AssetManager:
    """アセット管理・フォールバック生成"""

    def __init__(self, assets_dir: Path):
        self.assets_dir = assets_dir
        self._font_cache: Dict[str, ImageFont.FreeTypeFont] = {}
        self._placeholder_cache: Dict[str, ImageClip] = {}

    def get_font(self, family: str, size: int) -> ImageFont.FreeTypeFont:
        key = f"{family}_{size}"
        if key not in self._font_cache:
            font_path = self.assets_dir / "fonts" / f"{family}.ttf"
            if font_path.exists():
                self._font_cache[key] = ImageFont.truetype(str(font_path), size)
            else:
                # フォールバック：システムフォントまたはデフォルト
                try:
                    self._font_cache[key] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
                except:
                    self._font_cache[key] = ImageFont.load_default()
        return self._font_cache[key]

    def get_background(self, visual_key: str, duration: float) -> VideoClip:
        """背景クリップ取得（パララックス対応）"""
        # 実装：パララックスレイヤー合成
        if visual_key in PARALLAX_LAYERS:
            return self._create_parallax_bg(visual_key, duration)

        # 単体画像またはプレースホルダー
        img_path = self.assets_dir / "bg" / f"{visual_key}.png"
        if img_path.exists():
            return ImageClip(str(img_path)).with_duration(duration).resized((VIDEO_WIDTH, VIDEO_HEIGHT))

        # 色指定の場合（phase名など）
        if visual_key.startswith("#"):
            return ColorClip((VIDEO_WIDTH, VIDEO_HEIGHT), color=visual_key).with_duration(duration)

        return self._placeholder_bg(visual_key, duration)

    def _create_parallax_bg(self, key: str, duration: float) -> VideoClip:
        """パララックス背景生成"""
        layers = PARALLAX_LAYERS[key]
        clips = []

        for i, layer in enumerate(layers):
            img_path = self.assets_dir / "bg" / layer["file"]
            if img_path.exists():
                clip = ImageClip(str(img_path))
            else:
                # プレースホルダー生成
                clip = self._placeholder_bg(f"{key}_layer{i}", duration)

            # パララックスアニメーション
            speed = layer.get("speed", 0.2)
            scale = layer.get("scale", 1.0)

            def make_frame(t, clip=clip, speed=speed, scale=scale):
                # 水平スクロール
                offset_x = int((t * speed * 100) % clip.w)
                frame = clip.get_frame(t)
                # シームレスループ用にタイリング
                return frame

            animated = clip.with_duration(duration).fl(make_frame, apply_to=['mask'])
            if scale != 1.0:
                animated = animated.resize(scale)
            clips.append(animated)

        return CompositeVideoClip(clips, size=(VIDEO_WIDTH, VIDEO_HEIGHT)).with_duration(duration)

    def _placeholder_bg(self, key: str, duration: float) -> VideoClip:
        """プレースホルダー背景生成（プログラマティック）"""
        cache_key = f"{key}_{VIDEO_WIDTH}x{VIDEO_HEIGHT}"
        if cache_key not in self._placeholder_cache:
            # 簡易的なグラデーション背景生成
            img = Image.new('RGB', (VIDEO_WIDTH, VIDEO_HEIGHT), '#1A1A2E')
            draw = ImageDraw.Draw(img)
            # 簡易グラデーション
            for y in range(VIDEO_HEIGHT):
                r = int(26 * (1 - y / VIDEO_HEIGHT))
                g = int(26 * (1 - y / VIDEO_HEIGHT))
                b = int(46 * (1 - y / VIDEO_HEIGHT) + 20 * (y / VIDEO_HEIGHT))
                draw.line([(0, y), (VIDEO_WIDTH, y)], fill=(r, g, b))

            # キー文字列描画（英語ラベル）
            font = self.get_font("DejaVuSans-Bold", 36)
            label = self._bg_key_to_label(key)
            draw.text((VIDEO_WIDTH//2, VIDEO_HEIGHT//2), label, fill='#444488', font=font, anchor='mm')

            clip = ImageClip(np.array(img))
            self._placeholder_cache[cache_key] = clip

        return self._placeholder_cache[cache_key].with_duration(duration)

    def _bg_key_to_label(self, key: str) -> str:
        """背景キーを英語ラベルに変換"""
        labels = {
            "bg_room_night_parallax": "ROOM NIGHT (PARALLAX)",
            "bg_room_night_parallax_slow": "ROOM NIGHT (SLOW PARALLAX)",
            "ui_notification_popup": "UI: NOTIFICATION POPUP",
            "ui_lockscreen_notification": "UI: LOCKSCREEN NOTIF",
            "ui_app_icon_zoom": "UI: APP ICON ZOOM",
            "ui_notification_detail": "UI: NOTIFICATION DETAIL",
            "ui_swipe_dismiss": "UI: SWIPE DISMISS",
            "ui_notification_persist": "UI: PERSISTENT NOTIF",
            "ui_countdown_start": "UI: COUNTDOWN START",
            "ui_countdown_tick": "UI: COUNTDOWN TICK",
            "ui_lockscreen_persist": "UI: LOCKSCREEN PERSIST",
            "kaito_reboot_phone": "REBOOT PHONE",
            "ui_boot_animation": "UI: BOOT ANIMATION",
            "ui_homescreen_clean": "UI: CLEAN HOMESCREEN",
            "bg_room_morning_parallax": "ROOM MORNING (PARALLAX)",
            "bg_classroom_morning": "CLASSROOM MORNING",
            "bg_classroom_empty_seat": "CLASSROOM: EMPTY SEAT",
            "bg_classroom_professor": "CLASSROOM: PROFESSOR",
            "kaito_pocket_vibrate": "POCKET VIBRATE",
            "ui_notification_confirmed": "UI: PROPHECY CONFIRMED",
            "ui_next_prophecy": "UI: NEXT PROPHECY",
            "ui_countdown_large": "UI: LARGE COUNTDOWN",
            "kaito_determination": "KAITO DETERMINED",
            "kaito_decision": "KAITO DECISION",
            "ui_warning_append": "UI: WARNING APPEND",
            "ui_cost_display": "UI: COST DISPLAY",
            "kaito_eye_reflection": "EYE REFLECTION",
            "ui_choice_binary": "UI: BINARY CHOICE",
            "black_screen": "BLACK SCREEN",
            "bg_busstop_empty": "BUS STOP: EMPTY",
            "bg_busstop_notice": "BUS STOP: OUT OF ORDER",
            "ui_homescreen_peaceful": "UI: PEACEFUL HOMESCREEN",
            "bg_sunset_walk": "SUNSET WALK",
            "ui_camera_roll_unknown": "UI: UNKNOWN VIDEO",
            "ui_video_play_self": "UI: VIDEO PLAY (SELF)",
            "title_card_part2": "TITLE CARD: PART 2",
        }
        return labels.get(key, key.upper().replace("_", " "))

    def get_character(self, char_key: str, state: str, duration: float) -> Optional[VideoClip]:
        """キャラクターパーツ取得"""
        if char_key == "none" or not char_key:
            return None

        img_path = self.assets_dir / "char" / char_key / f"{state}.png"
        if img_path.exists():
            return ImageClip(str(img_path)).with_duration(duration)

        # プレースホルダー：シルエット
        return self._placeholder_char(char_key, state, duration)

    def _placeholder_char(self, char_key: str, state: str, duration: float) -> VideoClip:
        img = Image.new('RGBA', (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # 簡易シルエット（中央下部に人型）
        cx, cy = VIDEO_WIDTH // 2, VIDEO_HEIGHT - 200
        draw.ellipse([cx-80, cy-200, cx+80, cy], fill='#FFFFFF80')
        draw.rectangle([cx-60, cy, cx+60, cy+150], fill='#FFFFFF80')

        clip = ImageClip(np.array(img)).with_duration(duration)
        return clip

    def get_ui_element(self, template_key: str, **kwargs) -> VideoClip:
        """UIテンプレートから要素生成"""
        template = UI_TEMPLATES.get(template_key, {})
        # 動的生成（後で詳細実装）
        return self._placeholder_ui(template_key, **kwargs)

    def _placeholder_ui(self, key: str, **kwargs) -> VideoClip:
        img = Image.new('RGBA', (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        font = self.get_font("DejaVuSans-Bold", 48)
        label = self._bg_key_to_label(key) if key.startswith("ui_") else f"UI: {key.upper()}"
        draw.text((VIDEO_WIDTH//2, VIDEO_HEIGHT//2), label, fill='#00FFFF', font=font, anchor='mm')
        return ImageClip(np.array(img))

    def get_sfx(self, sfx_key: str) -> Optional[AudioClip]:
        """効果音取得"""
        if sfx_key == "sfx_silence" or not sfx_key:
            sr = AUDIO.sample_rate
            def make_silence(t):
                # t may be scalar or array - use numpy operations that broadcast
                t_arr = np.asarray(t)
                n = (t_arr * sr).astype(int)
                # For scalar input, return single frame array; for array, return array of frames
                if n.ndim == 0:
                    n_scalar = int(n)
                    return np.zeros((max(0, n_scalar), 2), dtype=np.float32)
                else:
                    # Return array of shape (len(t), 2) - one frame per time point
                    return np.zeros((n.size, 2), dtype=np.float32)
            return AudioClip(make_silence, duration=0.1, fps=sr)

        sfx_path = self.assets_dir / "sfx" / f"{sfx_key}.wav"
        if sfx_path.exists():
            return AudioFileClip(str(sfx_path))

        # プログラマティック生成（簡易）
        return self._generate_sfx(sfx_key)

    def _generate_sfx(self, key: str) -> AudioClip:
        """簡易効果音生成"""
        duration_map = {
            "sfx_notify": 0.3,
            "sfx_glitch": 0.3,
            "sfx_heartbeat": 1.0,
            "sfx_app_open": 0.5,
            "sfx_countdown": 0.2,
        }
        duration = duration_map.get(key, 0.5)

        def make_wave(t):
            sr = AUDIO.sample_rate
            n = int(t * sr)
            if key == "sfx_notify":
                # 高めのピッ音
                freq = 880 + 440 * np.sin(np.linspace(0, 4*np.pi, n))
                wave = np.sin(2 * np.pi * freq * np.arange(n) / sr)
                wave *= np.exp(-np.arange(n) / (sr * 0.1))
            elif key == "sfx_glitch":
                # ノイズバースト
                wave = np.random.uniform(-1, 1, n) * np.exp(-np.arange(n) / (sr * 0.05))
            elif key == "sfx_heartbeat":
                # 低周波ドックン
                wave = np.zeros(n)
                for i in range(int(duration / 0.8)):
                    start = int(i * 0.8 * sr)
                    end = min(start + int(0.15 * sr), n)
                    if start < n:
                        wave[start:end] = np.sin(2 * np.pi * 60 * np.arange(end-start) / sr) * np.exp(-np.arange(end-start) / (sr * 0.05))
            elif key == "sfx_countdown":
                # カチッ
                wave = np.sin(2 * np.pi * 1000 * np.arange(n) / sr) * np.exp(-np.arange(n) / (sr * 0.02))
            else:
                wave = np.zeros(n)

            return np.column_stack([wave, wave])

        return AudioClip(make_wave, duration=duration, fps=AUDIO.sample_rate)


class TeletextRenderer:
    """テロップ描画（高品質・縦長ゴシック・黒フチ）"""

    def __init__(self, asset_manager: AssetManager):
        self.assets = asset_manager

    def render(self, text: str, style: str, color: str, duration: float,
               phase: str = "平穏", position_override: Tuple[float, float] = None) -> VideoClip:
        """テロップクリップ生成（英語/記号ベースのシンプル表示）"""
        if style == "none" or not text.strip():
            return ColorClip((VIDEO_WIDTH, VIDEO_HEIGHT), color=(0,0,0)).with_duration(duration).with_opacity(0)

        # スタイルマージ
        base_style = TELOP_STYLE
        variant = TELOP_VARIANTS.get(style, {})
        font_size = variant.get("font_size", base_style.font_size)
        font_family = variant.get("font_family", base_style.font_family)
        stroke_width = variant.get("stroke_width", base_style.stroke_width)
        letter_spacing = variant.get("letter_spacing", 0)
        pos_y_ratio = variant.get("position_y_ratio", base_style.position_y_ratio)

        # 色決定
        text_color = COLORS.TELOP.get(color, COLORS.TELOP["normal"])
        stroke_color = base_style.stroke_color

        # フォント取得（DejaVuSans で英数字対応）
        font = self.assets.get_font("DejaVuSans-Bold", font_size)

        # 日本語テキストを英語ラベルに変換
        display_text = self._to_display_text(text, style, color, phase)

        # テキストレイアウト計算
        lines = self._wrap_text(display_text, font, int(VIDEO_WIDTH * base_style.max_width_ratio), letter_spacing)
        line_height = int(font_size * base_style.line_height * base_style.vertical_stretch)
        total_height = len(lines) * line_height

        # キャンバス作成
        img = Image.new('RGBA', (VIDEO_WIDTH, total_height + 40), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        y = 20
        for line in lines:
            # ストローク描画（黒フチ）
            for dx in range(-stroke_width, stroke_width + 1):
                for dy in range(-stroke_width, stroke_width + 1):
                    if dx != 0 or dy != 0:
                        draw.text((VIDEO_WIDTH//2 + dx, y + dy), line,
                                  font=font, fill=stroke_color, anchor='mm',
                                  spacing=int(line_height * 0.3))
            # 本文描画
            draw.text((VIDEO_WIDTH//2, y), line, font=font, fill=text_color, anchor='mm',
                      spacing=int(line_height * 0.3))
            y += line_height

        # クリップ化
        clip = ImageClip(np.array(img)).with_duration(duration)

        # 位置設定
        pos_y = int(VIDEO_HEIGHT * pos_y_ratio)
        clip = clip.with_position(('center', pos_y))

        # フェードイン/アウト
        fade_frames = min(5, int(duration * FPS * 0.1))
        if fade_frames > 0:
            clip = clip.with_effects([vfx.CrossFadeIn(fade_frames / FPS)])
            clip = clip.with_effects([vfx.CrossFadeOut(fade_frames / FPS)])

        return clip

    def _to_display_text(self, text: str, style: str, color: str, phase: str) -> str:
        """日本語テキストを英語/記号ベースの表示用テキストに変換"""
        # フェーズ名を英語に
        phase_en = {
            "平穏": "CALM",
            "違和感": "UNEASE",
            "崩壊": "COLLAPSE",
            "偽のエンド": "FALSE_END",
            "正体判明": "REVEAL",
            "目標とカウントダウン": "COUNTDOWN",
            "衝突と暗転": "CLIMAX",
            "静かな生還": "AFTERMATH",
            "新たな謎": "MYSTERY",
            "次回予告": "NEXT",
        }.get(phase, phase.upper())

        # スタイル別の簡易ラベル
        style_labels = {
            "normal": "NORMAL",
            "emphasis": "EMPHASIS",
            "prophecy": "PROPHECY",
            "countdown": "COUNTDOWN",
            "title": "TITLE",
            "ending": "ENDING",
            "none": "",
        }

        # 特定キーワードの英語化
        if "ピコン" in text or "notify" in text.lower():
            return f"[{phase_en}] NOTIFICATION"
        if "LAST NOTICE" in text:
            return f"[{phase_en}] LAST NOTICE"
        if "カウントダウン" in text or "countdown" in text.lower() or style == "countdown":
            return f"[{phase_en}] COUNTDOWN: {text[:20]}"
        if "予言" in text or "prophecy" in text.lower() or style == "prophecy":
            return f"[{phase_en}] PROPHECY"
        if "暗転" in text or "black" in text.lower():
            return f"[{phase_en}] BLACKOUT"
        if "選べ" in text or "choice" in text.lower():
            return f"[{phase_en}] CHOOSE: RIDE OR FORGET"
        if "回避コスト" in text or "cost" in text.lower():
            return f"[{phase_en}] COST: MEMORY LOSS"
        if "空いている" in text or "empty" in text.lower():
            return f"[{phase_en}] SEAT EMPTY"
        if "欠席" in text or "absent" in text.lower():
            return f"[{phase_en}] ABSENT NOTICE"
        if "バグ" in text or "bug" in text.lower():
            return f"[{phase_en}] BUG? REBOOT"
        if "よかった" in text or "relief" in text.lower():
            return f"[{phase_en}] RELIEF: PRANK APP"
        if "助かった" in text or "safe" in text.lower():
            return f"[{phase_en}] SAFE: MEMORY INTACT"
        if "見知らぬ動画" in text or "unknown" in text.lower():
            return f"[{phase_en}] UNKNOWN VIDEO"
        if "PART 2" in text:
            return f"[{phase_en}] PART 2: WEIGHT OF CHOICE"

        # デフォルト: フェーズ + スタイル + 色
        style_label = style_labels.get(style, style.upper())
        return f"[{phase_en}] {style_label} ({color.upper()})"

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int, letter_spacing: int) -> List[str]:
        """テキスト折り返し（縦長・改行記号対応）"""
        # 明示的改行
        paragraphs = text.split('\n')
        lines = []

        for para in paragraphs:
            if not para.strip():
                lines.append("")
                continue

            # 文字ごとに幅測定して折り返し
            current_line = ""
            for char in para:
                test_line = current_line + char
                bbox = font.getbbox(test_line)
                w = bbox[2] - bbox[0] + letter_spacing * len(test_line)
                if w > max_width and current_line:
                    lines.append(current_line)
                    current_line = char
                else:
                    current_line = test_line
            if current_line:
                lines.append(current_line)

        return lines if lines else [""]


class EffectsEngine:
    """エフェクト・トランジション"""

    @staticmethod
    def glitch(clip: VideoClip, intensity: float = 0.3, duration: float = 0.3) -> VideoClip:
        """グリッチエフェクト（RGBズレ・ノイズ・スライス）"""
        def glitch_frame(get_frame, t):
            frame = get_frame(t)
            # マスク（2D）の場合はスキップ
            if frame.ndim == 2:
                return frame
            if np.random.random() < intensity:
                h, w = frame.shape[:2]
                # RGBチャネルズレ
                shift = int(w * 0.02 * intensity)
                if np.random.random() < 0.5:
                    frame[:, :, 0] = np.roll(frame[:, :, 0], shift, axis=1)
                else:
                    frame[:, :, 1] = np.roll(frame[:, :, 1], -shift, axis=1)
                # ランダムスライス
                if np.random.random() < 0.3:
                    slice_h = int(h * 0.05)
                    y = np.random.randint(0, h - slice_h)
                    frame[y:y+slice_h] = np.roll(frame[y:y+slice_h], np.random.randint(-50, 50), axis=1)
            return frame
        return clip.transform(glitch_frame, apply_to=['mask'])

    @staticmethod
    def shake(clip: VideoClip, intensity: float = 10, freq: float = 30) -> VideoClip:
        """画面揺れ"""
        def shake_frame(get_frame, t):
            frame = get_frame(t)
            # マスク（2D）の場合はスキップ
            if frame.ndim == 2:
                return frame
            h, w = frame.shape[:2]
            dx = int(intensity * np.sin(2 * np.pi * freq * t) * np.random.random())
            dy = int(intensity * np.cos(2 * np.pi * freq * t) * np.random.random())
            # 単純なロールで実装（より高度にはアフィン変換）
            frame = np.roll(frame, dx, axis=1)
            frame = np.roll(frame, dy, axis=0)
            return frame
        return clip.transform(shake_frame, apply_to=['mask'])

    @staticmethod
    def countdown_tick(clip: VideoClip) -> VideoClip:
        """カウントダウン数字のフリップアニメ"""
        # 実装はTextClipレベルで行うため、ここではスケールパルスのみ
        def pulse(get_frame, t):
            frame = get_frame(t)
            # マスク（2D）の場合はスキップ
            if frame.ndim == 2:
                return frame
            scale = 1.0 + 0.1 * np.sin(2 * np.pi * 2 * t)
            h, w = frame.shape[:2]
            new_w, new_h = int(w * scale), int(h * scale)
            from PIL import Image
            img = Image.fromarray(frame)
            img = img.resize((new_w, new_h), Image.LANCZOS)
            # 中央クロップして元サイズに
            if new_w > w or new_h > h:
                left = (new_w - w) // 2
                top = (new_h - h) // 2
                img = img.crop((left, top, left + w, top + h))
            else:
                # パディング
                new_img = Image.new('RGB', (w, h), (0, 0, 0))
                new_img.paste(img, ((w - new_w) // 2, (h - new_h) // 2))
                img = new_img
            return np.array(img)
        return clip.transform(pulse, apply_to=['mask'])

    @staticmethod
    def fade_to_black(clip: VideoClip, duration: float = 0.5) -> VideoClip:
        """黒へフェードアウト"""
        return clip.with_effects([vfx.CrossFadeOut(duration)])

    @staticmethod
    def fade_from_black(clip: VideoClip, duration: float = 0.5) -> VideoClip:
        """黒からフェードイン"""
        return clip.with_effects([vfx.CrossFadeIn(duration)])

    @staticmethod
    def typewriter(clip: VideoClip, chars_per_sec: float = 30) -> VideoClip:
        """タイプライター風表示（マスクで実現）"""
        # 実装複雑なため、後でTextClipベースで実装
        return clip


class CutRenderer:
    """単一カットのレンダリング統括"""

    def __init__(self, assets_dir: Path):
        self.assets = AssetManager(assets_dir)
        self.teletext = TeletextRenderer(self.assets)
        self.effects = EffectsEngine()

    def render_cut(self, spec: CutSpec) -> VideoClip:
        """カット仕様から映像クリップ生成"""
        # 1. 背景
        bg = self.assets.get_background(spec.visual, spec.duration)

        # 2. キャラクター（combined string "char_state" を分割）
        char = None
        if spec.char != "none":
            if '_' in spec.char:
                char_key, state = spec.char.split('_', 1)
            else:
                char_key, state = spec.char, 'idle'
            char = self.assets.get_character(char_key, state, spec.duration)

        # 3. UI要素（visualキーがUIテンプレートの場合）
        ui = None
        if spec.visual.startswith("ui_"):
            ui = self.assets.get_ui_element(spec.visual)

        # 4. ベース合成
        layers = [bg]
        if char:
            layers.append(char.with_position(('center', 'center')))
        if ui:
            layers.append(ui.with_position(('center', 'center')))

        base = CompositeVideoClip(layers, size=(VIDEO_WIDTH, VIDEO_HEIGHT)).with_duration(spec.duration)

        # 5. フェーズ別エフェクト
        base = self._apply_phase_effects(base, spec)

        # 6. テロップ
        teletext = self.teletext.render(
            spec.text, spec.teletext_style, spec.teletext_color,
            spec.duration, spec.phase
        )

        # 7. 最終合成
        final = CompositeVideoClip([base, teletext], size=(VIDEO_WIDTH, VIDEO_HEIGHT))
        final = final.with_duration(spec.duration)

        # 8. 音声（DEBUG.skip_audio でスキップ可能）
        if not DEBUG.get("skip_audio", False):
            sfx = self.assets.get_sfx(spec.sfx)
            if sfx:
                sfx = sfx.with_duration(min(spec.duration, sfx.duration))
                vol = AUDIO.VOLUME.get(spec.sfx, 0)
                sfx = sfx.with_effects([afx.MultiplyVolume(10**(vol/20))])
                sfx = sfx.with_effects([afx.AudioFadeIn(AUDIO.FADE_IN_MS/1000)])
                sfx = sfx.with_effects([afx.AudioFadeOut(AUDIO.FADE_OUT_MS/1000)])
                final = final.with_audio(sfx)

        return final

    def _apply_phase_effects(self, clip: VideoClip, spec: CutSpec) -> VideoClip:
        """フェーズ別エフェクト適用"""
        # プレビューモードでは重いエフェクトをスキップ
        if DEBUG.get("render_preview_only", False):
            return clip

        phase = spec.phase

        if phase == "崩壊":
            # 加速・グリッチ増加
            clip = self.effects.glitch(clip, intensity=0.4)
        elif phase == "正体判明":
            # 強グリッチ・モノクロ化
            clip = self.effects.glitch(clip, intensity=0.6)
            # モノクロは後処理で
        elif phase == "衝突と暗転":
            # 最大グリッチ・揺れ
            clip = self.effects.glitch(clip, intensity=0.8)
            clip = self.effects.shake(clip, intensity=20)
        elif phase == "静かな生還":
            # ゆっくり・暖色フィルター
            pass  # カラーグレーディングで対応
        elif phase == "新たな謎":
            # 徐々に暗転
            pass

        # カウントダウン専用
        if spec.teletext_style == "countdown":
            clip = self.effects.countdown_tick(clip)

        return clip


def render_episode(episode_json: Dict, assets_dir: Path, output_path: Path) -> VideoClip:
    """エピソード全体をレンダリング"""
    renderer = CutRenderer(assets_dir)
    cuts = []

    for cut_data in episode_json["cuts"]:
        spec = CutSpec(**cut_data)
        cut_clip = renderer.render_cut(spec)
        cuts.append(cut_clip)

    # カット連結（クロスフェード）
    transition = TIMING.CUT_TRANSITION_FRAMES / FPS
    final = concatenate_videoclips(cuts, method="compose", padding=-transition)

    return final