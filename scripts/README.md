# LAST NOTICE シリーズ動画生成パイプライン

「予言アプリ『LAST NOTICE』」をテーマにした10話構成のショート動画シリーズを、プログラムで自動生成するパイプラインです。

## 概要

- **テーマ**: スマホに届く通知が未来を決定するホラー・ミステリー
- **形式**: 縦型ショート動画（1080×1920、9:16）
- **長さ**: 1話約80秒（約40カット、平均2秒/カット）
- **全話数**: 10話（シリーズ完結＋PART 2への伏線）
- **生成方式**: Python + MoviePy による完全自動レンダリング

## ディレクトリ構成

```
scripts/
├── generate_video.py          # メインエントリーポイント
├── config.py                  # 設定・定数・カラーパレット
├── renderer.py                # カット単位レンダリングエンジン
├── composer.py                # 合成・音声ミックス・出力
├── requirements.txt           # 依存パッケージ
├── series_bible.md            # シリーズ設定資料（全話アーク・ルール）
└── episodes/                  # 各話台本（JSON）
    ├── ep01.json
    ├── ep02.json
    ...
    └── ep10.json
assets/                        # 素材アセット（要手動配置）
├── fonts/
│   ├── NotoSansJP-Black.ttf   # テロップ用（必須）
│   └── JetBrainsMono-Regular.ttf  # カウントダウン用（必須）
├── sfx/                       # 効果音（.wav）
├── bgm/                       # BGM（.wav、ループ前提）
├── bg/                        # 背景画像（パララックス用レイヤー分け推奨）
├── char/                      # キャラクター パーツ（表情差分）
│   ├── kaito/
│   ├── misaki/
│   ├── professor/
│   └── system/
└── ui/                        # UIパーツ（通知、アプリ画面等）
output/                        # 生成動画出力先（自動作成）
```

## セットアップ

```bash
# 1. 依存インストール
cd scripts
pip install -r requirements.txt

# 2. ffmpeg インストール（動画エンコードに必須）
# Ubuntu/Debian:
sudo apt-get install ffmpeg
# macOS:
brew install ffmpeg
# Windows: https://ffmpeg.org/download.html からDLしてPATH通す

# 3. フォント配置
mkdir -p assets/fonts
# 以下をダウンロードして配置：
# - Noto Sans JP Black: https://github.com/googlefonts/noto-cjk
# - JetBrains Mono: https://github.com/JetBrains/JetBrainsMono

# 4. プレースホルダーアセット生成（開発用）
python generate_video.py --init-assets
```

## 使い方

### 単話生成（プレビュー・高速）
```bash
python generate_video.py --ep 1 --preview
# output/ep01_最初の通知.mp4 が生成される（低解像度・高速）
```

### 単話生成（本番品質）
```bash
python generate_video.py --ep 1
# output/ep01_最初の通知.mp4 が生成される（1080×1920・CRF20）
```

### 全話一括生成
```bash
# プレビュー
python generate_video.py --all --preview

# 本番
python generate_video.py --all
```

### デバッグモード
```bash
python generate_video.py --ep 1 --preview --debug
# カット番号・フェーズラベル表示、詳細ログ出力
```

## 台本JSONフォーマット

各話は `episodes/epXX.json` で定義。主要フィールド：

```json
{
  "episode": 1,
  "title": "最初の通知",
  "subtitle": "THE FIRST NOTIFICATION",
  "duration_target_sec": 80,
  "cuts": [
    {
      "cut": 1,
      "phase": "平穏",                    // 10フェーズのいずれか
      "text": "深夜2時。大学生カイトの部屋。",  // テロップテキスト
      "duration": 2.0,                  // 秒数
      "visual": "bg_room_night_parallax",  // 背景/ビジュアルキー
      "char": "kaito_idle_phone",       // キャラ状態
      "sfx": "sfx_ambient_night",       // 効果音キー
      "teletext_style": "normal",       // テロップスタイル
      "teletext_color": "white"         // テロップ色
    }
    // ... 40カット分
  ],
  "metadata": { ... }  // あらすじ・伏線管理用
}
```

### フェーズ一覧（series_bible.md準拠）

| フェーズ | 用途 | デフォルト秒数 | 色調 |
|---------|------|--------------|------|
| 平穏 | 日常・導入 | 2.0s | クールグレー |
| 違和感 | 小さな変化 | 1.5s | ディープブルー |
| 崩壊 | 状況悪化・加速 | 1.2s | ダークレッド |
| 偽のエンド | 一度の安堵 | 2.0s | ソフトグリーン |
| 正体判明 | 核心暴露 | 1.5s | モノクロ+グリッチ |
| 目標とカウントダウン | 緊迫・秒刻み | 1.2s | 真っ黒+赤 |
| 衝突と暗転 | クライマックス | 1.0s | 高コントラスト |
| 静かな生還 | 余韻・回復 | 2.2s | ウォームホワイト |
| 新たな謎 | 次回への伏線 | 2.0s | 暗転→単色 |
| 次回予告 | 結び | 3.0s | 真っ黒 |

