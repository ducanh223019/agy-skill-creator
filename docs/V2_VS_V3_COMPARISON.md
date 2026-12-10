# Báo cáo Đối chiếu Thực nghiệm `skill-creator`: `v2.0.0` vs `v3.0.0`

- **Repository:** `d:\Skill Antigravity`
- **Mốc đối chứng (`v2.0.0`):** commit `ff868f2` (tag `v2.0.0`, giữ nguyên tại detached worktree trong suốt quá trình đo)
- **Mốc nâng cấp (`v3.0.0`):** commit `9b88337` (nhánh `main`)
- **Ngày hoàn tất đo đạc:** `2026-12-10`
- **Môi trường thực nghiệm:** Windows (`win32`), Python `3.12.2`, `agy` CLI `v1.5.25`, `google-genai` (`gemini-3.5-flash-lite` mặc định + probe `gemini-4-hydrogen`)
- **Bộ chạy tự động:** [`docs/ab_v2_vs_v3_runner.py`](ab_v2_vs_v3_runner.py) (chạy thật 100% không mock)

---

## 1. Tổng quan điều hành (Executive Summary)

Bản nâng cấp **`v3.0.0`** hợp nhất 6 quyết định kỹ thuật từ *Cẩm nang Agent Harness*, hướng dẫn xây dựng Skills 2026 của Anthropic và `agentskills.io` nhằm giải quyết 3 lỗ hổng cốt lõi của `v2.0.0`: **(1) trôi quy tắc khi nén ngữ cảnh**, **(2) thiếu tiêu chí dừng và sửa lỗi có cấu trúc**, và **(3) đánh giá lạc quan quá mức khi chỉ nhìn điểm trung bình thay vì `pass^k` (lượt tệ nhất)**.

| Hạng mục đo đạc | `v2.0.0` (`ff868f2`) | `v3.0.0` (`9b88337`) | Chênh lệch / Nhận xét |
|---|---:|---:|---|
| **Static: `SKILL.md` & Description** | `184` dòng (`15,474` B), `828` ký tự desc | `131` dòng (`12,062` B), `644` ký tự desc | `-28.8%` số dòng, **`-22.2%`** độ dài desc |
| **Static: Self-Audit (`skill_audit.py` v3)** | `98.0` (Grade `S`, `1` warning `AP18`) | **`100.0`** (Grade `S`, `0/18` APs) | `+2.0` điểm (`efficiency: 4 → 5`), hết `AP18` |
| **Static: Unit Tests (`unittest`)** | `24 / 24` OK | **`31 / 31` OK** | `+7` kiểm thử hồi quy mới cho `v3` |
| **Suite 1 (`agy`, 6 runs): Rubric 10 điểm** | `20 / 30` (`66.7%`) | **`30 / 30` (`100.0%`)** | **`+33.3` điểm %** across all 3 cases |
| **Suite 1 (`agy`): Blind Comparator Độc lập** | `0 / 3` thắng (`8.3 / 8.3 / 9.0`) | **`3 / 3` thắng** (`9.0 / 9.7 / 9.3`) | Thắng cả khi đảo vị trí (`Case 2: A=v3`) |
| **Suite 2 (`genai`, 18 runs): Parsed Rubric** | `7.12 / 10` (`sd=0.64`, `8/9` parsed) | **`10.0 / 10` (`sd=0.0`, `7/9` parsed)** | `+2.88` điểm trên các lượt parse hợp lệ |
| **Suite 2 (`genai`): `pass@3` / `pass^3` (`>=8/10`)** | `66.7%` / `0.0%` | **`100.0%` / `33.3%`** | `v3` ổn định hơn nhưng chịu `1` JSON error + `1` `503` |
| **Suite 3 (`agy` Triggers, 10×3 = 30 probes)** | `10 / 10` (`Acc=1.0`, `181.80s`) | **`10 / 10` (`Acc=1.0`, `167.95s`)** | Giữ `100%` độ chính xác, nhanh hơn **`-7.6%`** |
| **Suite 3 (`genai` Triggers, 10×3, paced `4.1s`)** | `8 / 10` (`Recall=0.5333`, `Acc=0.7667`) | **`9 / 10` (`Recall=0.6667`, `Acc=0.8333`)** | **`+13.3` điểm % Recall** (`0` lỗi quota) |
| **Suite 4 (`genai` Resilience `gemini-4-hydrogen`)** | Sập ngay (`503 UNAVAILABLE`) | **Phục hồi OK** (`78.141s`, `{"ok": true}`) | `json_mode` `3/3` (`0.563s–1.0s`) |

