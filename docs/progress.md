# Progress — `skill-creator` Antigravity (`v2.0.0` → `v3`)

- **Thời điểm chốt mốc:** `2026-12-10T17:13:02+07:00`
- **Thư mục làm việc:** `d:\Skill Antigravity`
- **Git mốc `v2.0.0`:** nhánh `main`, commit `ff868f2` (`feat(skill-skill-creator-ver2): initial verified release v2.0.0`), tags `v2.0.0` và `skill-skill-creator-ver2`, remote `origin` (`https://github.com/ducanh223019/skill-skill-creator-ver2.git`).
- **Context nguồn:** conversation `75cdd523-62f0-46f1-a343-3e08ef864af4` (`gemini-4-neon-xhigh`, `320538/512000` = `62.6%`).

---

## 1. Các bước đã hoàn thành (`v2.0.0` ổn định & đã đẩy GitHub)

1. **Xây dựng & kiểm thử chéo `ver_2` (`2.0.0`):**
   - Kiểm toán v1 và vá 11 lỗi (`V1-01`–`V1-11`) trong `d:\Skill Antigravity\docs\V1_AUDIT.md`; hoàn tất ma trận kiểm thử chéo 16 subagent trong `d:\Skill Antigravity\docs\CROSS_TESTING.md`.
   - Đóng gói `d:\Skill Antigravity\dist\skill-creator.skill` (54 tệp chuẩn POSIX, 168.656 bytes).
2. **Cấu hình môi trường Windows thực tế trên máy:**
   - `agy` CLI `v1.5.25` tại `C:\Users\Duc Anh\.gemini\bin\agy.exe` và `C:\Users\Duc Anh\AppData\Local\agy\bin\agy.exe` (đã thêm vào User `Path`; đặt User env `SKILL_CREATOR_AGY_PATH`).
   - Cài `google-genai` `3.8.0` trên Python `3.12.2`; người dùng đã đặt User env `GEMINI_API_KEY`.
   - Cài plugin `skill-creator` `v2.0.0` vào `C:\Users\Duc Anh\.gemini\config\plugins\skill-creator` (xác nhận `enabled` qua `agy plugin list`).
3. **Khởi tạo Git & đồng bộ GitHub:**
   - Commit gốc `ff868f2` (63 tệp), tags `v2.0.0` & `skill-skill-creator-ver2`, đã thiết lập `origin` tới `https://github.com/ducanh223019/skill-skill-creator-ver2.git`.

---

## 2. Quyết định chính & Ràng buộc

- **Windows-first & Song ngữ EN/VI:** Không dùng `select.select` trên pipe subprocess hoặc `.claude/commands/`; dùng luồng đọc nền + `queue.Queue`, `taskkill`, UTF-8 và thư mục `.agents/skills/<clean-name>/SKILL.md`.
- **Nâng cấp `v3` (đang thực hiện bởi Teamwork `6db33852-b464-4c2d-b0a1-7c8a2cbb422a`):**
  - Tổng hợp tri thức từ 2 PDF (`[BTL] Hướng dẫn đầy đủ để xây dựng Skills Claude AI (2026).pdf` + *Cẩm nang thực hành Agent Harness* 8 trang) và tài liệu công khai của Anthropic.
  - Đánh giá đổi default `genai` model từ `models/gemini-3.5-flash-lite` sang `models/gemin-hydrogen` trên `GEMINI_API_KEY` thật.
  - **Ràng buộc A/B nghiêm ngặt:** Giữ nguyên mốc `v2.0.0` để đối chứng; không dùng mock/synthetic thay cho chạy thật (`agy`/`genai`) khi so sánh `v2` vs `v3`; không tự chấm điểm thiếu kiểm chứng độc lập; không sao chép nguyên văn kho ngoài chưa điều chỉnh/kiểm chứng.

---

## 3. Đường dẫn tệp đã sửa / tạo (mốc `v2.0.0`)

- `d:\Skill Antigravity\skills\skill-creator\scripts\backends.py` — thêm đường dẫn `agy` mặc định trên Windows, sửa `WinError 32` (`ignore_cleanup_errors=True` + retry), đổi `DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"`.
- `d:\Skill Antigravity\skills\skill-creator\scripts\run_benchmark.py` — thêm `ignore_cleanup_errors=True` cho `TemporaryDirectory`.
- `d:\Skill Antigravity\skills\skill-creator\references\antigravity_windows.md` — cập nhật tài liệu model mặc định `gemini-3.5-flash-lite`.
- `d:\Skill Antigravity\tests\test_skill_creator.py` — sửa assertion `GenerateContentConfig` cho tương thích khi `google-genai` đã cài thật.
- `d:\Skill Antigravity\dist\skill-creator.skill` — gói `.skill` đã dựng lại sau các bản vá.
- `d:\Skill Antigravity\docs\V1_AUDIT.md`, `d:\Skill Antigravity\docs\CROSS_TESTING.md`, `d:\Skill Antigravity\install.ps1`, `d:\Skill Antigravity\plugin.json`.

---

## 4. Các bài kiểm tra đã chạy đạt (trên mốc `v2.0.0`)

