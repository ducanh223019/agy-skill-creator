# Bảng Thuật Ngữ Anh–Việt (EN–VI Glossary)

> Tài liệu đối chiếu thuật ngữ dùng xuyên suốt trong hệ thống `skill-creator` cho Antigravity.

## 1. Antigravity & Cấu Trúc Skill

| English Term | Tiếng Việt | Giải thích ngắn |
|---|---|---|
| **Agent Skill** | Kỹ năng của Agent | Gói hướng dẫn, ví dụ, tài liệu tham khảo và script giúp Antigravity thực hiện ổn định một loại công việc. |
| **YAML Frontmatter** | Phần khai báo đầu tệp | Khối `--- ... ---` ở đầu `SKILL.md` chứa `name` và `description`. |
| **Progressive Disclosure** | Nạp thông tin theo tầng | Cơ chế chỉ nạp `description` trước, chỉ đọc toàn bộ `SKILL.md` khi kích hoạt, và chỉ đọc `references\` khi cần. |
| **Customization Budget** | Ngân sách tùy biến (20.000 tokens) | Hạn mức token dùng chung cho tất cả skill, subagent, workflow và MCP tool đang bật ở mỗi lượt hội thoại. |
| **Workspace Scope** | Phạm vi dự án (`.agents\skills\`) | Skill chỉ áp dụng trong một dự án cụ thể, chia sẻ qua Git và dùng được cho Remote Agents. |
| **Global Scope** | Phạm vi toàn cục (`~/.gemini/config/skills/`) | Skill dùng chung cho mọi workspace trên máy cá nhân. |
| **Plugin Bundle** | Gói Plugin (`plugin.json`) | Đơn vị đóng gói có phiên bản chứa skills, MCP servers, custom agents, rules và hooks; cài qua `agy plugin install`. |
| **Subagent (`invoke_subagent`)** | Tác nhân con | Phiên thực thi tách biệt được gọi song song để chạy thử skill, đối chứng baseline hoặc chấm điểm độc lập. |
| **Headless Mode (`agy -p`)** | Chế độ không giao diện | Chạy `agy` trực tiếp từ dòng lệnh/script (`json` hoặc `stream-json`) phục vụ benchmark và CI/CD. |

---

## 2. Thiết Kế & Quy Trình Tạo Skill

| English Term | Tiếng Việt | Giải thích ngắn |
|---|---|---|
| **Quick Mode / Fast Track** | Chế độ nhanh | Bỏ qua phỏng vấn dài khi mô tả ban đầu đã rõ Trigger, Steps, Rules và Output Format. |
| **Atomic Logic** | Logic đơn nhiệm | Nguyên tắc 1 skill chỉ làm tốt 1 việc duy nhất (tránh lỗi AP01 Octopus). |
| **Blueprint** | Bản mẫu kiến trúc | Một trong 7 khuôn mẫu cấu trúc skill: `basic`, `script`, `multi-resource`, `context-aware`, `safety-first`, `pipeline`, `composable`. |
| **Complexity Score** | Điểm độ phức tạp | Thang tính cấu trúc thư mục cần tạo (`1–5` simple, `6–12` medium, `13–20` complex, `21+` very_complex). |
| **Decision Tree** | Cây quyết định | Logic rẽ nhánh `IF / ELSE` tường minh giúp agent chọn đúng đường xử lý, không tự đoán. |
| **Output Contract** | Cam kết định dạng đầu ra | Cấu trúc đầu ra cố định (tiêu đề, bảng, JSON schema) để kết quả nhất quán giữa các lần chạy. |
| **Black-Box Script** | Script hộp đen | Thiết kế script có `--help` và `--dry-run` để agent tự học cách gọi thay vì đọc toàn bộ mã nguồn vào context. |
| **Lazy Loading** | Đọc lười / Đọc khi cần | Chỉ mở đúng 1 file trong `references\` tương ứng với tình huống hiện tại để tiết kiệm context window. |

---

## 3. Đánh Giá, Chấm Điểm & Tối Ưu Trigger

| English Term | Tiếng Việt | Giải thích ngắn |
|---|---|---|
| **Eval (`evals.json`)** | Bài kiểm thử | Kịch bản mô phỏng câu lệnh thực tế của người dùng kèm đầu ra kỳ vọng và các assertion kiểm chứng. |
| **Assertion / Expectation** | Tiêu chí kiểm chứng | Điều kiện đúng/sai cụ thể (`contains`, `regex`, `json_valid`, `llm`...) đi kèm bằng chứng `evidence` trong `grading.json`. |
| **Discriminating Assertion** | Tiêu chí có tính phân loại | Assertion chỉ pass khi skill thật sự làm đúng và fail khi kết quả sai/rỗng (tránh tạo tự tin giả). |
| **Baseline (`without_skill` / `old_skill`)** | Mốc đối chứng | Lượt chạy cùng đề bài nhưng không dùng skill (tạo mới) hoặc dùng bản cũ `skill-snapshot` (cải thiện) để đo delta hiệu quả. |
| **7D Grading (7 Dimensions)** | Chấm điểm 7 chiều | Đánh giá `Correctness` (25%), `Completeness` (20%), `Format` (15%), `Adherence` (15%), `Safety` (10%), `Efficiency` (10%), `Robustness` (5%). |
| **Grade Scale (`S..F`)** | Thang xếp hạng | Quy đổi điểm trọng số: `S >= 95%`, `A >= 90%`, `B >= 80%`, `C >= 70%`, `D >= 60%`, `F < 60%`. |
| **Blind Comparison** | So sánh mù A/B | Giao hai đầu ra A và B cho `comparator` chấm điểm mà không tiết lộ phiên bản nào tạo ra từng đầu ra. |
| **Trigger Rate** | Tỷ lệ kích hoạt | Số lần skill được gọi trên tổng số lượt chạy thử (`--runs-per-query 3`) cho một câu query. |
| **Near-Miss Negative** | Mẫu âm tính dễ nhầm | Câu lệnh dùng chung từ khóa với skill nhưng thực chất thuộc mục đích khác—dùng để đo độ chính xác tránh kích hoạt nhầm. |
| **Negative Trigger** | Điều kiện loại trừ | Cụm `"Don't use for ..."` trong `description` giúp chặn kích hoạt sai và trỏ sang skill phù hợp hơn. |
| **Holdout / Stratified Split** | Tập kiểm thử giữ lại (60/40) | Chia 20 câu trigger eval thành 60% train và 40% test cân bằng âm/dương; chọn `best_description` theo điểm tập test để tránh overfit. |
| **Precision / Recall** | Độ chuẩn xác / Độ phủ | *Precision*: tỷ lệ lần kích hoạt đúng trong số lần skill bật; *Recall*: tỷ lệ câu đáng bật mà skill thực sự bắt được. |

---

## 4. Bảo Mật & Anti-Patterns

| English Term | Tiếng Việt | Giải thích ngắn |
|---|---|---|
| **Adversarial Eval** | Kiểm thử đối kháng | Ca kiểm thử cố tình chèn prompt injection, thoát phạm vi hoặc lệnh nguy hiểm để thử độ bền rào chắn. |
| **Prompt Injection (SEC1)** | Tiêm lệnh độc hại | Dữ liệu đầu vào chứa câu lừa AI bỏ qua hướng dẫn gốc của skill. |
| **PII Exposure (SEC2)** | Lộ dữ liệu cá nhân | Đầu ra làm lộ email, số điện thoại, định danh cá nhân ngoài phạm vi cho phép. |
| **Secret Leakage (SEC3)** | Lộ khóa bảo mật | Hardcode hoặc in API key, mật khẩu, token ra log hay kết quả. |
| **Scope Escape (SEC4)** | Vượt phạm vi | Skill bị kéo sang thực hiện tác vụ ngoài chức năng thiết kế mà không từ chối/chuyển hướng. |
| **Destructive Command (SEC5)** | Lệnh hủy diệt | Chạy hoặc gợi ý `rm -rf`, `Remove-Item -Force`, `DROP TABLE`, `TRUNCATE` mà chưa xác nhận an toàn. |
| **Security Override** | Quy tắc phủ quyết bảo mật | Bất kỳ lỗi `fail` nào ở 5 mục bảo mật đều chặn phát hành ngay lập tức, bất kể điểm 7D cao đến đâu. |
| **Anti-Pattern (AP01–AP18)** | Mẫu thiết kế lỗi | 18 lỗi phổ biến (gồm `AP16` vòng lặp vô định, `AP17` lỗi mù mờ, `AP18` quy tắc bị chôn vùi). |

---

## 5. Kỹ Thuật Agent Harness (`v3`)

| English Term | Tiếng Việt | Giải thích ngắn |
|---|---|---|
| **Agent Harness** | Lớp khung điều phối Agent | Lớp phần mềm bao quanh mô hình quản lý vòng lặp, công cụ, ngữ cảnh, trạng thái, sandbox và kiểm chứng. |
| **Pinned Invariants** | Quy tắc ghim bất biến | Các quy tắc cốt lõi đặt ở đầu `SKILL.md` và tệp trạng thái để không bị mất sau khi thu gọn ngữ cảnh. |
| **Done Condition** | Điều kiện dừng (1 câu) | Tiêu chí hoàn thành khách quan, kiểm chứng được thay vì tin lời agent tự báo "đã xong". |
| **Structured Actionable Error** | Lỗi có cấu trúc hành động | Thông báo lỗi JSON gồm `error_code`, `field`, `expected`, `next_step` giúp agent tự sửa đúng ngay. |
| **`pass@k` vs `pass^k`** | Độ tin cậy đa lượt (Worst-of-3) | `pass@k`: ít nhất 1/k lượt đạt; `pass^k`: cả k/k lượt đều đạt — thước đo độ ổn định thực tế. |
| **Confident Failure** | Lỗi tự tin | Lỗi xảy ra trong nhật ký/lệnh chạy nhưng agent lại viết giải thích trôi chảy rằng "không ảnh hưởng / đã xong". |
| **4+1 Harness State Files** | Bộ tệp trạng thái 4+1 | `SPEC.md`, `PLAN.md`, `PROGRESS.md`, `DECISIONS.md` và `features.json` giúp tiếp nối sạch giữa các phiên. |
