[English](README.md) | Tiếng Việt

<div align="center">
  <img src="assets/logo.svg" alt="Logo Antigravity Skill Creator" width="96">
  <h1>Antigravity Skill Creator</h1>
  <p>Công cụ thiết kế Agent Skill song ngữ (EN/VI), benchmark subagent <code>pass^3</code>, HTML Eval Viewer và tối ưu mô tả kích hoạt 60/40 cho Google Antigravity, Claude Code và Codex.</p>

  [![CI](https://github.com/ducanh223019/agy-skill-creator/actions/workflows/ci.yml/badge.svg)](https://github.com/ducanh223019/agy-skill-creator/actions/workflows/ci.yml)
  [![Release v3.1.1](https://img.shields.io/badge/release-v3.1.1-D97757)](https://github.com/ducanh223019/agy-skill-creator/releases/tag/v3.1.1)
  [![License Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563EB)](LICENSE)
  [![Platforms](https://img.shields.io/badge/platform-Antigravity%20%C2%B7%20Claude%20Code%20%C2%B7%20Codex-1E293B)](docs/platforms.md)
</div>

---

![Xem trước Antigravity HTML Eval Viewer](assets/eval-viewer-preview.png)

```mermaid
flowchart LR
  P01["0–1. Phân loại & Phỏng vấn"] --> P2["2. Thiết kế & Khởi tạo"]
  P2 --> P3["3. Kiểm toán 18 AP / 5 Sec"]
  P3 --> P4["4. Benchmark pass^3"]
  P4 --> P5["5. HTML Eval Viewer"]
  P5 --> P6["6. Tối ưu Trigger 60/40"]
  P6 --> P7["7. Đóng gói & Xuất bản"]
```

---

## Vì sao chọn `v3.1.1`?

Kết quả đo thực nghiệm 100% không mock trên `agy` CLI và `google-genai` đối chiếu với `v2.0.0` (xem phương pháp và các đánh đổi chi tiết tại [`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md)):

| Chỉ số | `v2.0.0` | `v3.1.1` / `v3` | Chênh lệch / Tác động |
|---|---:|---:|---|
| **Rubric Harness 10 điểm (`agy`, 6 lượt)** | `20 / 30` (`66.7%`) | **`30 / 30` (`100%`)** | `+33.3` điểm % trên cả 3 bài toán CLI, tiếng Việt &amp; đa MCP |
| **Blind Comparator Độc lập** | `0 / 3` thắng | **`3 / 3` thắng** | Thắng tuyệt đối cả khi đảo vị trí đánh giá mù |
| **Độ ổn định `pass@3` (`genai`)** | `66.7%` | **`100.0%`** | Đạt `10.0 / 10` trên toàn bộ lượt JSON hợp lệ |
| **Độ chính xác Trigger `agy` &amp; Description** | `10 / 10` (`828` ký tự) | **`10 / 10` (`644` ký tự)** | Mô tả ngắn hơn **`-22.2%`**, chạy nhanh hơn **`-7.6%`** |
| **Lỗi cấu trúc (`AP01–AP18`)** | `1 / 18` (`AP18`) | **`0 / 18`** | `100.0` điểm Grade **S**, `5/5` kiểm tra bảo mật đạt |

---

## Bắt đầu nhanh (Quickstart)

### Google Antigravity (Khuyên dùng)

Clone kho mã nguồn và cài đặt qua `agy` CLI hoặc trình cài đặt theo hệ điều hành:

```bash
git clone https://github.com/ducanh223019/agy-skill-creator.git
cd agy-skill-creator
agy plugin install .
```

Hoặc dùng script cài đặt đa nền tảng:

- **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target plugin -Force
  ```
- **macOS / Linux (bash):**
  ```bash
  ./install.sh --target plugin --force
  ```

### Claude Code

```text
/plugin marketplace add ducanh223019/agy-skill-creator
/plugin install skill-creator@agy-skill-creator-marketplace
```

### Codex &amp; Đa nền tảng (`npx skills`)

```bash
npx skills add ducanh223019/agy-skill-creator
```

<details>
<summary>Cài đặt thủ công hoặc từ tệp nén <code>.skill</code> (Global / Workspace)</summary>

Tải `skill-creator.skill` từ [GitHub Releases (`v3.1.1`)](https://github.com/ducanh223019/agy-skill-creator/releases/tag/v3.1.1), sau đó cài đặt ở phạm vi toàn cục hoặc từng workspace:

**Windows (PowerShell):**

```powershell
# Cài đặt toàn cục (%USERPROFILE%\.gemini\config\skills\skill-creator)
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target global-skill -FromArchive .\dist\skill-creator.skill -Force

# Cài đặt cho một workspace (<repo>\.agents\skills\skill-creator)
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target workspace-skill -WorkspacePath "C:\path\to\repo" -FromArchive .\dist\skill-creator.skill -Force
```

**macOS / Linux (bash):**

```bash
# Cài đặt toàn cục (~/.gemini/config/skills/skill-creator)
./install.sh --target global-skill --from-archive ./dist/skill-creator.skill --force

# Cài đặt cho một workspace (<repo>/.agents/skills/skill-creator)
./install.sh --target workspace-skill --workspace /path/to/repo --from-archive ./dist/skill-creator.skill --force
```

</details>

### Kiểm tra sau cài đặt (2 bước)

1. Xác nhận plugin và backend sẵn sàng:
   ```bash
   agy plugin list
   python -B skills/skill-creator/scripts/check_env.py
   ```
2. Thử ngay bằng một câu lệnh mẫu trong Antigravity, Claude Code hoặc Codex:
   > *"Tạo một skill tự động tổng hợp báo cáo tuần từ Jira và Git commits, sau đó kiểm toán bảo mật và chạy benchmark `pass^3` giúp mình."*

---

## Quy trình 8 giai đoạn (Phase 0–7)

| Giai đoạn | Mục tiêu | Đầu ra &amp; Cổng kiểm soát |
|---|---|---|
| **0. Phân loại (Triage)** | Chọn nhánh Quick Mode, Standard, System hoặc Improve | Cổng cân bằng chi phí Harness |
| **1. Phỏng vấn (Interview)** | Thu thập trigger, đầu vào/ra, bất biến, ngoại lệ (`<= 12` câu) | Tài liệu phỏng vấn song ngữ EN/VI |
| **2. Thiết kế (Design)** | Chấm điểm phức tạp &amp; chọn trong 7 blueprint | Tuỳ chọn `workspace.py init-state` (`4+1` tệp) |
| **3. Viết &amp; Kiểm toán (Write)** | Khởi tạo `SKILL.md`, ghim quy tắc đầu tệp, lỗi JSON có cấu trúc | `quick_validate.py --strict`, `skill_audit.py` (`18` AP, `5` Sec) |
| **4. Đánh giá (Evaluate)** | Chạy `with_skill` vs baseline bằng các subagent cô lập | `pass@k` &amp; `pass^3`, phát hiện lỗi tự tin sai |
| **5. Cải tiến (Iterate)** | Duyệt kết quả thật qua HTML Eval Viewer (`feedback.json`) | Tổng quát hoá bản sửa, chạy lại `--previous-workspace` |
| **6. Tối ưu Trigger (Optimize)** | Bộ 20 câu `eval_review.html` + vòng lặp 60/40 `run_loop.py` | Điểm kiểm thử độc lập (`>= 90%`) + tự kiểm tra phản chiếu |
| **7. Đóng gói &amp; Xuất (Package)** | Tăng SemVer, đóng gói `.skill`, xuất sang 8 nền tảng | `CHANGELOG.md`, `<name>.skill`, bộ xuất đa công cụ |

Toàn bộ **19 script** trong `skills/skill-creator/scripts/` cùng `eval-viewer/generate_review.py` được mô tả đầy đủ tham số tại [`docs/cli-reference.md`](docs/cli-reference.md).

---

## Bản đồ Tài liệu (Diátaxis)

| Nhóm tài liệu | Tệp hướng dẫn | Nội dung chính |
|---|---|---|
| **Hướng dẫn thực hành (Tutorial)** | [`docs/getting-started.md`](docs/getting-started.md) | Tự tay tạo, benchmark, review và đóng gói skill đầu tiên |
| **Cách triển khai (How-to)** | [`docs/platforms.md`](docs/platforms.md) | Antigravity, Claude Code, Codex, `npx skills`, xuất 8 nền tảng &amp; pacing `genai` |
| **Tra cứu kỹ thuật (Reference)** | [`docs/cli-reference.md`](docs/cli-reference.md) | Đầy đủ cờ lệnh của 19 script, Eval Viewer, biến môi trường &amp; `error_code` |
| **Giải thích &amp; Số liệu (Explanation)** | [`docs/architecture.md`](docs/architecture.md) · [`docs/benchmarks/v2-vs-v3.md`](docs/benchmarks/v2-vs-v3.md) | Kiến trúc Agent Harness, xử lý pipe Windows &amp; báo cáo thực nghiệm `v2` vs `v3` |

---

## Giấy phép &amp; Ghi nhận nguồn (License &amp; Credits)

Phát hành theo giấy phép [Apache License 2.0](LICENSE). Xem [`NOTICE`](NOTICE) để biết chi tiết ghi nhận cho `skill-creator` chính thức của Anthropic (Apache-2.0) và Skill Creator Ultra v1.1.0 (MIT).
