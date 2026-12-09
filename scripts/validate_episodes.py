#!/usr/bin/env python3
"""
エピソードJSON検証スクリプト
全話の構造・整合性・ルール準拠をチェック
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any

EPISODES_DIR = Path(__file__).parent / "episodes"

# 必須フィールド
REQUIRED_EPISODE_FIELDS = ["episode", "title", "subtitle", "duration_target_sec", "cuts", "metadata"]
REQUIRED_CUT_FIELDS = ["cut", "phase", "text", "duration", "visual", "char", "sfx", "teletext_style", "teletext_color"]

# 有効なフェーズ
VALID_PHASES = [
    "平穏", "違和感", "崩壊", "偽のエンド", "正体判明",
    "目標とカウントダウン", "衝突と暗転", "静かな生還", "新たな謎", "次回予告"
]

# 有効なテロップスタイル
VALID_TELOP_STYLES = [
    "normal", "emphasis", "prophecy", "countdown", "title", "ending", "none"
]

# 有効なテロップ色
VALID_TELOP_COLORS = [
    "white", "red", "green", "cyan", "yellow", "magenta"
]


def validate_episode(ep_path: Path) -> List[str]:
    """単一エピソード検証。エラーメッセージリスト返却"""
    errors = []

    try:
        with open(ep_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return [f"JSON構文エラー: {e}"]

    # エピソードレベル検証
    for field in REQUIRED_EPISODE_FIELDS:
        if field not in data:
            errors.append(f"必須フィールド欠落: {field}")

    if "episode" in data:
        ep_num = data["episode"]
        if not isinstance(ep_num, int) or ep_num < 1 or ep_num > 10:
            errors.append(f"episode番号不正: {ep_num} (1-10で指定)")

    # カット検証
    cuts = data.get("cuts", [])
    if not isinstance(cuts, list):
        errors.append("cuts は配列でなければならない")
        return errors

    if len(cuts) == 0:
        errors.append("カットが空です")
        return errors

    seen_cut_nums = set()
    total_duration = 0.0
    phase_counts = {}

    for i, cut in enumerate(cuts):
        cut_num = cut.get("cut")
        if cut_num in seen_cut_nums:
            errors.append(f"カット番号重複: {cut_num}")
        seen_cut_nums.add(cut_num)

        # 連番チェック
        if cut_num != i + 1:
            errors.append(f"カット番号不連続: 期待={i+1}, 実際={cut_num}")

        # 必須フィールド
        for field in REQUIRED_CUT_FIELDS:
            if field not in cut:
                errors.append(f"カット{cut_num}: 必須フィールド欠落: {field}")

        # フェーズ検証
        phase = cut.get("phase")
        if phase not in VALID_PHASES:
            errors.append(f"カット{cut_num}: 無効なフェーズ: {phase}")

        phase_counts[phase] = phase_counts.get(phase, 0) + 1

        # テロップスタイル検証
        style = cut.get("teletext_style")
        if style not in VALID_TELOP_STYLES:
            errors.append(f"カット{cut_num}: 無効なテロップスタイル: {style}")

        # テロップ色検証
        color = cut.get("teletext_color")
        if color not in VALID_TELOP_COLORS:
            errors.append(f"カット{cut_num}: 無効なテロップ色: {color}")

        # 秒数検証
        duration = cut.get("duration")
        if not isinstance(duration, (int, float)) or duration <= 0:
            errors.append(f"カット{cut_num}: duration不正: {duration}")
        total_duration += duration

        # テキスト空チェック
        text = cut.get("text", "")
        if style != "none" and not text.strip():
            errors.append(f"カット{cut_num}: テロップありだがテキスト空")

    # 総尺チェック
    target = data.get("duration_target_sec", 80)
    if abs(total_duration - target) > 10:
        errors.append(f"総尺({total_duration:.1f}s)が目標({target}s)から大きく逸脱 (>10s)")

    # フェーズ順序チェック（大まかに）
    phase_order = [c["phase"] for c in cuts]
    expected_order = VALID_PHASES
    last_idx = -1
    for p in phase_order:
        try:
            idx = expected_order.index(p)
            if idx < last_idx:
                errors.append(f"フェーズ順序逆転の可能性: {p} (前: {expected_order[last_idx]})")
            last_idx = idx
        except ValueError:
            pass  # 既にエラーとして検出済み

    # 全フェーズ網羅チェック
    missing_phases = set(VALID_PHASES) - set(phase_counts.keys())
    if missing_phases:
        errors.append(f"未使用フェーズ: {', '.join(missing_phases)}")

    return errors


def validate_all() -> Dict[int, List[str]]:
    """全エピソード検証"""
    results = {}
    for ep_path in sorted(EPISODES_DIR.glob("ep*.json")):
        ep_num = int(ep_path.stem[2:4])
        errors = validate_episode(ep_path)
        results[ep_num] = errors
    return results


def print_report(results: Dict[int, List[str]]):
    """検証結果表示"""
    print("=" * 60)
    print("LAST NOTICE エピソード検証レポート")
    print("=" * 60)

    total_errors = 0
    for ep_num in range(1, 11):
        errors = results.get(ep_num, ["ファイル不在"])
        status = "✅ OK" if not errors else f"❌ {len(errors)}エラー"
        print(f"\nEP{ep_num:02d}: {status}")

        for err in errors:
            print(f"  - {err}")
        total_errors += len(errors)

    print("\n" + "=" * 60)
    print(f"総エラー数: {total_errors}")
    if total_errors == 0:
        print("🎉 全エピソード検証通過！")
    else:
        print("⚠️  修正が必要です")
    print("=" * 60)


if __name__ == "__main__":
    results = validate_all()
    print_report(results)
    sys.exit(0 if all(not e for e in results.values()) else 1)