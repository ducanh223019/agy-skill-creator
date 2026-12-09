# Hướng Dẫn Phỏng Vấn Tạo Skill (Phase 1)

> Chuyển thể từ Skill Creator Ultra v1.1.0 (MIT) và [Anthropic skill-creator](https://github.com/anthropics/skills) (Apache-2.0).

Mục tiêu: Trích xuất chính xác quy trình, tín hiệu kích hoạt, đầu vào/đầu ra, quy tắc và trường hợp ngoại lệ trong **<= 12 câu hỏi** tự nhiên (gom theo nhóm, dừng sớm ngay khi đủ thông tin), sau đó xác nhận trước khi thiết kế.

---

## 1. Chọn Lối Đi Phù Hợp Trước Khi Hỏi

1. **Trích xuất từ lịch sử hội thoại**: Nếu user nói *"biến quy trình vừa làm thành skill"*, hãy trích xuất trước các công cụ, thứ tự bước, format output và những chỗ user đã sửa trong cuộc trò chuyện; chỉ hỏi bổ sung phần còn thiếu (thường là trigger và ngoại lệ).
2. **Quick Mode (1 lượt)**: Nếu câu mô tả đầu tiên đã có **>= 3/4 yếu tố** (`Trigger` + `Steps` + `Rules` + `Output format`), không phỏng vấn dài—đi thẳng đến **Mẫu xác nhận** (Mục 5), confirm nhanh rồi sang Phase 2/3.
3. **Auto-Detect Mode**: Nếu user chưa rõ nên làm skill gì trong repo hiện tại, đọc nhanh `package.json`, `requirements.txt`, `pyproject.toml`, `.github/workflows/`, `scripts/`, `README.md` rồi gợi ý tối đa 5 skill kèm độ phức tạp.

---

## 2. Ngân Hàng Câu Hỏi Gom Nhóm (Chọn 5–10 Câu Phù Hợp)

Không hỏi máy móc toàn bộ. Gom 2–3 ý liên quan vào một lượt hỏi, giữ tối đa **12 câu** và ưu tiên ngôn ngữ đời thường nếu user không phải lập trình viên.

### Nhóm A — Mở đầu & Mục tiêu (Goal + Trigger)
- *"Anh/chị kể tự nhiên công việc muốn Antigravity làm giúp đi—lúc bắt đầu làm việc đó thì có tín hiệu hay câu yêu cầu nào quen thuộc?"*
- *"Ngoài những lúc dùng skill này, có yêu cầu nào nghe na ná nhưng KHÔNG nên chạy quy trình này không?"* *(xác định negative triggers)*

### Nhóm B — Quy trình từng bước (Steps & Dependencies)
- *"Bước đầu tiên anh/chị mở hoặc đọc gì? Tiếp theo làm gì, và bước nào phụ thuộc kết quả bước trước?"*
- *"Trước khi chạy có cần kiểm tra điều kiện gì không, và sau khi xong có bước đối chiếu lại kết quả không?"*

### Nhóm C — Đầu vào & Đầu ra (Input / Output & Eval)
- *"Khi bắt đầu cần sẵn dữ liệu/file gì (CSV, log, link, text)? Kết quả cuối cùng trả cho ai và theo đúng mẫu nào?"*
- *"Anh/chị có 1 mẫu đầu ra thực tế (hoặc ví dụ ưng ý) để em bám theo không?"*
- *"Mình có cần lập 2–3 test case mẫu để kiểm chứng skill sau khi viết không?"* *(Nên bật cho skill xuất file, biến đổi dữ liệu, sinh code; có thể bỏ qua cho skill thiên về văn phong.)*

### Nhóm D — Quy tắc & An toàn (Rules & Constraints)
- *"Có quy tắc nào bắt buộc phải giữ, hoặc điều gì tuyệt đối không được làm (xóa dữ liệu, chạm production, lộ thông tin cá nhân/API key)?"*
- *"Trước đây người làm hoặc AI hay vấp lỗi nào nhất ở công việc này?"*

### Nhóm E — Ngoại lệ & Công cụ (Edge Cases & Tools)
- *"Khi file bị thiếu cột, sai font tiếng Việt (UTF-8/CP1258), hoặc rỗng thì xử lý ra sao—tự sửa, hỏi lại, hay dừng?"*
- *"Công việc này có dùng công cụ CLI, script Python, hay API bên ngoài nào không?"*

---

## 3. Gói Câu Hỏi Theo Chuyên Ngành (Chọn 2–4 Câu Khi Khớp Ngữ Cảnh)

| Chuyên ngành | Từ khóa nhận diện | Câu hỏi trọng tâm cần hỏi thêm |
|---|---|---|
| **Phần mềm / DevOps** | `code`, `PR`, `deploy`, `docker`, `CI/CD` | Tech stack & framework? Lệnh lint/test chuẩn? Quy tắc riêng giữa dev/staging/prod và rollback? |
| **Tài chính / Kế toán** | `hóa đơn`, `VAT`, `báo cáo`, `đối soát` | Chuẩn báo cáo (VAS/IFRS)? Quy tắc làm tròn & tiền tệ? Dữ liệu nhạy cảm nào cần che/cấm log? |
| **Marketing / Sales** | `SEO`, `ads`, `email`, `khách hàng` | Kênh xuất bản? KPI cần báo cáo? Văn phong (formal/thân thiện) và quy trình duyệt trước khi gửi? |
| **Nhân sự / Vận hành** | `onboarding`, `KPI`, `chấm công`, `ứng viên` | Quy mô/chu kỳ đánh giá? Chính sách bảo mật thông tin cá nhân (PII)? Hệ thống lưu trữ nội bộ? |
| **TMĐT / Dữ liệu** | `đơn hàng`, `SKU`, `CSV`, `Excel`, `tồn kho` | Sàn/nguồn dữ liệu? Có nhiều sheet/định dạng không? Cách đối chiếu số dòng đầu vào–đầu ra? |
| **Nội dung / Đào tạo** | `blog`, `giáo trình`, `quiz`, `slide` | Đối tượng người đọc? Giới hạn độ dài? Guideline thương hiệu hoặc tiêu chí đạt/không đạt? |

---

## 4. Xử Lý Khi User Trả Lời Mơ Hồ

1. **Diễn đạt lại (Paraphrase)**: *"Ý anh là Bước 1 đối chiếu cột A với cột B, còn Bước 2 xuất JSON đúng không?"*
2. **Xin ví dụ thật (Concrete Example)**: *"Lần gần nhất anh làm việc này là với file gì và kết quả trông thế nào?"*
3. **Thu hẹp Có/Không (Binary Narrowing)**: *"Việc này có cần đọc file local không? Có chạy lệnh thay đổi hệ thống không?"*
4. **Đưa mẫu so sánh (Show & Tell)**: Lấy 1 khung từ `references/blueprints.md` hỏi xem giống hay khác chỗ nào.
5. **Đi theo dòng thời gian (Timeline Walk)**: *"Sáng mở máy lên làm việc này, anh click hoặc gõ lệnh đầu tiên là gì?"*

---

## 5. Mẫu Tổng Kết & Xác Nhận (Bắt Buộc Trước Phase 2)

```markdown
Tóm tắt yêu cầu skill `<ten-skill-de-xuat>`:

- **Mục tiêu:** <1–2 câu nêu rõ giá trị và thước đo thành công>
- **Phạm vi lưu (Scope):** <Workspace `.agents\skills\<tên>` | Global `%USERPROFILE%\.gemini\config\skills\<tên>`>
- **Kích hoạt khi (Trigger):** <Các câu nói/ngữ cảnh kích hoạt>
- **Không kích hoạt khi (Negative trigger):** <Các việc na ná cần loại trừ>
- **Quy trình:**
  1. <Bước 1>
  2. <Bước 2>
  3. <Bước kiểm tra & trả kết quả>
- **Đầu vào / Đầu ra:** <Input -> Format Output chuẩn>
- **Quy tắc & Ngoại lệ:** <Rào chắn an toàn, cách xử lý khi thiếu data/lỗi>
- **Công cụ / Blueprint dự kiến:** <basic | script | multi-resource | context-aware | safety-first | pipeline | composable>
- **Ước lượng độ phức tạp:** <Số bước/nhánh -> simple | medium | complex | very_complex>

Anh/chị xác nhận giúp em thông tin trên đúng chưa, có cần chỉnh bước hoặc quy tắc nào trước khi em tạo skill không?
```

*(Tùy chọn: lưu thông số vào `interview.json` để chạy `python "<skill-creator>\scripts\complexity_score.py" --from-json interview.json`.)*
