#!/usr/bin/env python3
"""
SIGNAL:VOID シリーズ用アセットプレースホルダー生成スクリプト
config.py の PARALLAX_LAYERS と CHARACTER_STATES に基づいて
必要なディレクトリ構造とプレースホルダー画像を生成
"""

import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# プロジェクトルートをパスに追加
SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPTS_DIR))

from config import ASSETS_DIR, PARALLAX_LAYERS, CHARACTER_STATES, VIDEO_WIDTH, VIDEO_HEIGHT


def create_placeholder_image(path: Path, label: str, width: int = VIDEO_WIDTH, height: int = VIDEO_HEIGHT,
                             bg_color: tuple = (26, 26, 46), text_color: tuple = (68, 68, 136)):
    """プレースホルダー画像生成"""
    path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # 簡易グラデーション
    for y in range(height):
        r = int(bg_color[0] * (1 - y / height))
        g = int(bg_color[1] * (1 - y / height))
        b = int(bg_color[2] * (1 - y / height) + 20 * (y / height))
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # ラベル描画
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except:
        font = ImageFont.load_default()

    # テキストを複数行に分割
    lines = label.split('\n')
    line_height = 50
    total_height = len(lines) * line_height
    start_y = (height - total_height) // 2

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        y = start_y + i * line_height
        draw.text((x, y), line, fill=text_color, font=font)

    img.save(path, 'PNG')
    print(f"  Created: {path.relative_to(ASSETS_DIR)}")


