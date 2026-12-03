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

Ca thử dùng JSON ghi môn `TOAN` hai lần với hai giá trị khác nhau. Nếu trình đọc giữ giá trị cuối cùng, lịch còn lại trông hợp lệ. Verifier hiện trả `FAIL` với lý do khóa `TOAN` bị lặp. Ca thử khác gán mỗi môn một ca hợp lệ nhưng đảo thứ tự TOAN và TIN. Verifier cũng trả `FAIL` và chỉ rõ môn nào phải xếp trước.

Sử dụng AI coding assistant để hỗ trợ soạn đặc tả, triển khai và kiểm tra.

### Bằng chứng

Chạy các lệnh sau từ gốc repo bằng Python 3.

```sh
python3 schedule.py prompt schedule-01
printf '%s\n' '{"assignments":{"TOAN":"T1","LY":"T2","ANH":"T3"}}' | python3 schedule.py verify schedule-01
python3 -m unittest -v
```

Đã chạy 6 bài kiểm thử trong [test_schedule.py](test_schedule.py). Ba lời giải tham chiếu và một lịch hợp lệ khác đều được `PASS`. Các mẫu sai định dạng, sai mã môn, sai ca, trùng ca, trùng khóa và đảo thứ tự đều được `FAIL` đúng lý do. Giai đoạn sinh và lọc dataset bằng model chưa chạy.

