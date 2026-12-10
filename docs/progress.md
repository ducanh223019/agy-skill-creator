# Progress — `skill-creator` Antigravity (`v2.0.0` → `v3.0.0`)

- **Thời điểm hoàn tất phát hành `v3.0.0`:** `2026-12-10T18:10:00+07:00`
- **Thư mục làm việc:** `d:\Skill Antigravity`
- **Git phát hành:** nhánh `main`, commit mã nguồn `9b88337` (`+1896/-242` trên 39 tệp) + commit phát hành tài liệu đối chiếu & đóng gói `v3.0.0`, tag `v3.0.0` đã đẩy lên `origin`. Worktree tạm `v2.0.0` tại `C:\Users\Duc Anh\AppData\Local\Temp\skill-creator-v2-baseline` đã được xóa sạch.

---

## 1. Toàn bộ hạng mục đã hoàn thành (`v3.0.0`)

1. **Nghiên cứu & Đặc tả `v3.0.0`:**
   - Tổng hợp 4 nguồn tại `d:\Skill Antigravity\docs\RESEARCH_SYNTHESIS.md` (PDF #1 37 trang, PDF #2 *Cẩm nang Agent Harness* 8 trang, tài liệu công khai Anthropic/`anthropics/skills`/`agentskills.io`, và đo thực tế 29 model `GEMINI_API_KEY`).
   - Lập ma trận truy vết `R-01`–`R-13` tại `d:\Skill Antigravity\docs\SPEC_V3.md`.
2. **Triển khai mã nguồn & tài liệu `v3.0.0` (`9b88337`):**
   - Scripts: `utils.py` (`extract_json_object`), `backends.py` (`json_mode`, backoff retry `429`/`503`, `SKILL_CREATOR_GENAI_FALLBACK_MODELS`), `check_env.py` (`--probe`), `quick_validate.py` (NTFS exact `SKILL.md` casing, cấm `claude`/`anthropic`, quét `< >` toàn bộ YAML, `compatibility <= 500`, cảnh báo `README.md` nội bộ / `< 5000` từ / link sâu), `skill_audit.py` (`AP16`–`AP18`), `grade_runs.py` (`max_words`, `max_length`, `outcome_file_nonempty`, `_detect_confident_failure()`), `aggregate_benchmark.py` (`pass@k`, `pass^k`, `worst_run_pass_rate`, `tool_calls`/`errors`), `eval-viewer/viewer.html`, `workspace.py` (`init-state` 4+1 files), `scaffold_skill.py` (`Critical Invariants`, `Done Condition`, `Troubleshooting`, lỗi JSON có cấu trúc, `--with-harness-state`), `improve_description.py`.
   - Docs & Manifest: `SKILL.md` (`131` dòng toàn tệp / `113` dòng body, description `644` ký tự), `references/harness_design.md`, `agents/{grader,analyzer}.md`, `phases/{phase0,phase2,phase3,phase4,phase6}*.md`, `references/{anti_patterns,writing_guide,description_guide,antigravity_windows,schemas}.md`, `templates/SKILL.template.md`, `vi/{quy_trinh,thuat_ngu}.md`, `plugin.json` (`3.0.0`), `CHANGELOG.md`, `README.md`, `.gitignore` (thêm `.context-pilot/`), `install.ps1` (loại `.context-pilot`), `tests/test_skill_creator.py` (+7 test `v3`).
3. **Kiểm thử A/B đa luồng thật `v2.0.0` vs `v3.0.0` & Báo cáo đối chiếu (`docs/V2_VS_V3_COMPARISON.md`):**
   - **Suite 1 (`agy`, 6 runs, 3 workers):** Rubric `v2` `20/30 (66.7%)` vs `v3` **`30/30 (100.0%)`**. **3/3 Blind Comparator độc lập** đều chọn **`v3` thắng** (`Case 1`: `9.0` vs `8.3`; `Case 2` đảo vị trí `A=v3`: `9.7` vs `8.3`; `Case 3`: `9.3` vs `9.0`).
   - **Suite 2 (`genai`, 18 runs = 3 trials/case):** Trên các lượt parse hợp lệ: `v3` **`10.0/10 (sd=0.0)`** (`7/9` parsed) vs `v2` `7.12/10 (sd=0.64)` (`8/9` parsed); `pass@3` (`>=8/10`) **`100%` vs `66.7%`**, `pass^3` **`33.3%` vs `0%`**.
   - **Suite 3 (`agy` & `genai` triggers, 10 câu song ngữ × 3 lượt):**
     - `agy`: `v2` `10/10` (`Acc=1.0`, `181.80s`, `828` ký tự) vs `v3` **`10/10`** (`Acc=1.0`, `167.95s` `-7.6%`, `644` ký tự `-22.2%`).
     - `genai` (`gemini-3.5-flash-lite`, paced `4.1s`, `0` probe errors): `v2` `8/10` (`tp=8, tn=15, fn=7`, `Recall=0.5333`, `Acc=0.7667`, `119.88s`) vs `v3` **`9/10`** (`tp=10, tn=15, fn=5`, `Recall=0.6667`, `Acc=0.8333`, `122.97s`).
   - **Suite 4 (`genai` resilience):** `v2` sập ngay `503 UNAVAILABLE` trên `gemini-4-hydrogen`; `v3` retry thành công (`78.141s`, `{"ok": true}`), và `v3` `json_mode` đạt `3/3` (`0.563s–1.0s`).
4. **Đóng gói, Cài đặt Plugin Toàn cục & Xác minh cuối:**
   - Đóng gói `d:\Skill Antigravity\dist\skill-creator.skill` (**`55` tệp**, **`184,238` bytes**, `0` warnings).
   - Cài đặt plugin toàn cục qua `install.ps1 -Target plugin -Force` → `C:\Users\Duc Anh\.gemini\config\plugins\skill-creator`, xác nhận `agy plugin list` báo `- skill-creator (enabled, 3.0.0)`.
   - Xóa worktree tạm `C:\Users\Duc Anh\AppData\Local\Temp\skill-creator-v2-baseline`.
   - Xác minh cuối trên cây sạch: `unittest` **31/31 OK** (`31.462s`); `quick_validate.py --strict --json` **PASS** (`0` errors/warnings); `skill_audit.py --fail-under A --json` **Grade S (`100.0`)**, `0/18` anti-patterns, `5/5` security `pass`; `check_env.py --json` `ready: true`.

---

## 2. Quyết định chính & Ghi chú bảo trì cho phiên bản sau

- Giữ `DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"` cho fan-out Free Tier + retry/backoff + fallback `SKILL_CREATOR_GENAI_FALLBACK_MODELS` (vì `models/gemin-hydrogen` `404` và `models/gemini-4-hydrogen` giới hạn 5 RPM hay `503`).
- Cài plugin bằng `install.ps1 -Target plugin -Force` trên Windows khi Antigravity App đang mở.
- Ghi chú cải tiến cho bản kế tiếp (`v3.1.0`): bổ sung kiểm tra đồng bộ mã lỗi giữa `SKILL.md` và `scripts/` trong `phase4_evaluate.md`, và thêm tùy chọn rate-limit/pacing cho `GenaiBackend` khi người dùng chạy `run_eval.py` trên gói Free Tier.
