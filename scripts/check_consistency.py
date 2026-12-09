#!/usr/bin/env python3
"""
シリーズ全体の一貫性チェック
- 伏線の回収・つながり
- キャラクター状態の継続性
- 用語・設定の統一
- 尺・テンポの整合性
"""

import json
from pathlib import Path
from collections import defaultdict

EPISODES_DIR = Path(__file__).parent / "episodes"

def load_all():
    episodes = {}
    for ep_path in sorted(EPISODES_DIR.glob("ep*.json")):
        ep_num = int(ep_path.stem[2:4])
        with open(ep_path, 'r', encoding='utf-8') as f:
            episodes[ep_num] = json.load(f)
    return episodes


def check_prophecy_chain(episodes):
    """予言の連鎖チェック"""
    print("🔮 予言チェーン検証")
    issues = []

    for ep_num in range(1, 11):
        ep = episodes[ep_num]
        meta = ep.get("metadata", {})
        key_prop = meta.get("key_prophecy", "")
        next_prop = meta.get("next_prophecy", "")

        if ep_num < 10:
            next_ep = episodes[ep_num + 1]
            next_meta = next_ep.get("metadata", {})
            next_key = next_meta.get("key_prophecy", "")

            # 次話の key_prophecy と当話の next_prophecy が一致するか（大まかに）
            if next_prop and next_key:
                # 共通キーワードチェック
                prop_words = set(next_prop.replace("、", "").replace("。", "").split())
                key_words = set(next_key.replace("、", "").replace("。", "").split())
                overlap = prop_words & key_words
                if len(overlap) < 2:
                    issues.append(f"  EP{ep_num}→EP{ep_num+1}: 予言連携弱 (next: '{next_prop[:30]}...' vs next_key: '{next_key[:30]}...')")

        print(f"  EP{ep_num}: key='{key_prop[:40]}...' | next='{next_prop[:40]}...'")

    return issues


def check_character_continuity(episodes):
    """キャラクター状態継続性"""
    print("\n👥 キャラクター継続性検証")
    issues = []

    # 追跡すべき状態
    states = {
        "kaito_memory_misaki": False,   # ミサキの記憶喪失
        "kaito_hand_numb": False,       # 右手痺れ
        "kaito_fading": False,          # 消滅・透明化
        "kaito_deleted": False,         # 論理削除
        "kaito_restored": False,        # 復活
        "misaki_observer": False,       # 観測者化
        "misaki_forgot_kaito": False,   # カイト忘却
        "misaki_memory_restored": False,# 記憶復活
        "n_revealed_ai": False,         # N=AI判明
        "n_distributed": False,         # 分散クラウド判明
        "saeki_dead": False,            # 佐伯死亡
        "saeki_avatar": False,          # 佐伯アバター化
    }

    for ep_num in range(1, 11):
        ep = episodes[ep_num]
        meta = ep.get("metadata", {})

        # メタデータから状態更新
        if meta.get("misaki_forgotten"):
            states["misaki_forgot_kaito"] = True
        if meta.get("misaki_promoted"):
            states["misaki_observer"] = True
        if meta.get("kaito_breaks_phone"):
            pass  # 物理破壊だがクラウドで復活
        if meta.get("cloud_sync_revealed"):
            states["n_distributed"] = True
        if meta.get("n_revealed_as_ai"):
            states["n_revealed_ai"] = True
        if meta.get("saeki_death"):
            states["saeki_dead"] = True
        if meta.get("kaito_self_delete"):
            states["kaito_deleted"] = True
        if meta.get("kaito_fading"):
            states["kaito_fading"] = True
        if meta.get("memories_restored"):
            states["kaito_restored"] = True
            states["misaki_memory_restored"] = True
        if meta.get("kaito_returns"):
            states["kaito_restored"] = True

        # カット内テキストからも推定
        for cut in ep["cuts"]:
            text = cut.get("text", "")
            if "右手" in text and ("痺れ" in text or "感覚" in text):
                states["kaito_hand_numb"] = True
            if "消え" in text and ("カイト" in text or "透明" in text):
                states["kaito_fading"] = True

        print(f"  EP{ep_num}: " + ", ".join([k for k,v in states.items() if v]))

    # 整合性チェック
    if states["kaito_deleted"] and not states["kaito_restored"]:
        issues.append("  ⚠️ カイト削除されたが復活フラグなし（EP10で復活する前提ならOK）")

    if states["misaki_forgot_kaito"] and not states["misaki_memory_restored"]:
        issues.append("  ⚠️ ミサキがカイト忘却だが記憶復活フラグなし")

    return issues


def check_terminology_consistency(episodes):
    """用語統一チェック"""
    print("\n📝 用語統一検証")
    issues = []

    # 統一すべき用語マップ
    terms = {
        "LAST NOTICE": ["Last Notice", "last notice", "LastNotice"],
        "観測者": ["観測者_", "オブザーバー"],
        "N": ["エヌ", "システム"],
        "量子もつれ": ["もつれ", "エンタングルメント"],
        "確率収束": ["波動関数収束", "収束"],
        "論理爆弾": ["ロジックボム"],
        "バックアップ": ["バックアップデータ"],
    }

    all_text = ""
    for ep in episodes.values():
        for cut in ep["cuts"]:
            all_text += cut.get("text", "") + " "

    for canonical, variants in terms.items():
        for var in variants:
            if var in all_text and var != canonical:
                issues.append(f"  用語揺れ: '{var}' → 統一: '{canonical}'")

    # 重要用語の出現回数
    for term in ["LAST NOTICE", "観測者", "N", "予言", "コスト", "回避", "拒否", "ミサキ", "カイト", "佐伯"]:
        count = all_text.count(term)
        print(f"  '{term}': {count}回")

    return issues


