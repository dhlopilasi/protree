# Thiết kế hệ thống multi-agent hỗ trợ khóa luận (RACE-P + criticism)

Ngày: 2026-12-19. Trạng thái: chờ duyệt.

## 1. Mục đích

Hệ thống là **công cụ hỗ trợ nghiên cứu**, không phải đóng góp của khóa luận. Nó giúp làm bốn việc lặp lại nhiều lần mà dễ sai khi làm tay:

1. Đọc và ghi chú tài liệu có trích dẫn.
2. Chạy thực nghiệm RACE-P trên Google Colab với cấu hình truy vết được.
3. So kết quả với bài báo gốc (Karolczak & Stefanowski, Information Fusion 126, 2026) theo **đúng định dạng bảng của bài báo**.
4. Viết khóa luận chỉ từ số liệu đã kiểm chứng.

Lý do: trong lần tái lập đầu tiên, số liệu đã bị đọc nhầm từ ảnh chụp màn hình Colab (FP của Mixed1, một ô của Plane5000). Tham số nằm rải rác trong các cell gõ tay. Hệ thống phải loại bỏ các nguồn lỗi này.

## 2. Mục tiêu, không phải mục tiêu, phản mục tiêu

**Mục tiêu**
- Mọi con số trong bảng kết quả và trong khóa luận truy về được một `run_id`, một commit, và một file cấu hình.
- Bảng kết quả có cùng bố cục với Bảng 4 của bài báo, để đặt cạnh nhau và so trực tiếp.
- So khớp với bài báo hoàn toàn tự động.

**Không phải mục tiêu**
- Chạy tự động khi không có người: khởi chạy Colab vẫn cần trình duyệt hoặc người bấm Run.
- Tái lập Bảng 2 và 3 trong giai đoạn đầu (để sau, cùng khung).

**Phản mục tiêu** (hệ thống thất bại nếu xảy ra, dù vẫn chạy được)
- Một con số trong bảng không truy được về run nào.
- Bảng của chúng ta có bố cục khác bài báo, khiến người đọc phải tự dò cột.
- Tham số bị lệch khỏi bài báo mà không có dòng ghi lý do trong `docs/decisions.md`.

## 3. Ràng buộc

- Môi trường thực nghiệm: **Google Colab** (Python 3.13, numpy mới), tài khoản `bachtruongtanphat@gmail.com`. Mọi bảng và báo cáo phải ghi rõ môi trường này, kèm bản sửa tương thích `np.in1d` → `np.isin`.
- Code nằm trên fork `dhlopilasi/protree`, nhánh `racep-replication-harness`. Repo gốc `jkarolczak/protree` chỉ có quyền đọc.
- Máy local không chạy thực nghiệm nặng (lo ngại quá nhiệt CPU).
- Subagent tốn kém vì phải dựng lại ngữ cảnh, nên chỉ dùng cho việc song song thật sự.

## 4. Các phương án đã cân nhắc

| Phương án | Ưu điểm | Nhược điểm |
|---|---|---|
| **A. Agent trong Claude Code** (`.claude/agents/`), phiên chính điều phối | Không cần hạ tầng; dùng lại các skill sẵn có (deep-research, pdf, dataviz, TDD, code-review); connector Drive đọc được kết quả | Chỉ chạy khi có phiên mở |
| B. Chương trình độc lập bằng Claude Agent SDK | Chạy không cần người | Phải viết và vận hành code, trả phí API riêng; vẫn không tự khởi chạy được Colab |
| C. Không có agent, chỉ thêm script | Rẻ nhất | Không giải quyết việc đọc tài liệu và viết; người phải tự nối các bước |

**Đề xuất: A.** B thêm chi phí vận hành mà không giải được điểm nghẽn thật (khởi chạy Colab). C để lại đúng những bước đã gây lỗi.

## 5. Kiến trúc

```
                Người dùng (quyết định, cấp quyền, duyệt)
                              │
                 Điều phối (phiên Claude Code chính)
                 skill /thesis-cycle, ghi docs/decisions.md
   ┌────────────┬─────────────┼──────────────┬────────────┐
literature-  experiment-   results-       implementer   (viết: phiên chính
reviewer     runner        analyst                        + skill docx)
                              │
                          verifier
   ────────────── Trạng thái chung: repo + Drive ──────────────
   experiments/configs/   experiments/registry.csv
   docs/reference/paper_table4.csv   docs/decisions.md   docs/literature/
```

