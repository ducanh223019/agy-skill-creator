# Quy Trình Toàn Diện Tạo & Tối Ưu Skill (Phase 0–7)

> Chuyển thể từ [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0) và Skill Creator Ultra v1.1.0 (MIT).

Tài liệu này tóm tắt toàn bộ quy trình **8 giai đoạn (Phase 0–7)** cho Antigravity trên Windows/PowerShell. Lưu ý quan trọng: Antigravity **HỖ TRỢ ĐẦY ĐỦ subagent qua `invoke_subagent`** (khắc phục hoàn toàn hiểu lầm ở tài liệu cũ rằng phải tự chấm inline), đồng thời có bộ script CLI chạy qua `agy` hoặc `google-genai`.

Mọi lệnh PowerShell dưới đây chạy được từ bất kỳ thư mục nào (luôn đặt `$env:PYTHONUTF8 = "1"` để tiếng Việt có dấu không bị lỗi codepage):

```powershell
$env:PYTHONUTF8 = "1"
```

---

## Phase 0: Phân Loại & Kiểm Tra Môi Trường (`phases/phase0_triage.md`)

1. Xác định điểm xuất phát của user: **Quick Mode** (đủ 3/4 yếu tố), **Standard / Full Interview**, **System Mode** (>= 3 bước tách rời), hoặc **Improve Mode** (sửa skill có sẵn).
2. Kiểm tra backend khi cần chạy eval tự động:
   ```powershell
   python "<skill-creator>\scripts\check_env.py"
   ```
3. Ước lượng độ phức tạp:
   ```powershell
   python "<skill-creator>\scripts\complexity_score.py" --steps 5 --rules 3 --branches 2 --scripts
   ```
   - `1–5` (`simple`): chỉ `SKILL.md`
   - `6–12` (`medium`): `+ examples\`
   - `13–20` (`complex`): `+ references\ + examples\`
   - `21+` (`very_complex`): `+ scripts\ + references\ + examples\`

---

## Phase 1: Phỏng Vấn & Xác Nhận (`vi/phong_van.md`)

1. Nếu quy trình vừa diễn ra ngay trong phiên chat → trích xuất trước từ lịch sử rồi hỏi bổ sung phần thiếu.
2. Nếu chưa rõ → hỏi theo 6 nhóm (`Trigger`, `Steps`, `I/O`, `Rules`, `Edge Cases`, `Tools`), tối đa **12 câu**.
3. Chốt bằng **Mẫu tổng kết** và đợi user confirm trước khi tạo file.

---

## Phase 2: Thiết Kế Kiến Trúc (`phases/phase2_design.md`)

1. Kiểm tra tính **Atomic** (1 skill = 1 việc; tên hoặc mục tiêu có "và" giữa 2 việc độc lập → tách skill).
2. Chọn tên `kebab-case` `<= 64` ký tự, khớp tên thư mục.
3. Chạy cây quyết định 6 pattern (`references/blueprints.md`) để chọn blueprint cho `scaffold_skill.py`.
4. Chốt nơi lưu:
   - **Workspace**: `<workspace>\.agents\skills\<ten-skill>\`
   - **Global**: `%USERPROFILE%\.gemini\config\skills\<ten-skill>\`

---

## Phase 3: Viết Skill & Kiểm Tra Tĩnh (`phases/phase3_write.md`)

1. Tạo khung thư mục chuẩn (thêm `--with-harness-state` nếu cần bộ 4+1 tệp trạng thái `SPEC/PLAN/PROGRESS/DECISIONS/features.json`):
   ```powershell
   python "<skill-creator>\scripts\scaffold_skill.py" "<ten-skill>" --blueprint basic --scope workspace --description "Mô tả ngắn..."
   ```
2. Viết `SKILL.md` tuân thủ giới hạn Antigravity & Agent Harness:
   - Đặt `SKILL.md` đúng chữ hoa/thường, không đặt `README.md` trong thư mục skill, không dùng `< >` hay tên dự trữ `claude`/`anthropic` trong frontmatter.
   - Frontmatter: `name` (`<= 64` ký tự), `description` (`<= 1024` ký tự, khuyến nghị `<= 640` ký tự, rõ khi nào dùng + câu từ chối `"Don't use for ..."` để tiết kiệm ngân sách **20.000 tokens**).
   - Thân file: **< 500 dòng**, **< 5.000 từ** và **< 24.000 bytes**; mọi file trong `references\` **< 400 dòng** / **< 40 KB** và sâu tối đa 1 cấp.
   - Đủ phần cốt lõi & harness: `# Goal`, `## Critical Invariants (Pinned)` (ghim ở 60 dòng đầu), `## Done Condition` (1 câu kiểm chứng được), `# Instructions`, `# Examples` (>= 2 ví dụ thật), `## Troubleshooting` (kèm tách lỗi MCP nếu có MCP), `# Constraints`.