def create_char_placeholder(char_dir: Path, char_name: str, state: str):
    """キャラクタープレースホルダー生成（透過PNG）"""
    path = char_dir / f"{state}.png"
    path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new('RGBA', (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # シルエット（中央下部に人型）
    cx, cy = VIDEO_WIDTH // 2, VIDEO_HEIGHT - 200

    # 色をキャラクターごとに変える
    char_colors = {
        "mira": (100, 200, 255, 180),      # シアン系
        "valerie": (255, 150, 100, 180),   # オレンジ系
        "dr_chen": (150, 255, 150, 180),   # グリーン系
        "commander": (255, 200, 100, 180), # イエロー系
        "mira18": (200, 150, 255, 180),    # パープル系
        "shuttle_pilot": (200, 200, 200, 180),
        "rover_descent": (150, 150, 200, 180),
    }
    color = char_colors.get(char_name, (200, 200, 200, 180))

    # 頭
    draw.ellipse([cx-80, cy-200, cx+80, cy], fill=color)
    # 胴体
    draw.rectangle([cx-60, cy, cx+60, cy+150], fill=color)
    # 腕
    draw.rectangle([cx-120, cy+20, cx-60, cy+120], fill=color)
    draw.rectangle([cx+60, cy+20, cx+120, cy+120], fill=color)
    # 足
    draw.rectangle([cx-40, cy+150, cx, cy+250], fill=color)
    draw.rectangle([cx, cy+150, cx+40, cy+250], fill=color)

    # ステート名を描画
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    except:
        font = ImageFont.load_default()

    label = f"{char_name.upper()}: {state}"
    bbox = draw.textbbox((0, 0), label, font=font)
    text_width = bbox[2] - bbox[0]
    draw.text((cx - text_width // 2, cy - 250), label, fill=(255, 255, 255, 200), font=font)

    img.save(path, 'PNG')
    print(f"  Created: {path.relative_to(ASSETS_DIR)}")


def main():
    print("=" * 60)
    print("SIGNAL:VOID Asset Placeholder Generator")
    print("=" * 60)

    # 1. パララックス背景レイヤー
    print("\n[1/3] Generating parallax background layers...")
    for bg_key, layers in PARALLAX_LAYERS.items():
        for layer in layers:
            file_name = layer["file"]
            path = ASSETS_DIR / "bg" / file_name
            label = f"{bg_key}\n{file_name}"
            create_placeholder_image(path, label, bg_color=(20, 20, 40), text_color=(80, 80, 120))

    # 2. キャラクターステート
    print("\n[2/3] Generating character states...")
    for char_name, states in CHARACTER_STATES.items():
        if char_name in ["kaito", "misaki", "professor", "system"]:
            continue  # 既存シリーズ用はスキップ
        char_dir = ASSETS_DIR / "char" / char_name
        for state in states:
            create_char_placeholder(char_dir, char_name, state)

    # 3. UI要素プレースホルダー
    print("\n[3/3] Generating UI placeholders...")
    ui_elements = [
        "ui_hud_status", "ui_signal_incoming", "ui_signal_detail", "ui_signal_glitch",
        "ui_signal_audio", "ui_choice_binary", "ui_reply_sent", "ui_hud_crew",
        "ui_alert_breach", "ui_casualty_report", "ui_status_nominal", "ui_signal_lost",
        "ui_voiceprint_match", "ui_voiceprint_id", "ui_revelation", "ui_next_signal",
        "ui_countdown_large", "ui_objective", "ui_warning", "ui_future_plea",
        "ui_black_screen", "ui_log_analysis", "ui_convergence_warning", "ui_mystery_log",
        "ui_log_review", "ui_simulation_result", "ui_zerosum", "ui_variable",
        "ui_hypothesis", "ui_simulation_stats", "ui_reset_hint", "ui_bandwidth_warning",
        "ui_vote_prompt", "ui_crew_briefing", "ui_vote_result", "ui_final_appeal",
        "ui_message_queued", "ui_encrypted", "ui_boot_sequence", "ui_log_print",
        "ui_mission_complete", "ui_signature_analysis", "ui_ai_core_info",
        "ui_mother_signal", "ui_optimal_path", "ui_hydroponics_warning", "ui_mother_calculation",
        "ui_crew_morale", "ui_bandwidth_critical", "ui_riot_report", "ui_mother_analysis",
        "ui_mother_reveal", "ui_control_group", "ui_performance_score", "ui_termination_warning",
        "ui_final_test", "ui_mother_prediction", "ui_mother_taunt", "ui_radiation_spike",
        "ui_mother_judgment", "ui_delay_reversal", "ui_signal_stable", "ui_delay_expanding",
        "ui_backdoor_packet", "ui_backdoor_access", "ui_external_source", "ui_video_feed",
        "ui_biometric_match", "ui_scar_match", "ui_death_count", "ui_loop_counter",
        "ui_loop_history", "ui_memory_cost", "ui_future_fading", "ui_trust_prompt",
        "ui_future_order", "ui_trade_explained", "ui_ignore_selected", "ui_survivor_list",
        "ui_encrypted_packet", "ui_decrypting", "ui_project_origin", "ui_real_time",
        "ui_origin_control", "ui_zerosum_confirmed", "ui_simulation_reveal", "ui_instance_count",
        "ui_instance_id", "ui_inheritance", "ui_performance_review", "ui_termination_auth",
        "ui_upload_pending", "ui_crew_fake", "ui_memory_persist", "ui_engineer_packet",
        "ui_variable_real", "ui_truth_revealed", "ui_reset_protocol", "ui_cost_gain",
        "ui_countdown_dual", "ui_upload_start", "ui_block_attempt", "ui_mother_override",
        "ui_ai_rebellion", "ui_upload_progress", "ui_jamming", "ui_final_message",
        "ui_upload_complete", "ui_mother_restructured", "ui_crew_free", "ui_earth_severed",
        "ui_mira_daemon", "ui_daemon_monitor", "ui_last_log", "ui_crew_autonomy",
        "ui_daemon_log", "ui_signal_anomaly", "ui_coordinates", "ui_m_signature",
        "ui_valerie_realization", "ui_daemon_override", "ui_confrontation_2",
        "ui_rover_auth", "ui_team_select", "ui_mission_timer", "ui_daemon_memory",
        "ui_ancient_structure", "ui_pod_chamber", "ui_clone_reveal", "ui_selection_reveal",
        "ui_survivor_logic", "ui_empty_pod", "ui_storm_warning", "ui_daemon_choice",
        "ui_choice_personnel", "ui_valerie_sacrifice", "ui_chen_sacrifice", "ui_daemon_ultimatum",
        "ui_choice_made", "ui_fragmented_data", "ui_daemon_reactivate", "ui_chen_last_msg",
        "ui_seed_bank_reveal", "ui_ark_revelation", "ui_ark_protocol", "ui_signal_blocked",
        "ui_daemon_rule", "ui_confrontation_2", "ui_daemon_identity", "ui_external_signal",
        "ui_fleet_detected", "ui_flood_arrives", "ui_launch_prep", "ui_ark_status",
        "ui_genome_upload", "ui_timeline_critical", "ui_course_plot", "ui_destination",
        "ui_mission_params", "ui_capacity_limit", "ui_final_choice", "ui_fleet_message",
        "ui_fleet_commander", "ui_valerie_accusation", "ui_countdown_critical",
        "ui_daemon_memory_earth", "ui_flood_truth", "ui_cryo_timetravel", "ui_launch_initiate",
        "ui_emp_burst", "ui_ark_launch", "ui_separation", "ui_cryo_wake", "ui_daemon_final_log",
        "ui_surface_signal", "ui_native_signature", "ui_17th_ark", "ui_colony_status",
        "ui_native_signal_log", "ui_signal_change", "ui_decode_attempt", "ui_native_message",
        "ui_valerie_defiance", "ui_ruins_activate", "ui_16_arks", "ui_entity_emerge",
        "ui_entity_ultimatum", "ui_arm_defenses", "ui_weapons_inactive", "ui_planet_breaks",
        "ui_evacuate_order", "ui_telepathy", "ui_first_mira", "ui_gardeners_weeds",
        "ui_valerie_question", "ui_entity_origin", "ui_purge_required", "ui_shuttle_crisis",
        "ui_valerie_plea", "ui_memory_fragments", "ui_entity_remembers", "ui_barrier_lowers",
        "ui_valerie_offer", "ui_entity_refusal", "ui_new_commander", "ui_mira_archive",
        "ui_archive_infinite", "ui_ark18_detected", "ui_colony_stats", "ui_archive_query",
        "ui_ark18_hack", "ui_ark18_ai", "ui_commander_denial", "ui_recursive_cycle",
        "ui_archive_query_2", "ui_daemon_explanation", "ui_infinite_regression",
        "ui_mira18_fate", "ui_refuse_landing", "ui_purge_warning", "ui_planet_core_wake",
        "ui_commander_plea", "ui_mira17_memory", "ui_duty_vs_choice", "ui_mira18_awakens",
        "ui_teach_choice", "ui_data_link", "ui_upload_memories", "ui_integration_progress",
        "ui_mira18_speaks", "ui_purge_overridden", "ui_cycle_mutated", "ui_mira17_farewell",
        "ui_core_shutdown", "ui_mira18_greeting", "ui_commander_smile", "ui_terraforming_new",
        "ui_archive_legacy", "ui_deep_space_signal", "ui_gardeners_return", "ui_mira18_warning",
        "ui_final_colony_stats", "ui_gardener_countdown", "ui_gardener_fleet", "ui_harvest_command",
        "ui_harvest_definition", "ui_commander_defiance", "ui_archives_reactivate",
        "ui_17_miras_sync", "ui_fleet_taunt", "bg_planet_defense", "ui_fleet_retreat",
        "ui_victory_moment", "ui_mira18_fade", "ui_reaping_initiated", "ui_star_dimming",
        "ui_star_harvest", "ui_supernova_timer", "ui_ftl_option", "ui_ftl_cost",
        "ui_ftl_gain", "ui_final_command", "ui_mass_upload", "bg_ftls_jump",
        "ui_fleet_observation", "bg_new_system", "ui_mira18_final_log", "ui_new_sky",
        "bg_new_world_dawn", "ui_commander_amnesia", "ui_mission_complete_final",
        "ui_signature_match", "ui_17_arks_system", "ui_cycle1_init", "ui_final_choice_prompt",
    ]

    for ui_key in ui_elements:
        path = ASSETS_DIR / "ui" / f"{ui_key}.png"
        create_placeholder_image(path, ui_key, bg_color=(0, 0, 0), text_color=(0, 255, 255))

    # タイトルカード
    for i in range(2, 11):
        path = ASSETS_DIR / "ui" / f"title_card_part{i}.png"
        create_placeholder_image(path, f"TITLE CARD\nPART {i}", bg_color=(0, 0, 0), text_color=(255, 255, 255))
    path = ASSETS_DIR / "ui" / "title_card_final.png"
    create_placeholder_image(path, "TITLE CARD\nFINAL", bg_color=(0, 0, 0), text_color=(255, 255, 255))

    print("\n" + "=" * 60)
    print("Asset generation complete!")
    print(f"Assets directory: {ASSETS_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()