### 5.1 Các agent (`.claude/agents/*.md`)

| Agent | Việc làm | Công cụ | Không được làm |
|---|---|---|---|
| `literature-reviewer` | Đọc PDF và trang web, ghi chú có số trang vào `docs/literature/<khóa>.md` | Read, đọc web, skill pdf | Sửa code, sửa số liệu |
| `experiment-runner` | Viết file cấu hình, đọc `status.json` và kết quả trên Drive, thêm dòng vào `registry.csv` | Read, Write (chỉ `experiments/`), Drive (đọc) | Sửa thuật toán, đổi tham số không có quyết định đi kèm |
| `results-analyst` | Dựng bảng theo định dạng mục 6, so với bảng tham chiếu, đánh dấu ô lệch | Read, Bash (python), Write (chỉ `results/`) | Sửa bảng tham chiếu, sửa kết quả run |
| `implementer` | Viết biến thể criticism theo TDD | Read, Edit, Write, Bash | Chạy thực nghiệm đầy đủ |
| `verifier` | Kiểm mỗi con số trong bản thảo truy về một `run_id` và khớp `registry.csv` | Chỉ đọc | Sửa bất cứ gì |

### 5.2 Điều phối

Phiên chính chạy vòng lặp trong skill `/thesis-cycle`: câu hỏi → tài liệu → giả thuyết → cấu hình → chạy trên Colab → phân tích → ghi quyết định. Chỉ phiên chính ghi `docs/decisions.md`.

Chạy song song chỉ trong hai trường hợp: đọc nhiều bài báo cùng lúc, và review độc lập một kết luận.

### 5.3 Trạng thái chung

- `experiments/configs/<tên>.yaml`: một file cho mỗi lô chạy (luồng, chunk, grace, explainer, distance, seed).
- `experiments/registry.csv`: một dòng cho mỗi run: `run_id, config, config_hash, commit, environment, library_versions, stream, results_path, status`.
- Kết quả trên Drive: `MyDrive/racep_replication/<config>/runs/*.json`, và `status.json` cập nhật sau mỗi run (để đọc qua connector Drive, không cần chụp màn hình).
- `notebooks/colab_runner.ipynb` cố định trong repo, nhận tên file cấu hình làm tham số duy nhất.
- `docs/reference/paper_table4.csv`: số liệu Bảng 4 của bài báo (Phụ lục A).
- `docs/decisions.md`: mỗi quyết định có ngày, nội dung, lý do, bằng chứng.

### 5.4 Điểm cần người duyệt

Lệch tham số so với bài báo; push code; cấp quyền tài khoản; đưa một kết luận vào khóa luận.

## 6. Định dạng bảng kết quả (yêu cầu trung tâm của `results-analyst`)

Bảng của chúng ta phải đặt được cạnh Bảng 4 của bài báo và đọc được theo cùng cách.

### 6.0 Ba vai trò của các nhóm cột

| Nhóm cột | Nguồn | TP/FN/FP | Time [s] | Dùng để |
|---|---|---|---|---|
| Bài báo | Bảng 4 gốc (Phụ lục A) | có | "—" (bài báo không báo cáo) | Mốc kiểm tra bản tái lập có đúng không |
| Baseline tái lập | RACE-P gốc, chạy trên Google Colab | có | có | Đối chứng cho bản cải tiến |
| RACE-P + criticism | Bản cải tiến, chạy trên Google Colab | có | có | Kết quả cải tiến |

- **So sánh cải tiến là giữa baseline tái lập và RACE-P + criticism**: cùng môi trường, cùng cấu hình, cùng cách đo thời gian. Không so cải tiến trực tiếp với số của bài báo.
- **Bài báo chỉ là mốc kiểm tra bản tái lập.** Chênh lệch giữa baseline tái lập và bài báo được báo cáo riêng, kèm nguyên nhân đã biết.
- Mỗi nhóm baseline tái lập đứng ngay cạnh nhóm bài báo tương ứng (cùng chunk size, cùng số prototype). Nhóm criticism tương ứng đứng ngay sau.

### 6.1 Bố cục, giữ nguyên như bài báo

