# -*- coding: utf-8 -*-
# Copyright (c) 2026 DramaPipeline Author. All rights reserved.
"""v9.3 净室自研导演技能仓、跨媒介素材定妆排版、时期角色根名对齐与 H3 提示词精修门禁测试。"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import db
from src.presets import skill_manager
from src.presets import styles as style_presets
from src.stages import asset as asset_stage
from src.stages import prompt as prompt_stage
from src.stages import video as video_stage

ARTIFACT_DIR = Path(
    os.environ.get("DRAMA_TEST_ARTIFACTS")
    or (Path(tempfile.gettempdir()) / "drama_pipeline_test_artifacts")
)


def _find_free_port(start: int = 8629) -> int:
    for port in range(start, start + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("未找到空闲测试端口")


def _launch_browser(pw):
    for ch in ("chrome", "msedge", None):
        try:
            return pw.chromium.launch(headless=True, channel=ch) if ch else pw.chromium.launch(headless=True)
        except Exception:
            continue
    raise RuntimeError("无法启动 Chromium/Chrome/Edge 无头浏览器")


def test_01_cleanroom_zero_infringement_audit():
    """门禁 1：全仓净室静态扫描（单向 SHA-256 摘要校验，源码不留明文禁词），确保零外部标识且版权头齐全。"""
    import hashlib
    import re

    blocked_digests = {
        "0143cd87c1e8af41",
        "03b18a24612300c2",
        "0ac026f33eac7a4b",
        "1472950b8ae0b5cd",
        "1d43db791c388b70",
        "2cf072cc1d38ce6f",
        "574f44df31ff6824",
        "57e2762a934f374e",
        "d48f5dcbe4c43640",
        "db8133cf61f2ed37",
        "e3311a5d0db3b8fe",
    }
    scan_dirs = [ROOT / "skills", ROOT / "prompts", ROOT / "src", ROOT / "tests", ROOT / "docs"]
    exts = {".py", ".md", ".js", ".css", ".html", ".json"}

    violations: list[str] = []
    for base in scan_dirs:
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in exts or "__pycache__" in p.parts:
                continue
            low = p.read_text(encoding="utf-8", errors="ignore").lower()
            en_tokens = set(re.findall(r"[a-z0-9_.\-]{4,32}", low))
            cjk_runs = re.findall(r"[\u4e00-\u9fff]{2,20}", low)
            cjk_ngrams = {
                run[i : i + k]
                for run in cjk_runs
                for k in (2, 3)
                for i in range(0, max(0, len(run) - k + 1))
            }
            for tok in en_tokens | cjk_ngrams:
                if hashlib.sha256(tok.encode("utf-8")).hexdigest()[:16] in blocked_digests:
                    violations.append(f"{p.relative_to(ROOT)} 命中禁词摘要: {tok}")

    assert not violations, "净室零侵权门禁失败:\n" + "\n".join(violations)

    for py_rel in ("src/presets/skill_manager.py", "tests/test_v93_cleanroom_skills_and_h3_polish.py"):
        head = (ROOT / py_rel).read_text(encoding="utf-8")[:200]
        assert "Copyright (c) 2026 DramaPipeline Author. All rights reserved." in head, f"缺少自有版权头: {py_rel}"
    print("[PASS] test_01_cleanroom_zero_infringement_audit")


def test_02_skill_manager_baseline_and_security():
    """门禁 2：验证默认 native-default 100% 零干扰、5套内置技能解析与 ZIP 路径穿越拦截。"""
    items = skill_manager.list_skills()
    ids = {x["id"] for x in items}
    expected = {
        "native-default",
        "short-drama-hook",
        "martial-action-choreo",
        "suspense-noir",
        "period-slice-of-life",
    }
    assert expected.issubset(ids), f"内置技能缺失: {expected - ids}"

    # 核心红线：默认原版技能必须 100% 零附加注入，绝不污染原版基线提示词
    for stg in ("script", "asset", "prompt"):
        addon = skill_manager.build_stage_skill_addon("native-default", stg)
        assert addon == "", f"native-default 在阶段 {stg} 必须返回空字符串，实际返回: {addon!r}"
    assert skill_manager.allows_multicut_subshots("native-default") is False
    assert skill_manager.allows_multicut_subshots("short-drama-hook") is True
    assert skill_manager.allows_multicut_subshots("martial-action-choreo") is True
    assert skill_manager.allows_multicut_subshots("suspense-noir") is False

    hook_script_addon = skill_manager.build_stage_skill_addon("short-drama-hook", "script")
    assert "黄金前" in hook_script_addon or "钩子" in hook_script_addon
    noir_prompt_addon = skill_manager.build_stage_skill_addon("suspense-noir", "prompt")
    assert len(noir_prompt_addon) > 30

    # 安全测试：拦截 ../ 路径穿越恶意压缩包
    evil_buf = io.BytesIO()
    with zipfile.ZipFile(evil_buf, "w") as zf:
        zf.writestr("../../evil_escape/SKILL.md", "---\nname: Evil\n---\n")
    try:
        skill_manager.import_skill_archive(evil_buf.getvalue(), filename="evil.zip")
        raise AssertionError("未拦截路径穿越 ZIP 包！")
    except ValueError as exc:
        assert "路径" in str(exc) or "非法" in str(exc)

    # 合法自定义 ZIP 导入 -> 读取 -> 删除闭环
    test_slug = "ut-cleanroom-temp"
    good_buf = io.BytesIO()
    with zipfile.ZipFile(good_buf, "w") as zf:
        zf.writestr(
            f"{test_slug}/SKILL.md",
            "---\nname: 单元测试临时技能\ndescription: 仅用于自动化验证\nstages: script, prompt\nmulticut: false\n---\n\n## [stage:script]\n- 保持紧凑叙事推进。\n",
        )
    try:
        imp_list = skill_manager.import_skill_archive(good_buf.getvalue(), filename="good.zip", overwrite=True)
        assert isinstance(imp_list, list) and len(imp_list) == 1
        detail = skill_manager.get_skill(test_slug)
        assert detail["builtin"] is False and detail["name"] == "单元测试临时技能"
        assert "保持紧凑叙事推进" in skill_manager.build_stage_skill_addon(test_slug, "script")
    finally:
        if (skill_manager.SKILLS_ROOT / test_slug).exists():
            skill_manager.delete_custom_skill(test_slug)
    print("[PASS] test_02_skill_manager_baseline_and_security")


def test_03_cross_media_assets_carrier_text_and_scoped_names():
    """门禁 3：五大跨媒介排版、Q2 引号载体文字豁免、时期角色根名对齐与离屏画外音过滤。"""
    # 1. 跨媒介排版分类与负向词互斥
    m_live = style_presets.classify_style_medium("live_modern_35mm")
    assert m_live["family"] == "live_action"
    assert "turnaround" not in m_live["character_header"].lower()
    assert "anime" in m_live["neg_tokens"].lower()

    m_3d = style_presets.classify_style_medium("Unreal Engine 5 3D Chinese xianxia animation")
    assert m_3d["family"] == "cg_3d"
    assert "2d" in m_3d["neg_tokens"].lower()

    m_2d = style_presets.classify_style_medium("2D anime cel-shaded webtoon illustration")
    assert m_2d["family"] == "anime_2d"

    m_chibi = style_presets.classify_style_medium("cg_chibi_blindbox")
    assert m_chibi["family"] == "chibi_toy"
    assert "7-head" in m_chibi["neg_tokens"]

    m_mono = style_presets.classify_style_medium("monochromatic black-ink charcoal woodcut")
    assert m_mono["is_monochrome"] is True
    assert "vibrant colors" in m_mono["neg_tokens"]

    # 2. Q2 引号载体文字豁免 vs 默认防乱码
    tpl = (ROOT / "prompts" / "03_角色参考图.md").read_text(encoding="utf-8")
    sign_spec = 'Weathered wooden tavern plaque inscribed with "醉仙楼" hanging under eaves'
    assert asset_stage.has_explicit_carrier_text(sign_spec) is True
    p_carrier = asset_stage._build_asset_prompt(tpl, "prop", sign_spec, "cinematic realistic live-action")
    assert '"醉仙楼"' in p_carrier
    neg_carrier = asset_stage.build_asset_negative_prompt("prop", "cinematic realistic live-action", spec_text=sign_spec)
    assert "text, letters" not in neg_carrier.lower()

    plain_spec = "Ancient bronze sword with carved calligraphy on blade"
    assert asset_stage.has_explicit_carrier_text(plain_spec) is False
    p_plain = asset_stage._build_asset_prompt(tpl, "prop", plain_spec, "ancient wuxia period live-action")
    assert "calligraphy" not in p_plain.lower()
    neg_char_ancient = asset_stage.build_asset_negative_prompt(
        "character",
        "ancient wuxia period live-action",
        spec_text="young swordsman in linen robes",
    )
    assert "text, letters" in neg_char_ancient.lower()
    assert "wristwatch" in neg_char_ancient.lower()  # 古装时代防穿帮负向词

    # 3. 时期角色根名对齐与防亲属误撞
    assert asset_stage.match_character_name_scoped("唐三", "唐三（幼年）") is True
    assert asset_stage.match_character_name_scoped("萧炎", "萧炎·三年之约") is True
    assert asset_stage.match_character_name_scoped("小舞", "小舞妈") is False
    assert asset_stage.match_character_name_scoped("唐三", "唐昊") is False
    assert asset_stage.match_character_name_scoped("唐三（成年）", "唐三（幼年）") is False

    # 4. 离屏电话/传音过滤 + 锁声槽位根名命中
    name_to_id = {"陈长老": "id_chen", "唐三（幼年）": "id_ts"}
    char_names = {"陈长老", "唐三（幼年）"}
    speakers = asset_stage._extract_onscreen_speakers(
        {
            "visual": "清晨山坡上，五岁孩童迎风站立。",
            "dialogue": "陈长老（传音）：速速退后！\n唐三：我绝不退半步！\n旁白：山风呼啸。",
        },
        name_to_id=name_to_id,
        char_names=char_names,
    )
    assert speakers == ["唐三（幼年）"], f"在场说话人提取异常: {speakers}"

    bound_mock = [
        {"id": "s1", "category": "scene", "name": "圣魂村后山", "audio_path": ""},
        {"id": "c1", "category": "character", "name": "杰克村长", "audio_path": __file__},
        {"id": "c2", "category": "character", "name": "唐三（幼年）", "audio_path": __file__},
    ]
    voices = video_stage.extract_bound_voice_assets(bound_mock, "唐三：玄天功第一重，终于突破了！")
    assert len(voices) == 2 and voices[0]["name"] == "唐三（幼年）", f"时期后缀角色未排在第一锁声位: {voices}"
    print("[PASS] test_03_cross_media_assets_carrier_text_and_scoped_names")


def test_04_h3_weak_ref_silent_acoustics_and_polish():
    """门禁 4：H3 场景 weak_reference 解绑绿幕、无台词静默声景净化与锁槽锁词单镜微调。"""
    bound_assets = [
        {"id": "a1", "category": "scene", "name": "铁匠铺内·白日"},
        {"id": "a2", "category": "character", "name": "唐三（幼年）"},
    ]
    raw_h3 = (
        "subject_definitions:\n"
        "- __REF_1__: Indoor blacksmith forge location plate with stone hearth.\n"
        "- __REF_2__: Young boy character sheet in coarse linen tunic.\n\n"
        "summary:\n"
        "A continuous medium tracking shot inside __REF_1__ as __REF_2__ hammers glowing iron.\n\n"
        "retention_analysis:\n"
        "- __REF_1__: fully_preserved — keep exact background layout.\n"
        "- __REF_2__: fully_preserved — lock facial identity and outfit.\n\n"
        "detailed_description:\n"
        "From 00:00 to 00:10, camera glides laterally inside __REF_1__ while __REF_2__ swings the hammer. "
        "Someone says <d>乱入的野生台词</d> in the distance.\n\n"
        "overall_soundscape:\n"
        "Crisp metallic hammer strikes, faint whispers and background crowd chatter, crackling charcoal.\n\n"
        "non_diegetic_music:\n"
        "None.\n"
    )
    step1 = prompt_stage.enforce_scene_weak_reference(raw_h3, bound_assets)
    ret_part = step1.split("retention_analysis:", 1)[1].split("detailed_description:", 1)[0]
    assert "__REF_1__: weak_reference" in ret_part, f"场景未自动降级为 weak_reference:\n{ret_part}"
    assert "__REF_2__: fully_preserved" in ret_part, f"角色锁脸不应被改动:\n{ret_part}"

    # 纯撞击拟声词视为无人物开口台词
    assert prompt_stage.has_effective_spoken_dialogue("铁锤声：当——！") is False
    assert prompt_stage.has_effective_spoken_dialogue("唐三：爸爸，吃饭了。") is True

    step2 = prompt_stage.sanitize_silent_shot_acoustics(step1, has_dialogue=False)
    assert "<d>" not in step2 and "</d>" not in step2, "无台词镜残留了野生 <d> 标签"
    ss_part = step2.split("overall_soundscape:", 1)[1].split("non_diegetic_music:", 1)[0].lower()
    assert "whispers" not in ss_part and "chatter" not in ss_part, f"无台词镜残留易诱发鬼畜呢喃词: {ss_part}"
    assert "ambient stillness" in ss_part

    # 测试 polish_shot_prompt 锁槽锁词微调闭环（Mock LLM）
    db.init_db()
    pid = db.create_project("UT_Polish_Temp", style="cinematic live-action")
    try:
        cid = db.add_chapter(pid, "第1集", "唐三在厨房端起热粥喊爸爸吃饭。", seq=1)
        a_sc = db.add_asset(pid, "scene", "木屋厨房", "简朴木屋灶台", status="done")
        a_ch = db.add_asset(pid, "character", "唐三（幼年）", "蓝发孩童", status="done")
        db.add_shots(
            pid,
            cid,
            [
                {
                    "idx": 1,
                    "scene": "木屋厨房",
                    "camera": "中景平视缓推",
                    "visual": "唐三端起瓷碗看向里屋门口。",
                    "dialogue": "唐三：爸爸，吃饭了。",
                    "duration": 9.0,
                    "refs": json.dumps([a_sc, a_ch]),
                }
            ],
        )
        shot = db.shots_of(pid, cid)[0]
        sid = shot["id"]
        orig_prompt = (
            "subject_definitions:\n"
            "- __REF_1__: Rustic wooden kitchen environment plate with clay stove and rising steam, warm morning shafts.\n"
            "- __REF_2__: Young East Asian boy character sheet in patched coarse blue cloth shirt with calm eyes.\n\n"
            "summary:\n"
            "A 9-second continuous medium push-in inside __REF_1__ as __REF_2__ lifts a ceramic porridge bowl and calls toward the inner doorway.\n\n"
            "retention_analysis:\n"
            "- __REF_1__: weak_reference — preserve rustic stove materiality while allowing natural push-in parallax.\n"
            "- __REF_2__: fully_preserved — strictly maintain single human instance, facial structure, and patched shirt.\n\n"
            "detailed_description:\n"
            "At 00:00.0, warm dawn light slants across the wooden table inside __REF_1__ while steam curls above a clay pot. "
            "__REF_2__ stands beside the stove, both hands steady as he lifts a warm ceramic bowl, shoulders relaxing slightly. "
            "From 00:02.5 to 00:06.5, the camera pushes in smoothly toward a medium close-up as __REF_2__ turns his gaze toward the inner curtain. "
            "At 00:03.2, __REF_2__ (gentle warm boyish voice, clear calm delivery) says: <d>爸爸，吃饭了。</d> "
            "From 00:06.5 to 00:09.0, __REF_2__ sets the bowl neatly on the wooden table and waits with quiet attentiveness as steam drifts across the foreground.\n\n"
            "overall_soundscape:\n"
            "Soft bubbling porridge in the clay pot, ceramic bowl resting against wood, gentle morning breeze outside the window, clear Mandarin speech.\n\n"
            "non_diegetic_music:\n"
            "None. Pure diegetic kitchen ambiance and dialogue only.\n"
        )
        # 补足超过 1800 字符以满足 validate_video_prompt 长度要求
        pad_detail = (
            " Subtle dust motes shimmer only within the direct sunbeam near the window lattice while the shadowed timber wall retains crisp grain texture, "
            "natural depth of field softly separating __REF_2__ from the hearth background without any synthetic blur or static backdrop freeze."
        ) * 4
        orig_prompt = orig_prompt.replace("overall_soundscape:", pad_detail + "\n\noverall_soundscape:")
        db.update_shot(sid, prompt=orig_prompt, status="ready_for_video")

        mocked_polished = orig_prompt.replace(
            "medium push-in",
            "intimate 85mm close-up slow push-in",
        ).replace(
            "warm dawn light",
            "warm stove firelight side-rim glow",
        )
        with patch("src.stages.prompt.chat", return_value=mocked_polished):
            updated = prompt_stage.polish_shot_prompt(sid, "推近为85mm特写并改为炉火暖侧逆光")
        assert "__REF_1__: weak_reference" in updated["prompt"]
        assert "__REF_2__" in updated["prompt"]
        assert "<d>爸爸，吃饭了。</d>" in updated["prompt"]
        assert "85mm close-up" in updated["prompt"]
        assert updated["status"] == "ready_for_video"
    finally:
        db.delete_project(pid)
    print("[PASS] test_04_h3_weak_ref_silent_acoustics_and_polish")


def test_05_isolated_web_api_and_playwright_ui():
    """门禁 5：独立隔离端口启动 Web 服务，实测技能仓 API、工作台定向微调栏与模板中心技能页签并截图。"""
    from playwright.sync_api import sync_playwright

    port = _find_free_port(8629)
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["DRAMA_NO_WORKER"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.web.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    temp_pid = None
    try:
        ready = False
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"{base_url}/api/studio/skills", timeout=1.5) as r:
                    if r.status == 200:
                        data = json.loads(r.read().decode("utf-8"))
                        assert data["default_id"] == "native-default"
                        assert len(data["items"]) >= 5
                        ready = True
                        break
            except Exception:
                time.sleep(0.25)
        assert ready, "隔离测试端口 uvicorn 未就绪"

        # 通过 API 创建一个临时测试剧集（跑完在 finally 彻底清理）
        req_body = json.dumps(
            {
                "name": "v93净室技能验收样片",
                "novel": "清晨的山坡薄雾弥漫，少年盘膝坐在青石之上吐纳，远山天际泛起一抹微光。他缓缓睁开双眸，站起身望向山下的铁匠铺。",
                "input_mode": "novel",
                "style": "live_wuxia_cinema",
                "aspect": "16:9",
                "resolution": "480P",
                "pacing_mode": "fast_hook",
                "skill_id": "short-drama-hook",
                "auto_start": False,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/projects",
            data=req_body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            created_info = json.loads(resp.read().decode("utf-8"))
            temp_pid = created_info["project_id"]
            first_cid = created_info["first_chapter_id"]

        # 为临时项目预塞 1 段带提示词的分镜以便验证工作台定向微调栏
        db.add_shots(
            temp_pid,
            first_cid,
            [
                {
                    "idx": 1,
                    "scene": "山坡青石·黎明",
                    "camera": "中近景 · 85mm浅景深 · 侧45度微仰 · 极缓推镜",
                    "visual": "晨雾掠过草叶，少年盘坐青石缓缓睁眼，衣袂随山风轻拂。",
                    "dialogue": "林澈：这一式剑意，终于成了。",
                    "duration": 10.0,
                    "refs": "[]",
                }
            ],
        )
        st = db.shots_of(temp_pid, first_cid)[0]
        db.update_shot(
            st["id"],
            prompt=(
                "subject_definitions:\n- None.\n\nsummary:\n85mm medium close-up slow push-in at dawn.\n\n"
                "retention_analysis:\n- Natural outdoor mountain ridge.\n\n"
                "detailed_description:\nAt 00:02.0, young swordsman opens eyes and says: <d>这一式剑意，终于成了。</d>\n\n"
                "overall_soundscape:\nCrisp mountain wind rustling grass blades and clear speech.\n\n"
                "non_diegetic_music:\nNone.\n"
            ),
            status="ready_for_video",
        )

        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        shot_hub_png = ARTIFACT_DIR / "v93_cleanroom_skill_hub.png"
        shot_polish_png = ARTIFACT_DIR / "v93_cleanroom_prompt_polish.png"

        with sync_playwright() as pw:
            browser = _launch_browser(pw)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            context.add_init_script("localStorage.setItem('ds_onboard_done','1');")
            page = context.new_page()
            js_errors: list[str] = []
            page.on("pageerror", lambda e: js_errors.append(str(e)))
            page.on(
                "console",
                lambda m: js_errors.append(m.text) if m.type == "error" and "favicon" not in m.text.lower() else None,
            )

            page.goto(base_url, wait_until="networkidle")
            ver_txt = page.locator("#brandVersionTag").inner_text()
            assert "v9." in ver_txt, f"版本号异常: {ver_txt}"

            # 1) 验证首页参数簇包含导演技能选择器
            if page.locator("#btnComposerSpecToggle").get_attribute("aria-expanded") != "true":
                page.locator("#btnComposerSpecToggle").click()
            assert page.locator("#homeSkillSelect").is_visible()
            opt_cnt = page.locator("#homeSkillSelect option").count()
            assert opt_cnt >= 5, f"首页技能下拉选项不足 5 项: {opt_cnt}"

            # 2) 使用开发者维护热键 Ctrl+Shift+M 打开「提示词模板 · 导演技能与工作流中心」切换至「导演技能」并截图
            assert not page.locator("#sbBtnTemplates").is_visible(), "模板与工作流入口应对普通用户默认隐藏"
            page.keyboard.press("Control+Shift+M")
            page.locator("#templateModal").wait_for(state="visible", timeout=5000)
            page.locator('#tplKindPills .fp-btn[data-tkfilter="skill"]').click()
            page.wait_for_timeout(300)
            assert page.locator("#tplSkillToolbar").is_visible()
            assert page.locator("#tplNavList .tpl-nav-item").count() >= 5
            page.locator('#tplNavList .tpl-nav-item[data-tname="short-drama-hook"]').click()
            page.wait_for_timeout(250)
            page.screenshot(path=str(shot_hub_png))
            page.keyboard.press("Escape")
            page.locator("#templateModal").wait_for(state="hidden", timeout=4000)

            # 3) 打开刚创建的临时剧集工作台，展开「定向微调」与顶栏「工具 -> 导演技能档位」截图
            page.goto(f"{base_url}/#/project/{temp_pid}/video", wait_until="networkidle")
            page.wait_for_selector("#screenWorkspace.active", timeout=8000)
            page.wait_for_timeout(450)

            assert page.locator("#btnTogglePromptPolish").is_visible()
            page.locator("#btnTogglePromptPolish").click()
            assert page.locator("#promptPolishBar").is_visible()
            page.locator("#promptPolishBar .pp-chip").first.click()
            assert len(page.locator("#inpPromptPolish").input_value()) > 5

            # 同时点开顶栏「工具」菜单核验 #selWsSkill 已自动选中 short-drama-hook
            page.locator("#btnWsMoreTools").click()
            page.locator("#wsMoreMenuPopover").wait_for(state="visible", timeout=3000)
            assert page.locator("#selWsSkill").input_value() == "short-drama-hook"
            page.wait_for_timeout(250)
            page.screenshot(path=str(shot_polish_png))

            assert not js_errors, f"前端运行期出现 JS 错误: {js_errors}"
            browser.close()

        assert shot_hub_png.is_file() and shot_hub_png.stat().st_size > 15_000
        assert shot_polish_png.is_file() and shot_polish_png.stat().st_size > 15_000
        print("[PASS] test_05_isolated_web_api_and_playwright_ui")
    finally:
        if temp_pid:
            try:
                db.delete_project(temp_pid)
            except Exception:
                pass
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    test_01_cleanroom_zero_infringement_audit()
    test_02_skill_manager_baseline_and_security()
    test_03_cross_media_assets_carrier_text_and_scoped_names()
    test_04_h3_weak_ref_silent_acoustics_and_polish()
    test_05_isolated_web_api_and_playwright_ui()
    print("\nALL 5 V9.3 CLEAN-ROOM SKILL & H3 POLISH GATES PASSED!")
