#!/usr/bin/env python3
"""
LAST NOTICE シリーズ動画生成メインエントリーポイント

使用例:
    python generate_video.py --ep 1              # 第1話のみ生成
    python generate_video.py --all               # 全話生成
    python generate_video.py --ep 1 --preview    # プレビュー生成（低解像度・高速）
    python generate_video.py --init-assets       # アセットプレースホルダー作成
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# プロジェクトルートをパスに追加
SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPTS_DIR))

from composer import VideoComposer, create_placeholder_assets
from config import EPISODES_DIR, ASSETS_DIR, OUTPUT_DIR, DEBUG


def load_episode(ep_num: int) -> dict:
    """エピソードJSON読み込み"""
    ep_path = EPISODES_DIR / f"ep{ep_num:02d}.json"
    if not ep_path.exists():
        raise FileNotFoundError(f"Episode {ep_num} not found: {ep_path}")
    with open(ep_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_all_episodes() -> List[dict]:
    """全エピソード読み込み（存在するもののみ）"""
    episodes = []
    for ep_path in sorted(EPISODES_DIR.glob("ep*.json")):
        with open(ep_path, 'r', encoding='utf-8') as f:
            episodes.append(json.load(f))
    return episodes


def load_signal_void_series() -> List[dict]:
    """SIGNAL:VOID シリーズ全10話読み込み"""
    episodes = []
    for i in range(1, 11):
        ep_path = EPISODES_DIR / f"signal_void_ep{i:02d}.json"
        if ep_path.exists():
            with open(ep_path, 'r', encoding='utf-8') as f:
                episodes.append(json.load(f))
    return episodes


def generate_episode(ep_num: int, preview: bool = False, assets_dir: Path = ASSETS_DIR, output_dir: Path = OUTPUT_DIR) -> Path:
    """単話生成"""
    episode_data = load_episode(ep_num)
    composer = VideoComposer(assets_dir, output_dir)
    return composer.compose_episode(episode_data, preview=preview)


def generate_series(preview: bool = False, assets_dir: Path = ASSETS_DIR, output_dir: Path = OUTPUT_DIR) -> List[Path]:
    """シリーズ全話生成"""
    episodes = load_all_episodes()
    if not episodes:
        raise RuntimeError("No episodes found in episodes/")
    composer = VideoComposer(assets_dir, output_dir)
    return composer.compose_series(episodes, preview=preview)


def generate_signal_void_series(preview: bool = False, assets_dir: Path = ASSETS_DIR, output_dir: Path = OUTPUT_DIR) -> List[Path]:
    """SIGNAL:VOID シリーズ全10話生成"""
    episodes = load_signal_void_series()
    if not episodes:
        raise RuntimeError("No SIGNAL:VOID episodes found in episodes/")
    composer = VideoComposer(assets_dir, output_dir)
    return composer.compose_series(episodes, preview=preview)


def main():
    parser = argparse.ArgumentParser(
        description="LAST NOTICE / SIGNAL:VOID ショート動画シリーズ生成ツール",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --ep 1                    # LAST NOTICE 第1話を本番品質で生成
  %(prog)s --ep 1 --preview          # 第1話をプレビュー品質で生成（高速）
  %(prog)s --all                     # LAST NOTICE 全話を本番品質で生成
  %(prog)s --signal-void             # SIGNAL:VOID 全10話生成
  %(prog)s --signal-void --preview   # SIGNAL:VOID プレビュー品質で生成
  %(prog)s --signal-void-ep 1        # SIGNAL:VOID 第1話のみ生成
  %(prog)s --init-assets             # アセットディレクトリ構造・プレースホルダー作成
        """
    )

    parser.add_argument("--ep", type=int, metavar="N", help="LAST NOTICE: 生成する話数 (1-10)")
    parser.add_argument("--all", action="store_true", help="LAST NOTICE: 全話生成")
    parser.add_argument("--signal-void", action="store_true", help="SIGNAL:VOID 全10話生成")
    parser.add_argument("--signal-void-ep", type=int, metavar="N", help="SIGNAL:VOID: 生成する話数 (1-10)")
    parser.add_argument("--preview", action="store_true", help="プレビュー品質（低解像度・高速・低CRF）")
    parser.add_argument("--init-assets", action="store_true", help="アセットディレクトリ構造・プレースホルダー作成")
    parser.add_argument("--assets-dir", type=Path, default=ASSETS_DIR, help="アセットディレクトリ")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="出力ディレクトリ")
    parser.add_argument("--debug", action="store_true", help="デバッグモード（詳細ログ）")

    args = parser.parse_args()

    # デバッグフラグ
    if args.debug:
        DEBUG["render_preview_only"] = True
        DEBUG["show_cut_numbers"] = True
        DEBUG["show_phase_labels"] = True

    # アセット初期化
    if args.init_assets:
        print("[Main] Creating placeholder assets...")
        create_placeholder_assets(args.assets_dir)
        print("[Main] Done. Place actual assets in the created directories.")
        return 0

    # 入力検証
    has_action = args.ep or args.all or args.signal_void or args.signal_void_ep
    if not has_action:
        parser.error("Either --ep N, --all, --signal-void, --signal-void-ep N, or --init-assets is required")

    if args.ep and (args.ep < 1 or args.ep > 10):
        parser.error("LAST NOTICE episode number must be 1-10")

    if args.signal_void_ep and (args.signal_void_ep < 1 or args.signal_void_ep > 10):
        parser.error("SIGNAL:VOID episode number must be 1-10")

    try:
        if args.signal_void:
            print(f"[Main] Generating SIGNAL:VOID full series ({'preview' if args.preview else 'production'} quality)...")
            outputs = generate_signal_void_series(preview=args.preview, assets_dir=args.assets_dir, output_dir=args.output_dir)
            print(f"[Main] Generated {len(outputs)} episodes:")
            for out in outputs:
                print(f"  - {out}")
        elif args.signal_void_ep:
            print(f"[Main] Generating SIGNAL:VOID Episode {args.signal_void_ep} ({'preview' if args.preview else 'production'} quality)...")
            ep_path = EPISODES_DIR / f"signal_void_ep{args.signal_void_ep:02d}.json"
            if not ep_path.exists():
                raise FileNotFoundError(f"SIGNAL:VOID Episode {args.signal_void_ep} not found: {ep_path}")
            with open(ep_path, 'r', encoding='utf-8') as f:
                episode_data = json.load(f)
            composer = VideoComposer(args.assets_dir, args.output_dir)
            output = composer.compose_episode(episode_data, preview=args.preview)
            print(f"[Main] Generated: {output}")
        elif args.all:
            print(f"[Main] Generating LAST NOTICE full series ({'preview' if args.preview else 'production'} quality)...")
            outputs = generate_series(preview=args.preview, assets_dir=args.assets_dir, output_dir=args.output_dir)
            print(f"[Main] Generated {len(outputs)} episodes:")
            for out in outputs:
                print(f"  - {out}")
        else:
            print(f"[Main] Generating LAST NOTICE Episode {args.ep} ({'preview' if args.preview else 'production'} quality)...")
            output = generate_episode(args.ep, preview=args.preview, assets_dir=args.assets_dir, output_dir=args.output_dir)
            print(f"[Main] Generated: {output}")

        return 0

    except FileNotFoundError as e:
        print(f"[Error] {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[Error] {e}", file=sys.stderr)
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())