- **Bốn dòng tiêu đề** cho mỗi nhóm cột, đúng thứ tự và đúng chữ: `Algorithm`, `Prototype sel.`, `Chunk size`, `No. prototypes`.
- **Dòng tiêu đề cột**: `Data stream`, rồi với mỗi nhóm `TP`, `FN`, `FP`. Các nhóm ADWIN và Page-Hinkley có thêm `δ`, và `λ`, `α` như bài báo.
- **Thứ tự nhóm**: các nhóm của bài báo theo đúng thứ tự gốc (RACE-P A-PETE 1000 dynamic, RACE-P A-PETE 3000 dynamic, RACE-P A-PETE 1000 5 per class, ADWIN, Page-Hinkley). Theo mục 6.0, ngay sau mỗi nhóm RACE-P của bài báo là nhóm baseline tái lập tương ứng (nếu có), rồi nhóm RACE-P + criticism tương ứng (nếu có). Mọi nhóm dùng đúng bốn dòng tiêu đề đó.
- **Thứ tự dòng và tên luồng** đúng như bài báo, với chỉ số dưới:

  | Mã trong code | Tên hiển thị (LaTeX) |
  |---|---|
  | mixed1 | Mixed$_1$ |
  | plane100 | Plane$_{100}$ |
  | plane1000 | Plane$_{1000}$ |
  | plane5000 | Plane$_{5000}$ |
  | random_tree20 | Random Tree$_{20}$ |
  | random_tree500 | Random Tree$_{500}$ |
  | rbf1 | RBF$_1$ |
  | rbf3000 | RBF$_{3000}$ |
  | sea1 | SEA$_1$ |
  | sine1 | Sine$_1$ |
  | sine500 | Sine$_{500}$ |
  | stagger1 | STAGGER$_1$ |

- **Định dạng số**: TP/FN/FP là số nguyên. δ, λ, α giữ đúng cách viết của bài báo (`.030`, `3.0`, `.999`).

### 6.2 Phần được thêm vào (theo yêu cầu: chỉ thêm cột thời gian, có giải thích)

- Mỗi nhóm của chúng ta có thêm **một cột `Time [s]`†**, đặt sau `FP`: tổng thời gian chạy cả luồng (học ARF + chọn prototype + phát hiện).
- Nhóm của bài báo không có số liệu thời gian: ô đó ghi **"—"**, kèm chú thích "không được báo cáo trong bài báo". Không để trống (dễ bị hiểu là thiếu dữ liệu) và không ghi 0 (dễ bị hiểu là chạy tức thì).
- **Ghi chú dưới bảng** (bắt buộc): † định nghĩa thời gian đo; môi trường Google Colab (phiên bản Python và thư viện); commit; grace period; bản sửa `np.in1d` → `np.isin`; mọi điểm lệch so với cấu hình bài báo.
- Precision, recall, độ trễ phát hiện **không vào bảng chính**. Chúng nằm ở bảng phụ riêng, có cùng thứ tự dòng.

### 6.3 Các bản xuất ra

1. **LaTeX** (booktabs, cùng bố cục bài báo): dùng trực tiếp trong khóa luận.
2. **CSV dạng rộng**: bốn dòng đầu là bốn dòng tiêu đề, sau đó là dòng tên cột, rồi 12 dòng dữ liệu. Mở bằng Excel/Sheets sẽ thấy giống bảng của bài báo.
3. **Bảng so khớp**: cùng bố cục, mỗi ô ghi `ours (paper)`. Ô lệch được đánh dấu. Cuối bảng có dòng tổng TP/FN/FP của mỗi nhóm.

### 6.4 Kiểm tra trước khi xuất (analyst từ chối xuất nếu sai)

- Thiếu luồng nào trong 12 luồng.
- TP + FN khác số drift thật của luồng.
- Các run trong cùng một nhóm có cấu hình khác nhau (ví dụ trộn grace 20 và 40).
- Run thiếu commit hoặc môi trường.

### 6.5 Dữ liệu tham chiếu

`docs/reference/paper_table4.csv` ở dạng dài (một dòng cho mỗi luồng × nhóm) với các cột `stream, algorithm, prototype_sel, chunk_size, n_prototypes, TP, FN, FP, delta, lambda, alpha`. Bảng rộng được dựng từ file này bằng cùng code dựng bảng của chúng ta, nên hai bảng chắc chắn cùng bố cục.

## 7. Phần để người triển khai tự quyết

