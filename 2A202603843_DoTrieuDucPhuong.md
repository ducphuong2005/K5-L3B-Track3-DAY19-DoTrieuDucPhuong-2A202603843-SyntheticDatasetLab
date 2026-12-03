# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin

- Tên học viên: Đỗ Triệu Đức Phương
- MSSV: 2A202603843
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/ducphuong2005/K5-L3B-Track3-DAY19-DoTrieuDucPhuong-2A202603843-SyntheticDatasetLab.git
- Task chọn: Xếp lịch học cá nhân với các môn và khung giờ giả lập.

## DoTrieuDucPhuong-2A202603843

### Phần việc phụ trách

Mình làm bài cá nhân. Mình phụ trách thiết kế đề xếp lịch, viết môi trường và verifier, thử ca biên, sinh và lọc dữ liệu, rồi viết [README bài làm](README.md).

### Đóng góp cụ thể

Đã dựng environment xếp lịch một lượt và verifier trong [schedule.py](schedule.py). Bộ [schedule_tasks.json](schedule_tasks.json) có ba task từ ba đến năm môn, mỗi task có một lời giải tham chiếu. Prompt chỉ đưa đề và quy tắc cho model.

Verifier yêu cầu JSON có một đối tượng `assignments` ánh xạ mỗi mã môn đến một ca. Code kiểm đủ môn, ca hợp lệ, không trùng ca và các cặp môn phải xếp trước–sau. Mọi lịch thỏa ràng buộc đều được chấp nhận.

