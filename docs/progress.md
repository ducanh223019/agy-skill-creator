# Progress — `skill-creator` Antigravity (`v2.0.0` → `v3.0.0` → `v3.1.0`)

- **Thời điểm cập nhật gần nhất:** `2026-12-10T18:56:00+07:00`
- **Thư mục làm việc:** `d:\Skill Antigravity`
- **Các mốc phát hành trên GitHub (`origin/main`):**
  - `v2.0.0` (`ff868f2`): bản phát hành nền tảng ban đầu.
  - `v3.0.0` (`9b88337` + `78d4779`): nâng cấp Agent Harness, `pass^k`, `GenaiBackend` retry/fallback, đối chiếu A/B thật `docs/V2_VS_V3_COMPARISON.md`.
  - `v3.1.0`: bổ sung kiểm tra khớp `error_code` tài liệu–script trong Phase 4/Grader và `--pace-seconds` rate limiter cho `GenaiBackend` Free Tier.

---

## 1. Mốc `v3.1.0` — Hoàn thiện từ các điểm rút ra sau đối chiếu `v2` vs `v3`

1. **(a) Kiểm tra khớp `error_code` & CLI giữa `SKILL.md` và `scripts/`:**
   - Cập nhật `skills/skill-creator/phases/phase4_evaluate.md` (Step 2 & Step 4), `skills/skill-creator/agents/grader.md` (Step 4), và `skills/skill-creator/vi/quy_trinh.md` (Phase 4) yêu cầu chạy thử `--help` + ca lỗi chủ đích để xác minh mọi `error_code`, exit code và cờ CLI ghi trong `SKILL.md` khớp 100% với đầu ra thật của `scripts/`.
2. **(b) Rate limiter luồng an toàn (`--pace-seconds`) cho `GenaiBackend` Free Tier:**
   - Thêm `_parse_pace_seconds()`, `GenaiBackend(..., pace_seconds=...)`, `_wait_for_pace()` dùng `threading.Lock()` (gọi trước mỗi `generate_content` trong `_generate()`), `--pace-seconds` vào `add_backend_args()` / `backend_from_args()`, và trường `genai_pace_seconds` trong `diagnose()` / `check_env.py`.
   - Cập nhật hướng dẫn tại `skills/skill-creator/references/antigravity_windows.md` và `skills/skill-creator/phases/phase6_optimize_description.md`.
3. **Đóng gói, Cài đặt & Kiểm thử `v3.1.0`:**
   - Nâng phiên bản lên `3.1.0` (`plugin.json`, `SKILL.md`, `CHANGELOG.md`).
   - Thêm kiểm thử `test_v3_1_genai_pace_seconds_and_phase4_error_code_parity` trong `tests/test_skill_creator.py` (**32/32 OK**, `33.123s`).
   - `quick_validate.py --strict --json` **PASS** (`0` errors/warnings); `skill_audit.py --fail-under A --json` **Grade S (`100.0`)**, `0/18` APs, `5/5` security `pass`; `check_env.py --json` `ready: true`, `genai_pace_seconds: 0.0`.
   - Đóng gói lại `dist/skill-creator.skill` (**55 tệp**, **185,615 bytes**, `0` warnings) và cập nhật plugin toàn cục qua `install.ps1 -Target plugin -Force` (`agy plugin list` xác nhận `- skill-creator (enabled, 3.1.0)`).

---

## 2. Mốc `v3.0.0` (Đã bảo toàn tại commit `78d4779` & tag `v3.0.0`)

1. **Nghiên cứu & Đặc tả `v3.0.0`:**
   - Tổng hợp 4 nguồn tại `d:\Skill Antigravity\docs\RESEARCH_SYNTHESIS.md` (PDF #1 37 trang, PDF #2 *Cẩm nang Agent Harness* 8 trang, tài liệu công khai Anthropic/`anthropics/skills`/`agentskills.io`, và đo thực tế 29 model `GEMINI_API_KEY`).
   - Lập ma trận truy vết `R-01`–`R-13` tại `d:\Skill Antigravity\docs\SPEC_V3.md`.
2. **Kiểm thử A/B đa luồng thật `v2.0.0` vs `v3.0.0` (`docs/V2_VS_V3_COMPARISON.md`):**
   - **Suite 1 (`agy`, 6 runs):** Rubric `v2` `20/30 (66.7%)` vs `v3` **`30/30 (100.0%)`**. **3/3 Blind Comparator độc lập** đều chọn **`v3` thắng** (`9.0` vs `8.3`; `9.7` vs `8.3`; `9.3` vs `9.0`).
   - **Suite 2 (`genai`, 18 runs):** Lượt parse hợp lệ `v3` **`10.0/10 (sd=0.0)`** vs `v2` `7.12/10 (sd=0.64)`; `pass@3` **`100%` vs `66.7%`**, `pass^3` **`33.3%` vs `0%`**.
   - **Suite 3 (`agy` & `genai` triggers, 10 câu × 3 lượt):** `agy` `10/10` vs `10/10` (`-7.6%` thời gian, `-22.2%` độ dài description); `genai` (`gemini-3.5-flash-lite`, paced `4.1s`, `0` probe errors) `v2` `8/10` (`Recall=0.5333`, `Acc=0.7667`) vs `v3` **`9/10`** (`Recall=0.6667`, `Acc=0.8333`).
   - **Suite 4 (`genai` resilience):** `v2` lỗi `503 UNAVAILABLE` ngay trên `gemini-4-hydrogen`; `v3` retry thành công (`78.141s`, `{"ok": true}`), `json_mode` đạt `3/3` (`0.563s–1.0s`).
3. **Dọn dẹp:** Worktree tạm `v2.0.0` đã được xóa sạch sau khi hoàn tất đối chiếu.