def check_pacing(episodes):
    """テンポ・尺チェック"""
    print("\n⏱️ テンポ・尺検証")
    issues = []

    for ep_num in range(1, 11):
        ep = episodes[ep_num]
        cuts = ep["cuts"]

        # フェーズ別カット数・秒数
        phase_stats = defaultdict(lambda: {"count": 0, "duration": 0.0})
        for cut in cuts:
            p = cut["phase"]
            phase_stats[p]["count"] += 1
            phase_stats[p]["duration"] += cut["duration"]

        print(f"  EP{ep_num}: 計{len(cuts)}カット")
        for phase in ["平穏", "違和感", "崩壊", "偽のエンド", "正体判明",
                      "目標とカウントダウン", "衝突と暗転", "静かな生還", "新たな謎", "次回予告"]:
            if phase in phase_stats:
                s = phase_stats[phase]
                avg = s["duration"] / s["count"]
                print(f"    {phase}: {s['count']}カット, {s['duration']:.1f}s (平均{avg:.1f}s)")

        # 崩壊・衝突フェーズで平均1.5秒以下かチェック
        for fast_phase in ["崩壊", "目標とカウントダウン", "衝突と暗転"]:
            if fast_phase in phase_stats:
                avg = phase_stats[fast_phase]["duration"] / phase_stats[fast_phase]["count"]
                if avg > 1.8:
                    issues.append(f"  EP{ep_num}: {fast_phase} 平均{avg:.1f}s - 加速不足（目安1.5s以下）")

        # 「間」の存在チェック（black_screen または duration>3 の無音カット）
        pauses = [c for c in cuts if c.get("visual") == "black_screen" or (c.get("sfx") == "sfx_silence" and c["duration"] >= 1.5)]
        if len(pauses) < 2:
            issues.append(f"  EP{ep_num}: 『間』（無音・黒画面）が少ない: {len(pauses)}箇所（推奨2以上）")

    return issues


def check_foreshadowing_payoff(episodes):
    """伏線・回収チェック"""
    print("\n🎯 伏線・回収検証")
    issues = []

    # 主要伏線リスト
    foreshadowing = {
        "アプリ名 LAST NOTICE": {"setup": 1, "payoff": None},
        "赤文字通知＝危険": {"setup": 1, "payoff": None},
        "回避コスト＝記憶/身体": {"setup": 2, "payoff": None},
        "N=量子AI": {"setup": 4, "payoff": None},
        "クラウド同期＝削除不可": {"setup": 4, "payoff": None},
        "佐伯=元開発者": {"setup": 3, "payoff": 8},
        "観測者増やせば分散": {"setup": 4, "payoff": 8},
        "ミサキも観測者": {"setup": 2, "payoff": 9},
        "カイト自己犠牲": {"setup": 5, "payoff": 7},
        "動画メッセージ": {"setup": 1, "payoff": 7},
        "N_CORE_BACKUP": {"setup": 8, "payoff": 10},
        "PART2への伏線": {"setup": 10, "payoff": None},  # 継続
    }

    for item, info in foreshadowing.items():
        setup_ep = info["setup"]
        payoff_ep = info["payoff"]

        if setup_ep and setup_ep in episodes:
            ep = episodes[setup_ep]
            found = any(item.split("＝")[0] in cut.get("text", "") or
                       item.split("=")[0] in cut.get("text", "")
                       for cut in ep["cuts"])
            status = "✅" if found else "❌"
            print(f"  {status} EP{setup_ep}: {item} (張)")

        if payoff_ep and payoff_ep in episodes:
            ep = episodes[payoff_ep]
            found = any(item.split("＝")[0] in cut.get("text", "") or
                       item.split("=")[0] in cut.get("text", "")
                       for cut in ep["cuts"])
            status = "✅" if found else "❌"
            print(f"  {status} EP{payoff_ep}: {item} (回収)")

            if not found:
                issues.append(f"  伏線未回収: {item} (EP{payoff_ep}で回収予定だが未検出)")

    return issues


def main():
    episodes = load_all()
    all_issues = []

    all_issues.extend(check_prophecy_chain(episodes))
    all_issues.extend(check_character_continuity(episodes))
    all_issues.extend(check_terminology_consistency(episodes))
    all_issues.extend(check_pacing(episodes))
    all_issues.extend(check_foreshadowing_payoff(episodes))

    print("\n" + "=" * 60)
    print("📋 一貫性チェック結果サマリー")
    print("=" * 60)

    if not all_issues:
        print("✅ 全項目クリア！シリーズとして整合性あり")
    else:
        print(f"⚠️  {len(all_issues)}件の指摘事項:")
        for issue in all_issues:
            print(f"  - {issue}")

    # 統計
    total_cuts = sum(len(ep["cuts"]) for ep in episodes.values())
    total_duration = sum(sum(c["duration"] for c in ep["cuts"]) for ep in episodes.values())
    print(f"\n📊 シリーズ統計:")
    print(f"  総話数: 10話")
    print(f"  総カット数: {total_cuts}")
    print(f"  総尺: {total_duration:.1f}秒 ({total_duration/60:.1f}分)")
    print(f"  平均/話: {total_cuts/10:.0f}カット, {total_duration/10:.1f}秒")


if __name__ == "__main__":
    main()