### テロップスタイル

| スタイル | 用途 | 特徴 |
|---------|------|------|
| `normal` | 通常セリフ・地の文 | 白・標準サイズ |
| `emphasis` | 強調・重要台詞 | 大きめ・太い縁 |
| `prophecy` | 予言文・システム文 | 赤文字・字間広め |
| `countdown` | カウントダウン数字 | 超大・等幅・赤 |
| `title` | アプリ名・タイトル | 特大・中央寄せ |
| `ending` | PART表示 | 特大・特殊フォント |
| `none` | テロップなし（黒画面等） | 非表示 |

### ビジュアルキー（主要）

| キー | 内容 | 備考 |
|------|------|------|
| `bg_room_night_parallax` | 夜の部屋・パララックス | 3レイヤー |
| `bg_classroom_morning` | 講義室・朝 | |
| `bg_hospital_rooftop` | 病院屋上 | |
| `bg_server_room` | サーバールーム | |
| `ui_notification_popup` | 通知ポップアップ | アニメ付き |
| `ui_lockscreen_notification` | ロック画面通知 | |
| `ui_countdown_large` | 大きいカウントダウン | フリップアニメ |
| `ui_prophetic_card` | 予言カード | グリッチ表示 |
| `black_screen` | 真っ黒（間） | 無音推奨 |
| `title_card_partX` | 次回予告カード | タイプライター風 |

## アセット制作ガイド

### 背景（パララックス対応）
- 3レイヤー構成推奨：背景・中景・前景
- 各レイヤー：1080×1920 以上、透過PNG
- 横スクロール前提で、幅は 2000px 以上推奨
- 命名：`bg_<scene>_back/mid/front.png`

### キャラクター
- 全身・上半身・顔アップ等、パーツ分け推奨
- 表情差分：`idle`, `shock`, `determined`, `cry`, `smile` 等
- 命名：`char/<name>/<state>.png`（透過PNG）

### UIパーツ
- 通知バナー、ロック画面、アプリアイコン、カウントダウン等
- Figma/PSD でデザイン → パーツ書き出し
- 命名：`ui/<component>.png`

### 効果音・BGM
- 48kHz / 16bit / ステレオ WAV 推奨
- BGM はループ前提で 10-30秒程度
- 音量正規化済み（-24dBFS 目安）

## カスタマイズ・拡張

### 新しいエピソード追加
1. `episodes/epXX.json` 作成（テンプレートコピー推奨）
2. カット構成を series_bible.md のテンプレートに沿って設計
3. `python generate_video.py --ep XX --preview` で確認

### スタイル変更
- `config.py` の `COLORS`, `TELOP_STYLE`, `TELOP_VARIANTS` を編集
- フェーズ別色調・フォントサイズ・位置等を一括調整可能

### 新エフェクト追加
- `renderer.py` の `EffectsEngine` クラスにメソッド追加
- `_apply_phase_effects` でフェーズ条件分岐に組み込み

## トラブルシューティング

| 現象 | 原因・対処 |
|------|-----------|
| `ModuleNotFoundError: moviepy` | `pip install moviepy` 再実行 |
| `OSError: ffmpeg not found` | ffmpeg インストール・PATH確認 |
| フォントエラー・文字化け | `assets/fonts/` に正しいフォント配置確認 |
| メモリ不足で落ちる | `--preview` で低解像度確認 / カット分割出力 |
| 動画が真っ黒 | アセットパス誤り・プレースホルダーのみの可能性 |

## ライセンス・クレジット

- 本パイプライン：MIT License
- 使用フォント：Noto Sans JP (OFL), JetBrains Mono (OFL)
- ストーリー・設定：オリジナル（商用利用可）
- 生成動画の権利：制作者に帰属

## 次のステップ（PART 2 構想）

- `series_bible.md` の「シリーズ全体アーク」を参照
- EP11以降：観測者全員参加型システム「市民観測網」編
- 新主人公・新ルール・スケールアップ

---

**生成例**：
```bash
# 開発サイクル
python generate_video.py --ep 1 --preview --debug  # 確認
# → 台本調整 → アセット追加
python generate_video.py --ep 1  # 本番生成
# → 品質確認 → 次の話へ
```