Mình sinh 12 lượt bằng cách lấy mẫu ca. Verifier cho 6 lượt `PASS`. Sau khi loại 2 lịch trùng, mình giữ 4 mẫu. Hướng dẫn tính lại số liệu nằm ở mục [Sinh, chấm và lọc dataset](#sinh-chấm-và-lọc-dataset).

Mình có dùng Codex để hỗ trợ viết code, kiểm thử và soạn tài liệu.

### Thử ca biên của verifier

Các mẫu dưới đây được đưa trực tiếp vào lệnh `schedule.py verify`. Lịch hợp lệ là mẫu đối chứng.

| Task | Mẫu thử | Mong đợi | Kết quả thực tế |
| --- | --- | --- | --- |
| `schedule-01` | TOAN ở T1, LY ở T2, ANH ở T3 | `PASS` | `PASS`, mã thoát 0 |
| `schedule-01` | Khóa TOAN xuất hiện hai lần, đầu tiên là T3 rồi đến T1 | `FAIL` | `FAIL`, mã thoát 1. Khóa JSON bị lặp `TOAN`. |
| `schedule-02` | TOAN ở T3, TIN ở T2, ANH ở T4, LY ở T5. Các ca đều hợp lệ và khác nhau. | `FAIL` | `FAIL`, mã thoát 1. Môn TOAN phải học trước môn TIN. |
| `schedule-01` | Hai lịch hợp lệ được gửi nối tiếp trong cùng một output | `FAIL` | `FAIL`, mã thoát 1. Output phải là một đối tượng JSON hợp lệ. |

#### Output nhìn có vẻ hợp lệ nhưng sai

Mẫu gửi cho `schedule-02`

```json
{
  "assignments": {
    "TOAN": "T3",
    "TIN": "T2",
    "ANH": "T4",
    "LY": "T5"
  }
}
```

JSON đúng định dạng, đủ bốn môn, mỗi ca đều được phép và không ca nào bị trùng. Đề yêu cầu TOAN trước TIN, nhưng mẫu xếp TOAN ở T3, sau TIN ở T2. Chạy kiểm tra bằng lệnh dưới đây.

```sh
printf '%s\n' '{"assignments":{"TOAN":"T3","TIN":"T2","ANH":"T4","LY":"T5"}}' | python3 schedule.py verify schedule-02
```

Kết quả thực tế

```json
{"status": "FAIL", "reason": "Môn TOAN phải học trước môn TIN."}
```

Với ca trùng khóa, mình chạy đối chứng bằng `json.loads` mặc định của Python. Bộ đọc giữ giá trị TOAN ở T1 và bỏ giá trị T3, nên lịch sau khi đọc giống mẫu hợp lệ. Verifier kiểm khóa lặp ngay lúc đọc JSON để chặn trường hợp này. Ba mẫu sai đều bị loại trong lần kiểm thử.

### Bằng chứng

Chạy các lệnh sau từ gốc repo bằng Python 3.

```sh
python3 schedule.py prompt schedule-01
printf '%s\n' '{"assignments":{"TOAN":"T1","LY":"T2","ANH":"T3"}}' | python3 schedule.py verify schedule-01
printf '%s\n' '{"assignments":{"TOAN":"T3","TOAN":"T1","LY":"T2","ANH":"T3"}}' | python3 schedule.py verify schedule-01
python3 -m unittest -v
```

Ba lời giải tham chiếu và một lịch hợp lệ khác đều được `PASS`. Các mẫu sai định dạng, sai mã môn, sai ca, trùng ca, trùng khóa và đảo thứ tự đều được `FAIL` đúng lý do. Xem các ca chạy được trong [test_schedule.py](test_schedule.py).

### Sinh, chấm và lọc dataset

[generate_dataset.py](generate_dataset.py) lưu output gốc trước khi chấm. Verifier chấm trực tiếp chuỗi đã lưu. Nếu nhiều lượt tạo cùng một lịch cho cùng task, chỉ giữ lượt `PASS` đầu tiên. Mẫu trùng vẫn có trạng thái `PASS` và được ghi riêng lý do loại.

**Lô chính** dùng baseline xác suất `weighted-slot-sampler`. Với mỗi môn, baseline lấy mẫu từ các ca được phép, đặt trọng số 3 cho ca còn trống và 1 cho ca đã dùng. Baseline dùng seed 19, không dùng lời giải tham chiếu và có thể sinh lịch trùng hoặc vi phạm thứ tự. Dataset này kiểm tra luồng sinh, chấm và lọc trên ba task giả lập. Nó không đo khả năng xếp lịch của LLM.

| Task | Lượt sinh | PASS trước lọc | FAIL qua verifier | PASS bị loại vì trùng | Giữ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `schedule-01` | 4 | 3 | 1 | 1 | 2 |
| `schedule-02` | 4 | 2 | 2 | 1 | 1 |
| `schedule-03` | 4 | 1 | 3 | 0 | 1 |
| **Tổng** | **12** | **6** | **6** | **2** | **4** |

Xem [log mọi lượt](dataset/attempts.jsonl), [4 mẫu giữ](dataset/accepted.jsonl), [8 mẫu loại và lý do](dataset/rejected.jsonl) và [số liệu](dataset/summary.json). Tỉ lệ `PASS` trước lọc là 6/12 = 50%.

**Lượt chạy thử Qwen** dùng Qwen2.5-Coder 3B Instruct bản GGUF Q4_K_M trên CPU bằng GPT4All 2.7.0 và temperature 0,7. Sau khi bỏ mã task khỏi prompt, đã lưu một lượt hoàn chỉnh trên `schedule-01`. Model trả JSON đúng định dạng nhưng xếp ANH vào T2, ngoài hai ca được phép T1 và T3, nên verifier trả `FAIL`. Lô Qwen dừng vì tốc độ sinh trên CPU. [Log và kết quả Qwen](dataset/qwen-pilot/summary.json) được giữ riêng và chưa có mẫu đạt.

Chấm lại và tính số liệu từ log đã lưu. Lệnh này dùng Python 3.11 trở lên và chạy được khi máy không có trọng số model.

```sh
python3 generate_dataset.py score dataset
python3 generate_dataset.py score dataset/qwen-pilot
python3 generate_dataset.py sample --output dataset-new --attempts 4 --seed 19
python3 -m unittest -v
```

Để chạy lô Qwen, cài `gpt4all==2.7.0`, đặt biến `QWEN_GGUF` thành đường dẫn tới file trọng số và chọn một thư mục đầu ra mới.

```sh
python3 generate_dataset.py run --gguf "$QWEN_GGUF" --output dataset-qwen-new --attempts 2 --threads 6
```

Số đếm của lượt Qwen có thể kiểm lại từ log đã lưu. Sinh lại bằng Qwen có thể cho output khác.