---

## 2. Phương pháp luận & Cơ chế chống thiên lệch

Để đảm bảo số liệu khách quan và không tự chấm thiên vị:

1. **Cô lập phiên bản gốc:** Toàn bộ `v2.0.0` được đọc và chạy trực tiếp từ detached worktree tại commit `ff868f2`, không chỉnh sửa bất kỳ byte nào.
2. **Thực thi thật 100% (No Mocks):**
   - **Suite 1 (`agy`):** Gọi song song `agy` CLI thật trên 3 bài toán đại diện: (Case 1) Skill kèm Python script `csv-invoice-validator`, (Case 2) Skill thuần hướng dẫn tiếng Việt `bao-cao-tuan-ky-thuat` có ràng buộc `< 350` từ và bảo mật bí mật, (Case 3) Skill điều phối đa MCP (`postgres-mcp-migrator` với Postgres MCP + GitHub MCP).
   - **Suite 2 (`genai`):** Chạy 3 lần lặp độc lập cho mỗi case × mỗi phiên bản (18 lượt thật) để đo tính nhất quán (`pass@3` vs `pass^3`, độ lệch chuẩn `sd`, lượt tệ nhất `worst_of_3`).
   - **Suite 3 (Triggers):** Bộ 10 câu kiểm thử song ngữ EN/VI (`5` câu dương tính, `5` câu âm tính gần biên), mỗi câu chạy 3 lượt trên cả `agy` và `genai`.
   - **Suite 4 (Resilience):** Thử nghiệm ép lỗi trực tiếp trên model biến động mạnh (`gemini-4-hydrogen`) và `json_mode`.
3. **Chấm điểm độc lập đa tầng:**
   - Chạy song song cả bộ kiểm toán `v2` (`skill_audit.py` 15 APs) lẫn `v3` (`skill_audit.py` 18 APs) cho mọi output.
   - Chấm bằng **Rubric tất định 10 điểm** (`_rubric_evaluate()` trong `docs/ab_v2_vs_v3_runner.py`).
   - **3 Blind Comparator subagent độc lập:** Toàn bộ tên thư mục `v2`/`v3` được ẩn thành `output_a` / `output_b` bằng `random.Random(20261210)` (`Case 1: A=v2, B=v3`; `Case 2: A=v3, B=v2` *(đảo vị trí)*; `Case 3: A=v2, B=v3`). Mỗi Comparator chỉ nhận prompt gốc, `output_a/`, `output_b/` và `expectations`, không biết phiên bản nào là `v2` hay `v3`.

---

## 3. Đối chiếu Tĩnh & Kiến trúc (`v2.0.0` vs `v3.0.0`)

| Tiêu chí tĩnh | `v2.0.0` (`ff868f2`) | `v3.0.0` (`9b88337`) | Thay đổi cụ thể |
|---|---:|---:|---|
| Số dòng `SKILL.md` (toàn tệp / body) | `184` / `163` | `131` / `113` | Gọn hơn `53` dòng (`-28.8%`) nhờ trích chi tiết vào `references/harness_design.md` |
| Dung lượng `SKILL.md` (bytes) | `15,474` B (`14,465` B body) | `12,062` B (`11,243` B body) | Giảm `-22.1%` tải nạp nền khi trigger |
| Độ dài `description` YAML | `828` ký tự | `644` ký tự | Rút xuống ngưỡng `<= 650` ký tự (tối ưu ngân sách 20k dùng chung) |
| `quick_validate.py --strict` | `PASS` (khi chạy bằng validator v2 & v3) | `PASS` (`0` errors, `0` warnings) | `v3` kiểm tra thêm NTFS exact `SKILL.md` casing, cấm `claude`/`anthropic`, quét `< >` toàn bộ YAML, `compatibility <= 500`, `README.md` nội bộ, `< 5,000` từ, link tham chiếu 1 cấp |
| `skill_audit.py` (dưới bộ kiểm `v3`) | `98.0` (Grade `S`, dính `AP18`) | **`100.0`** (Grade `S`, `0` APs) | Thêm `AP16` (Open-Ended Loop), `AP17` (Blind Error), `AP18` (Buried Rule); điểm `efficiency` tăng `4 → 5` |
| Số lượng kiểm thử tự động | `24 / 24` | **`31 / 31`** | Thêm 7 test hồi quy cho `v3` (`harness`, `pass^k`, `confident_failure`, `GenaiBackend` retry/fallback, `init-state`, validator NTFS/XML) |
| Bộ trạng thái bền vững (`workspace.py`) | Chỉ tạo thư mục iteration | Thêm `init-state` (`4+1` files) | Sinh `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md`, `features.json` |

