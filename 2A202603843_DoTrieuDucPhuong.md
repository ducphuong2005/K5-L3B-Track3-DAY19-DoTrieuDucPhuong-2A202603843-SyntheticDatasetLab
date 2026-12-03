# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin

- Tên học viên: Đỗ Triệu Đức Phương
- MSSV: 2A202603843
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/ducphuong2005/K5-L3B-Track3-DAY19-DoTrieuDucPhuong-2A202603843-SyntheticDatasetLab.git
- Task chọn: Xếp lịch học cá nhân với các môn và khung giờ giả lập.

### Phần việc phụ trách

Thực hiện cá nhân cả hai phần. Phần 1 gồm thiết kế task, dựng environment, viết verifier và thử ca biên. Phần 2 gồm chạy model, chấm và lọc kết quả, xuất dataset và viết README.

### Đóng góp cụ thể

Đã dựng environment xếp lịch một lượt và verifier trong [schedule.py](schedule.py). Bộ [schedule_tasks.json](schedule_tasks.json) có ba task từ ba đến năm môn, mỗi task có một lời giải tham chiếu. Prompt chỉ đưa đề và quy tắc cho model.

Verifier yêu cầu JSON có một đối tượng `assignments` ánh xạ mỗi mã môn đến một ca. Code kiểm đủ môn, ca hợp lệ, không trùng ca và các cặp môn phải xếp trước–sau. Mọi lịch thỏa ràng buộc đều được chấp nhận.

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

Đã chạy 6 bài kiểm thử trong [test_schedule.py](test_schedule.py). Ba lời giải tham chiếu và một lịch hợp lệ khác đều được `PASS`. Các mẫu sai định dạng, sai mã môn, sai ca, trùng ca, trùng khóa và đảo thứ tự đều được `FAIL` đúng lý do. Giai đoạn sinh và lọc dataset bằng model chưa chạy.