- `python -B -m unittest discover -s "d:\Skill Antigravity\tests" -v` → **24/24 OK** (`25.273s`, exit `0`).
- `python -B "d:\Skill Antigravity\skills\skill-creator\scripts\check_env.py" --json` → `ready: true`, `selected_backend: "agy"`, `agy_available: true`, `genai_available: true`, `genai_model: "gemini-3.5-flash-lite"`.
- `quick_validate.py --json` → **PASS**; `skill_audit.py --fail-under A --json` → **Grade S (98.0, 5/5 security)**.
- Live `run_eval.py` (2 câu query thật):
  - `--backend agy` → **2/2 PASS** (`precision=1.0`, `recall=1.0`, `accuracy=1.0`, không còn `WinError 32`).
  - `--backend genai` → **2/2 PASS** (`precision=1.0`, `recall=1.0`, `accuracy=1.0`).

---

## 5. Cạm bẫy đã xử lý

- **`WinError 32` trên Windows:** `TemporaryDirectory.cleanup()` ném `PermissionError` ngay sau khi `agy.exe` thoát → đã thêm retry + `ignore_cleanup_errors=True`.
- **`gemini-2.5-flash` 404:** API báo ngừng hỗ trợ cho key mới → tạm chuyển sang `gemini-3.5-flash-lite` (đang đánh giá nâng lên `models/gemin-hydrogen` trong đợt `v3`).
- **`agy plugin install` gặp `Access is denied` khi Antigravity App đang mở:** do file watcher giữ khóa thư mục đích → dùng `install.ps1 -Target plugin -Force` cài đặt thành công.

---

## 6. Trạng thái dừng Teamwork `v3` & Việc tiếp theo cần làm ngay khi sang chat mới

- **Trạng thái dừng an toàn:** Đội Teamwork `v3` (`6db33852-b464-4c2d-b0a1-7c8a2cbb422a`) đã dừng hoàn toàn (`0` subagent đang chạy, `0` background task/cron, `0` tệp tracked bị sửa; mốc `v2.0.0` @ `ff868f2` nguyên vẹn).
- **Thành quả nghiên cứu & đo đạc `v3` đã lưu sẵn (KHÔNG cần làm lại ở chat mới):**
  - `d:\Skill Antigravity\docs\v3_teamwork_handoff.md` — bản handoff tổng hợp đầy đủ từ đội Teamwork `v3`.
  - `C:\Users\Duc Anh\.gemini\antigravity\brain\6db33852-b464-4c2d-b0a1-7c8a2cbb422a\scratch\.agents\teamwork\orchestrator\BASELINE_V2.md` — kiểm chứng baseline `v2` + kết quả đo thực tế 29 model trên `GEMINI_API_KEY`: `models/gemin-hydrogen` (`404 NOT_FOUND`), `models/gemini-4-hydrogen` (`0/8` do `503`/`429` giới hạn 5 RPM Free Tier), `models/gemini-3.5-flash-lite` (`6/6` đạt `100%`).
  - `C:\Users\Duc Anh\.gemini\antigravity\scratch\teamwork_tmp\cdcf8fe0-05c5-47c4-813d-532dc97c841c\pdf1_synthesis.md` — bản tổng hợp đầy đủ cả 37 trang PDF #1 (242 dòng).
  - `C:\Users\Duc Anh\.gemini\antigravity\brain\6db33852-b464-4c2d-b0a1-7c8a2cbb422a\scratch\.agents\teamwork\ORIGINAL_REQUEST.md` — Task Prompt đã phê duyệt kèm toàn văn OCR 8 trang PDF #2 (*Cẩm nang thực hành Agent Harness*).

1. **Đọc các tệp nền đã tổng hợp sẵn** (`d:\Skill Antigravity\docs\v3_teamwork_handoff.md`, `BASELINE_V2.md`, `pdf1_synthesis.md`, `ORIGINAL_REQUEST.md`) và giữ nguyên mốc `v2.0.0` (`ff868f2`).
2. **Hoàn tất nốt nghiên cứu công khai của Anthropic** (web/GitHub/X) kết hợp PDF #1 (`pdf1_synthesis.md`) và PDF #2 (*6 quyết định Agent Harness*) để viết `SPEC.md` (ánh xạ từng kỹ thuật vào thay đổi cụ thể của `v3`).
3. **Triển khai nâng cấp `v3` & chạy kiểm thử đa luồng live A/B `v2` vs `v3` (không mock):**
   - Triển khai các cải tiến `v3` (bao gồm gia cố `GenaiBackend` xử lý JSON fence, retry/backoff và cân nhắc cơ chế fallback giữa `gemini-3.5-flash-lite` và `gemini-4-hydrogen`).
   - Chạy so sánh song song đa luồng trên backend thật (`agy` & `genai`) giữa bản gốc `v2.0.0` (worktree/tag `v2.0.0`) và `v3` với tiêu chí/chấm điểm độc lập, xuất báo cáo đối chiếu định lượng `v2` vs `v3`.
4. **Đóng gói, cài đặt & phát hành `v3`:**
   - Chạy `python -B -m unittest discover -s "d:\Skill Antigravity\tests" -v`, đóng gói lại `d:\Skill Antigravity\dist\skill-creator.skill` và cập nhật plugin toàn cục bằng `powershell -ExecutionPolicy Bypass -File "d:\Skill Antigravity\install.ps1" -Target plugin -Force`.
   - Commit và push bản `v3` (tag `v3.0.0`) lên `origin/main`.