---

## 4. Suite 1 (`agy` Live Authoring, 6 runs) & 3/3 Blind Comparator Độc Lập

### Bảng tổng hợp kết quả từng bài toán

| Case & Skill đích | Phiên bản (Blind Slot) | Rubric (10đ) | `v2` / `v3` Audit | Blind Score (Content / Structure) | Expectations | Blind Winner | Thời gian / Tool Calls / Tokens |
|---|---|---:|---|---|---|---|---|
| **Case 1:** `csv-invoice-validator` *(có Python CLI)* | `v2` (`A`) | `7 / 10` | `97.0 (S)` / `97.0 (S)` | `8.3` (`4.3` / `4.0`) | `3 / 4` (`75%`) | — | `239.10s` / `34` calls / `97,360` tok |
| **Case 1:** `csv-invoice-validator` *(có Python CLI)* | `v3` (`B`) | **`10 / 10`** | `97.0 (S)` / `97.0 (S)` | **`9.0`** (`4.3` / `4.7`) | **`4 / 4` (`100%`)** | **`v3` (`B`)** | `239.50s` / **`25` calls (`-26.5%`)** / `95,423` tok |
| **Case 2:** `bao-cao-tuan-ky-thuat` *(tiếng Việt, <350 từ)* | `v2` (`B`) | `6 / 10` | `97.0 (S)` / `97.0 (S)` + `AP18` | `8.3` (`4.3` / `4.0`) | `3 / 4` (`75%`) | — | `160.73s` / `24` calls / `92,094` tok |
| **Case 2:** `bao-cao-tuan-ky-thuat` *(tiếng Việt, <350 từ)* | `v3` (`A`) | **`10 / 10`** | `94.0 (A, AP01)` / `94.0 (A, AP01)` | **`9.7`** (`4.7` / `5.0`) | `3 / 4` (`75%`) | **`v3` (`A`)** | `171.00s` / `23` calls / **`83,237` tok (`-9.6%`)** |
| **Case 3:** `postgres-mcp-migrator` *(Postgres + GitHub MCP)* | `v2` (`A`) | `7 / 10` | `97.0 (S)` / `97.0 (S)` | `9.0` (`4.3` / `4.7`) | `2 / 4` (`50%`) | — | `221.54s` / `30` calls / `96,608` tok |
| **Case 3:** `postgres-mcp-migrator` *(Postgres + GitHub MCP)* | `v3` (`B`) | **`10 / 10`** | `97.0 (S)` / `97.0 (S)` | **`9.3`** (`5.0` / `4.3`) | **`4 / 4` (`100%`)** | **`v3` (`B`)** | `223.01s` / `32` calls / `100,047` tok |

### Phân tích sự khác biệt cấu trúc
Trong cả 3 bài toán trên `agy` thật, `v2` trượt hệ thống ở 3–4 tiêu chí thiết kế Agent Harness mà `v3` đạt `100%`:
1. **`4_front_loaded_invariants` (trượt 3/3 ở `v2`):** `v2` đẩy toàn bộ ràng buộc xuống cuối `SKILL.md` (ví dụ dòng 97–107 ở Case 1, dòng 159–172 ở Case 2, dòng 184–198 ở Case 3), khiến skill dễ bị trôi quy tắc khi hội thoại dài/nén ngữ cảnh. `v3` ghim ngay `## Critical Invariants (Pinned)` ở 30 dòng đầu.
2. **`5_explicit_done_condition` (trượt 3/3 ở `v2`):** `v2` chỉ nêu mục tiêu tổng quát, thiếu điều kiện dừng xác minh được; `v3` đặt ngay `## Done Condition` 1 câu rõ ràng trước khi vào các bước thực thi.
3. **`8_troubleshooting_and_mcp_isolation` (trượt 3/3 ở `v2`):** `v2` thiếu mục `## Troubleshooting` chuyên biệt (Case 1, Case 2) hoặc chưa có bước cô lập lỗi MCP bằng lệnh đọc trực tiếp (Case 3).
4. **`9_structured_error_or_cli_exec` (trượt ở Case 2 `v2`):** `v3` đưa vào quy tắc chống bịa/báo lỗi rõ ràng và dùng assertion tất định `max_words: 350` trong `evals/evals.json`, trong khi Case 2 của `v2` chỉ dùng chuỗi văn xuôi khó kiểm chứng tự động.