- Cách cài `status.json` trong runner (ghi sau mỗi run hay theo giờ).
- Cấu trúc thư mục `results/`.
- Cách gắn mã băm cấu hình.

## 7b. Quy tắc cho tham số mơ hồ

Mọi tham số logic lấy từ bài báo gốc và code gốc (`scripts/experiment-detect-drift.py`, `protree/`). Khi hai nguồn mâu thuẫn hoặc đều im lặng, **chạy tất cả lựa chọn**, xếp hạng theo mức khớp Bảng 4 (số luồng khớp hoàn toàn TP/FN/FP, rồi tổng sai lệch tuyệt đối), chọn lựa chọn khớp nhất và ghi lý do vào `docs/decisions.md`. Tính lặp lại phải được xác nhận trước khi so các lựa chọn.

Các điểm mơ hồ đã xác định: grace γ ∈ {20, 40}; khoảng cách PRI ∈ {L2 (script gốc), cây}; alpha A-PETE ∈ {0.05 (mặc định code), 0.01 (README)}; selector cho nhóm 5 per class ∈ {`G_KM`, `SM_A`}. Với chunk 3000 chỉ γ = 20 khả thi (33 chunk).

## 8. Việc mở

- **Bài báo không nhất quán ở Plane$_{1000}$**: luồng có 3 drift, nhưng ADWIN ghi TP+FN = 4 và Page-Hinkley ghi TP = 4. Tham chiếu ghi đúng như in, đánh dấu ô này, và bước kiểm tra 6.4 bỏ qua TP+FN cho riêng các ô của bài báo.
- Thứ tự triển khai: dựng trạng thái chung và bảng tham chiếu → kiểm tra giả thuyết khoảng cách cây (`distance="tree"`) → kiểm tra tính lặp lại → biến thể criticism.

## Phụ lục A. Bảng 4 của bài báo (chép từ trang 9, đã đối chiếu với ảnh cắt)

Thứ tự các nhóm: (1) RACE-P, A-PETE, 1000, dynamic; (2) RACE-P, A-PETE, 3000, dynamic; (3) RACE-P, A-PETE, 1000, 5 per class; (4) ADWIN, 1000 (TP FN FP δ); (5) Page-Hinkley, 1000 (TP FN FP δ λ α).

| Data stream | (1) TP FN FP | (2) TP FN FP | (3) TP FN FP | (4) TP FN FP δ | (5) TP FN FP δ λ α |
|---|---|---|---|---|---|
| Mixed$_1$ | 1 0 1 | 1 0 0 | 1 0 0 | 1 0 1 .030 | 1 0 0 .005 3.0 .999 |
| Plane$_{100}$ | 4 0 1 | 4 0 0 | 4 0 0 | 3 1 0 .400 | 4 0 0 .010 .3 .997 |
| Plane$_{1000}$ | 3 0 2 | 3 0 0 | 3 0 0 | 3 1 0 .400 | 4 0 0 .010 .3 .997 |
| Plane$_{5000}$ | 1 1 6 | 2 0 0 | 2 0 2 | 2 0 0 .010 | 2 0 0 .050 2.0 .999 |
| Random Tree$_{20}$ | 3 0 1 | 3 0 2 | 3 0 0 | 2 1 1 .020 | 3 0 0 .200 .5 .997 |
| Random Tree$_{500}$ | 3 0 0 | 3 0 0 | 3 0 0 | 3 0 0 .800 | 3 0 0 .020 0.5 .999 |
| RBF$_1$ | 3 0 7 | 3 0 0 | 3 0 1 | 2 1 1 .010 | 3 0 0 .010 1.5 .999 |
| RBF$_{3000}$ | 2 0 10 | 2 0 0 | 2 0 2 | 2 0 2 .010 | 2 0 0 .020 4.0 .999 |
| SEA$_1$ | 0 2 2 | 0 2 0 | 0 2 1 | 1 1 1 .002 | 1 1 0 .002 .1 .995 |
| Sine$_1$ | 4 0 4 | 4 0 0 | 4 0 2 | 2 2 0 .300 | 4 0 0 .002 0.2 .999 |
| Sine$_{500}$ | 3 0 0 | 3 0 0 | 3 0 0 | 3 0 0 .300 | 3 0 0 .100 0.5 .999 |
| STAGGER$_1$ | 2 0 0 | 2 0 0 | 2 0 0 | 1 1 0 .800 | 2 0 0 .100 0.5 .999 |