3. Soạn 2–4 test prompt ban đầu vào `evals\evals.json` (có **>= 1 ca adversarial/bảo mật**).
4. Kiểm tra tự động (18 anti-patterns AP01–AP18, 5 kiểm tra bảo mật SEC1–SEC5, và điểm 7D):
   ```powershell
   python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>" --strict
   python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B
   ```

---

## Phase 4: Đánh Giá & Đo Benchmark (`phases/phase4_evaluate.md`)

Tạo workspace đánh giá nằm cạnh thư mục skill (`<ten-skill>-workspace\`):

```powershell
python "<skill-creator>\scripts\workspace.py" new-iteration "<workspace>" --evals "<skill-dir>\evals\evals.json"
```
*(Nếu cải thiện skill cũ, thêm `--snapshot "<skill-dir>"` để tạo baseline `old_skill`.)*

Thực hiện liên hoàn 5 bước:
1. **Chạy song song tất cả `with_skill` + baseline** trong cùng 1 lượt bằng `invoke_subagent` (nên bắt đầu từ **1 tác vụ khó** trước khi mở rộng; chạy headless nhiều lượt bằng `run_benchmark.py --runs 3` để đo `pass^3` worst-of-3):
   ```powershell
   python "<skill-creator>\scripts\run_benchmark.py" --skill-path "<skill-dir>" --evals "<skill-dir>\evals\evals.json" --iteration-dir "<workspace>\iteration-1" --baseline without_skill --runs 1 --backend auto --workers 4
   ```
2. **Soạn assertions** chi tiết trong lúc subagent đang chạy; kiểm tra khớp mã lỗi (`error_code`), mã thoát và cờ CLI giữa `SKILL.md` (`# Examples`, `## Troubleshooting`) với kết quả chạy thật của `scripts/`; cập nhật `evals\evals.json` và `eval_metadata.json`.
3. **Ghi ngay `timing.json`** (`total_tokens`, `duration_ms`, `source: "subagent"`) ngay khi mỗi subagent trả kết quả.
4. **Chấm điểm, tổng hợp & mở trình xem**:
   - Chấm từng run bằng `invoke_subagent` theo `agents/grader.md` (giữ đúng khóa `text`, `passed`, `evidence`; chấm **7D** + **5 kiểm tra bảo mật**), hoặc chạy (nếu bỏ qua `--llm-judge`, các assertion ngữ nghĩa sẽ fail-closed để tránh pass giả):
     ```powershell
     python "<skill-creator>\scripts\grade_runs.py" "<workspace>\iteration-1" --llm-judge --backend auto
     ```
   - Tổng hợp số liệu, `pass@k` vs `pass^k`, `confident_failure_runs` & Radar 7D:
     ```powershell
     python "<skill-creator>\scripts\aggregate_benchmark.py" "<workspace>\iteration-1" --skill-name "<ten-skill>" --skill-path "<skill-dir>"
     ```
   - Phân tích mẫu ẩn theo `agents/analyzer.md`.
   - Mở viewer **trước khi tự sửa skill** (chạy nền trên Windows hoặc dùng `--static` nếu không có giao diện trình duyệt):
     ```powershell
     python "<skill-creator>\eval-viewer\generate_review.py" "<workspace>\iteration-1" --skill-name "<ten-skill>" --benchmark "<workspace>\iteration-1\benchmark.json" --port 3117
     ```
5. **Đọc `feedback.json`** sau khi user bấm *Submit All Reviews*, rồi tắt tiến trình viewer đang chạy nền.

---

## Phase 5: Cải Thiện Lặp & So Sánh Mù (`phases/phase5_iterate.md`)

1. Áp dụng 4 nguyên tắc sửa: **Tổng quát hóa** (không overfit 1 test case), **Giữ gọn** (đọc `transcript.md` để cắt bước thừa), **Giải thích lý do**, và **Đóng gói script** nếu agent cứ tự viết lại cùng một đoạn code.
2. Tạo vòng lặp mới (`workspace.py new-iteration`), chạy lại toàn bộ `with_skill` + baseline, rồi mở viewer kèm `--previous-workspace "<workspace>\iteration-<N-1>"`.
3. Nếu cần đối chiếu khách quan giữa hai phiên bản, dùng **Blind Comparison** (`agents/comparator.md` + `agents/analyzer.md`).
4. Cập nhật phiên bản sau mỗi vòng cải thiện:
   ```powershell
   python "<skill-creator>\scripts\changelog.py" "<skill-dir>" --bump minor --type Changed --message "Cải thiện xử lý ngoại lệ và nâng tỷ lệ đạt từ 67% lên 92%"
   ```

---

## Phase 6: Tối Ưu Mô Tả Kích Hoạt (`phases/phase6_optimize_description.md`)

1. Soạn 20 câu test kích hoạt (`8–10` nên kích hoạt + `8–10` câu dễ nhầm không nên kích hoạt) theo `templates/trigger_evals.template.json`.
2. Cho user duyệt trên trình duyệt rồi nhập lại file vừa tải về:
   ```powershell
   $html = Join-Path $env:TEMP "eval_review_<ten-skill>.html"
   python "<skill-creator>\scripts\generate_eval_review.py" --eval-set "<workspace>\trigger_evals.json" --skill-path "<skill-dir>" -o $html
   Start-Process $html
   # Sau khi user bấm Export Eval Set:
   python "<skill-creator>\scripts\generate_eval_review.py" --import-download --dest "<workspace>\trigger_evals.json"
   ```
3. Lấy slug model hiện tại bằng `agy models` rồi chạy vòng tối ưu (chia 60/40 train/test, 3 lượt/câu, tối đa 5 vòng):
   ```powershell
   python "<skill-creator>\scripts\run_loop.py" --eval-set "<workspace>\trigger_evals.json" --skill-path "<skill-dir>" --max-iterations 5 --runs-per-query 3 --holdout 0.4 --backend auto --model "<model-slug>" --results-dir "<workspace>\desc-opt" --report auto --apply
   ```

---

## Phase 7: Đóng Gói, Cài Đặt & Xuất Đa Nền Tảng (`phases/phase7_package_export.md`)

```powershell
# 1. Kiểm tra lại lần cuối sau chỉnh sửa cuối cùng
python "<skill-creator>\scripts\quick_validate.py" "<skill-dir>"
python "<skill-creator>\scripts\skill_audit.py" "<skill-dir>" --fail-under B

# 2. Đóng gói file .skill (zip)
python "<skill-creator>\scripts\package_skill.py" "<skill-dir>" --output-dir ".\dist"

# 3. Xuất sang nền tảng khác (nếu cần)
python "<skill-creator>\scripts\skill_export.py" "<skill-dir>" --platform all --output ".\exports"

# 4. Cài dạng plugin nếu đã đóng gói plugin.json
agy plugin validate "<plugin-dir>"
agy plugin install "<plugin-dir>"
```