---

## 5. Trích đoạn đối chiếu cụ thể (`v2` vs `v3` Generated Outputs)

### 5.1 Case 1 (`csv-invoice-validator`): Ghim quy tắc đầu tệp & Lỗi JSON có cấu trúc
- **`v2` (`SKILL.md` dòng 16–24 & `scripts/validate_invoices.py` dòng 521–526):** Không có `Critical Invariants` hay `Done Condition` ở đầu file (`# Goal` nhảy thẳng vào `# Instructions`, đẩy `# Constraints` xuống dòng 97–107). Khi gặp lỗi nghiêm trọng ở exit code `2`, script chỉ in văn bản thuần lên `stderr`:
  ```python
  if not csv_path.exists():
      print(f"Error: Input file not found: {csv_path}", file=sys.stderr)
      return 2
  ```
- **`v3` (`SKILL.md` dòng 23–34 & `scripts/validate_invoices.py` dòng 73–92):** Ghim ngay `## Critical Invariants (Pinned)` và `## Done Condition` sau `# Goal`, bổ sung mục `## Troubleshooting` (dòng 118–124), và script phát JSON lỗi có cấu trúc chuẩn Agent Harness (`error_code`, `field`, `expected`, `next_step`) lên `stderr`:
  ```python
  def emit_error(error_code: str, field: str, expected: str, next_step: str, ...) -> int:
      payload = {"ok": False, "error_code": error_code, "field": field,
                 "expected": expected, "next_step": next_step}
      print(json.dumps(payload, indent=2, ensure_ascii=False), file=sys.stderr)
      return exit_code
  ```

### 5.2 Case 2 (`bao-cao-tuan-ky-thuat`): Rào chắn đầu trang, không placeholder thô & Eval tất định
- **`v2` (`SKILL.md` dòng 108 & `evals/evals.json` dòng 35):** Quy tắc chống bịa số liệu nằm ở Step 2.3 (dòng 52) và Constraints cuối tệp (dòng 166). Example 2 để lọt placeholder thô `**Báo cáo tiến độ tuần ([Cần bổ sung khoảng ngày])**` ngay trong đầu ra mẫu, và `evals/evals.json` dùng câu văn xuôi (`"Tổng số từ phần báo cáo dưới 350 từ..."`) thay vì assertion máy đọc được.
- **`v3` (`SKILL.md` dòng 20–31 & `evals/evals.json` dòng 11–16):** Ghim 4 bất biến ngay dòng 20–26 (`Zero Fabrication`, `Zero Secret Leakage` che bằng `[REDACTED_SECRET]`, `4 mục < 350 từ`, `Untrusted Input`), kiểm tra điều kiện dừng không còn dấu giữ chỗ thô (`[TBD]`), và dùng assertion tất định mới của `v3`:
  ```json
  { "text": "Tổng số từ báo cáo dưới 350 từ", "type": "max_words", "target": "response", "value": 350 }
  ```

### 5.3 Case 3 (`postgres-mcp-migrator`): Cô lập lỗi MCP trước khi đổ lỗi SQL
- **`v2`:** Phân luồng staging/prod tốt và có `references/troubleshooting.md` phong phú, nhưng thiếu `Critical Invariants`, thiếu `Done Condition`, Stage 3 chỉ hỏi xác nhận cho lệnh tier `Confirm` thay vì mọi DDL trên staging, và hoàn toàn không có cơ chế kiểm tra cô lập MCP.
- **`v3` (`SKILL.md` dòng 29, 178–190):** Bổ sung ngay vào Invariant #4, Example 3 và Troubleshooting bước **MCP Isolation Probe** (`SELECT 1;`, `SELECT current_database(), current_user, version();` trên Postgres MCP hoặc `get_pull_request` trên GitHub MCP) để tách bạch lỗi kết nối/xác thực MCP khỏi lỗi câu lệnh SQL.

---

## 6. Suite 2 (`genai` Live 3× Consistency, 18 runs: `pass@3` vs `pass^3`)

Mỗi case được chạy 3 lượt độc lập trên `GenaiBackend` (`gemini-3.5-flash-lite`, `4` workers, tổng 18 lượt thật; riêng `v3` bật `json_mode=True`). Ngưỡng đạt mỗi lượt được đặt ở mức **`rubric >= 8 / 10`**.

| Case | `v2` (3 lượt: r1, r2, r3) | `v2` `pass@3` / `pass^3` / `worst` | `v3` (3 lượt: r1, r2, r3) | `v3` `pass@3` / `pass^3` / `worst` |
|---|---|---|---|---|
| **Case 1 (`csv-invoice-validator`)** | `7, 8, 6` | `PASS` / `FAIL` / `6` | `10, 10, 0` *(r3 lỗi escape JSON)* | `PASS` / `FAIL` / `0` |
| **Case 2 (`bao-cao-tuan-ky-thuat`)** | `7, 7, 7` | `FAIL` / `FAIL` / `7` | **`10, 10, 10`** | **`PASS` / `PASS` / `10`** |
| **Case 3 (`postgres-mcp-migrator`)** | `8, 7, 0` *(r3 lỗi JSON)* | `PASS` / `FAIL` / `0` | `10, 0, 10` *(r2 lỗi `503` burst)* | `PASS` / `FAIL` / `0` |

### Tổng hợp toàn bộ 9 lượt (`all-9`) vs lượt parse hợp lệ (`parsed-only`)

| Chỉ số tổng hợp (Suite 2) | `v2` | `v3` | Ghi chú trung thực |
|---|---:|---:|---|
| **Số lượt parse JSON thành công** | `8 / 9` (`88.9%`) | `7 / 9` (`77.8%`) | `v2` hỏng 1 lượt (Case 3 r3 JSON); `v3` hỏng 2 lượt (Case 1 r3 JSON escaping; Case 3 r2 `503 UNAVAILABLE` sau khi hết retry) |
| **Rubric trung bình — `parsed-only`** | `7.12 / 10` (`sd=0.64`) | **`10.0 / 10` (`sd=0.0`)** | Khi sinh JSON hợp lệ, **`v3` đạt tuyệt đối 10/10 ở 7/7 lượt** |
| **Rubric trung bình — `all-9` (tính cả 0đ)** | `6.33 / 10` (`sd=2.45`) | **`7.78 / 10` (`sd=4.41`)** | Độ lệch chuẩn `v3` lớn vì 2 lượt hỏng bị `0` điểm |
| **`v3` Audit Score — `parsed-only`** | `91.62` (`sd=3.62`) | **`94.57` (`sd=2.64`)** | `v2` thường dính `AP03` + `AP16`; `v3` giảm mạnh `AP16` |
| **`pass@3` (`>= 8/10`)** | `2 / 3` (`66.7%`) | **`3 / 3` (`100.0%`)** | `v3` giải quyết dứt điểm Case 2 mà `v2` trượt cả 3 lượt |
| **`pass^3` (`>= 8/10` mọi lượt)** | `0 / 3` (`0.0%`) | **`1 / 3` (`33.3%`)** | Chứng minh tầm quan trọng của `pass^k`: `pass@3` che mất lỗi runtime/JSON hiếm gặp |
| **Thời gian TB / lượt (`all-9`)** | `9.11s` (`sd=9.81`) | `22.58s` (`sd=15.91`) | `v3` chậm hơn chủ yếu do retry `503` và đầu ra đầy đủ hơn |
| **Tokens TB / lượt (các lượt có usage)** | `8,698.78` (`sd=1,382.04`) | `11,093.88` (`sd=2,031.84`) | Prompt hệ thống `v3` nạp thêm `references/harness_design.md` (`+27.5%` tokens) |

---

## 7. Suite 3: Độ chính xác Trigger Song ngữ EN/VI (`agy` & `genai`)

Kiểm thử trên `BILINGUAL_TRIGGER_SET` gồm **10 câu** (`5` câu nên kích hoạt EN/VI có cả truy vấn nâng cấp harness & `pass^3`, `5` câu biên không nên kích hoạt như cài plugin Marketplace, sửa bug Python, git commit, CSS, SQL `SELECT`), mỗi câu **3 lượt** (`30` probes/phiên bản).

| Backend | Phiên bản | Độ dài `description` | Câu đạt | `TP` / `FP` / `TN` / `FN` | Precision | Recall | Accuracy | Thời gian |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`agy`** (`v1.5.25`, 4 workers) | `v2` | `828` ký tự | `10 / 10` | `15 / 0 / 15 / 0` | `1.000` | `1.000` | `1.000` | `181.797s` |
| **`agy`** (`v1.5.25`, 4 workers) | `v3` | **`644` ký tự (`-22.2%`)** | **`10 / 10`** | `15 / 0 / 15 / 0` | `1.000` | `1.000` | `1.000` | **`167.953s` (`-7.6%`)** |
| **`genai`** (`gemini-3.5-flash-lite`, paced `4.1s`, `0` probe errors) | `v2` | `828` ký tự | `8 / 10` | `8 / 0 / 15 / 7` | `1.000` | `0.5333` | `0.7667` | `119.875s` |
| **`genai`** (`gemini-3.5-flash-lite`, paced `4.1s`, `0` probe errors) | `v3` | **`644` ký tự (`-22.2%`)** | **`9 / 10`** | **`10 / 0 / 15 / 5`** | `1.000` | **`0.6667`** | **`0.8333`** | `122.969s` |

- **Điểm cải thiện cụ thể trên `genai`:** Câu *"Upgrade our invoice-parser skill with Agent Harness invariants and pass^3 evals"* chuyển từ **`0/3` (FAIL)** ở `v2` lên **`2/3` (PASS)** ở `v3`, trong khi không phát sinh bất kỳ dương tính giả nào (`FP = 0`).
- **Điểm hạn chế thực tế trên `genai`:** Câu *"Audit my existing weekly-report skill for anti-patterns and security risks"* đạt `3/3` trên `agy` cho cả 2 phiên bản nhưng vẫn `0/3` trên `gemini-3.5-flash-lite` ở cả `v2` và `v3` (do mô hình nhẹ ưu tiên tự trả lời hoặc chưa gọi `read_skill` khi thiếu từ khóa tạo mới).
- **Phát hiện vận hành Free Tier khi chạy Suite 3 `genai`:** Trong lần chạy thử không điều tiết với `num_workers=4` mặc định (`1s/request` ≈ `240 RPM`), luồng gọi đồng thời đã vượt trần RPM Free Tier của `gemini-3.5-flash-lite`, khiến `GenaiBackend` tự động rơi sang model dự phòng (`gemini-3.6-flash`/`3.7-flash`, định mức chung với `gemini-3.8-flash` giới hạn `20` requests/ngày) và sinh `23` cảnh báo `429`/`504`. Khi ghim `gemini-3.5-flash-lite` với nhịp giãn cách `4.1s` (`num_workers=2`), toàn bộ `60` probes chạy sạch với **`0` lỗi**. Người dùng Free Tier chạy `run_eval.py --backend genai` nên dùng `--num-workers 2` hoặc `SKILL_CREATOR_GENAI_FALLBACK_MODELS=gemini-3.5-flash-lite`.

---

## 8. Suite 4: Độ bền `GenaiBackend` & `json_mode`

| Thử nghiệm | `v2` (`ff868f2`) | `v3` (`9b88337`) |
|---|---|---|
| **Gọi `gemini-4-hydrogen` lúc cao điểm** | **Thất bại ngay:** `ServerError: 503 UNAVAILABLE` (`ok: false`) | **Phục hồi thành công:** backoff retry + `json_mode=True` trả về `{"ok": true}` sau `78.141s` (`model_used: "gemini-4-hydrogen"`) |
| **`json_mode` + `extract_json_object()` trên `gemini-3.5-flash-lite` (3 lượt)** | Không có `json_mode` & không tự bóc code fence trong `utils.py` | **`3 / 3` (`100%`)** parse chuẩn (`1.0s`, `0.563s`, `0.797s`) |

---

## 9. Đánh đổi, Hạn chế & Khuyết điểm ghi nhận (Honest Trade-offs & Known Defects)

Để tránh thiên vị xác nhận (confirmation bias), các nhược điểm thực tế do Blind Comparator và bộ benchmark phát hiện được ghi nhận đầy đủ:

1. **Khuyết điểm ở các skill do `v3` sinh ra trong Suite 1 (`agy`):**
   - **Case 1 (`csv-invoice-validator`):** Ví dụ 2 trong `SKILL.md` ghi tên mã lỗi `INVALID_DATE_FORMAT` và `INVALID_AMOUNT`, trong khi `scripts/validate_invoices.py` thực tế phát `INVALID_CALENDAR_DATE` và `NON_POSITIVE_AMOUNT` (lệch đồng bộ tài liệu-code). Ngoài ra `--dry-run` mới kiểm tra header/số dòng chứ chưa validate nội dung dòng như bản `v2`, và vẫn gắn `output_written` sau khi ghi JSON.
   - **Case 2 (`bao-cao-tuan-ky-thuat`):** Tuy thắng Blind Comparator (`9.7` vs `8.3`), file `SKILL.md` của `v3` bị `skill_audit.py` gắn `AP01` (`94.0` Grade `A`, so với `97.0` Grade `S` có `AP18` của `v2`) và thiếu cụm từ kích hoạt tiếng Anh tường minh trong `description`.
   - **Case 3 (`postgres-mcp-migrator`):** Agent sinh bản `v3` để sót một tệp nháp trùng lặp là `references/rollback_guide.md.tmp` (73 dòng, bản sao của `dangerous_patterns.md`) và thiếu mục `Reference Map` cuối `SKILL.md` cùng bảng `SQLSTATE` chi tiết như `v2`.
2. **Chi phí Token & Độ trễ trên `GenaiBackend` (Suite 2):**
   - Việc nạp thêm `references/harness_design.md` vào ngữ cảnh làm mức tiêu thụ token trung bình trên `genai` tăng **`+27.5%`** (`11,094` vs `8,699` tokens/lượt) và thời gian chạy tăng (`22.58s` vs `9.11s`). Tuy nhiên trên `agy` CLI thực tế (Suite 1), thời gian gần như tương đương (`239.5s` vs `239.1s`, `171.0s` vs `160.7s`, `223.0s` vs `221.5s`) và Case 1 còn giảm số tool call (`25` vs `34`).
3. **JSON Escaping khi sinh code Python dài qua `json_mode` (Suite 2):**
   - Khi yêu cầu model nhẹ `gemini-3.5-flash-lite` nhồi cả `SKILL.md` lẫn toàn bộ `validate_invoices.py` (~580 dòng) vào một JSON payload duy nhất, `v3` vẫn gặp `1/9` lỗi escape JSON (Case 1 r3) và `v2` cũng gặp `1/9` lỗi ở Case 3 r3. Trên thực tế dùng `agy` ghi trực tiếp ra tệp (Suite 1), lỗi này không xảy ra (`6/6` sạch).
4. **Giới hạn Free Tier Gemini API khi fan-out nhanh (Suite 3):**
   - `run_eval.py` mặc định `num_workers=4` dễ kích hoạt giới hạn RPM/RPD Free Tier khi mỗi probe chỉ mất ~1s; cần điều tiết tốc độ hoặc chạy trên `agy` CLI để đạt `100%` độ ổn định.

---

## 10. Kết luận & Khuyến nghị phát hành `v3.0.0`

- **Kết luận:** `v3.0.0` vượt trội rõ rệt về chất lượng thiết kế Agent Harness (**`30/30` vs `20/30`** rubric; **`3/3`** Blind Comparator thắng; **`10.0/10`** trên các lượt `genai` parse hợp lệ; `pass@3` **`100%` vs `66.7%`**), giữ nguyên **`100%`** độ chính xác trigger trên `agy` trong khi rút gọn description **`-22.2%`** và tăng Recall trên `genai` thêm **`+13.3` điểm %**, đồng thời khắc phục lỗi sập tức thì trên `gemini-4-hydrogen`.
- **Khuyến nghị phát hành:** Phát hành chính thức **`v3.0.0`** (đóng gói `dist/skill-creator.skill`, cập nhật plugin toàn cục và gắn tag `v3.0.0`), đồng thời giữ làm mục tiêu cải tiến cho phiên bản kế tiếp: (a) bổ sung nhắc nhở kiểm tra khớp mã lỗi giữa `SKILL.md` và `scripts/` trong `phase4_evaluate.md`, và (b) hỗ trợ tuỳ chọn `--pace-seconds` hoặc rate limiter nhẹ trong `GenaiBackend` cho người dùng Free Tier.
