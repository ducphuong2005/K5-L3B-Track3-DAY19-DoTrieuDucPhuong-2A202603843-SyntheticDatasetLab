# Lab 19 · Xếp lịch học cá nhân

Mình làm một bài xếp lịch nhỏ. Đề cho danh sách môn, các ca có thể chọn và thứ tự học nếu có. Đầu ra là một lịch JSON, trong đó mỗi môn được gán một ca. [Ba task mẫu](schedule_tasks.json)

## Cách chạy

Dùng Python 3.11 trở lên và chạy từ thư mục gốc của repo.

```sh
python3 schedule.py prompt schedule-01
python3 generate_dataset.py score dataset
python3 -m unittest -v
```

Lệnh thứ hai chấm lại dữ liệu đã lưu. Để sinh lại lô lấy mẫu với cùng seed, chạy lệnh dưới đây.

```sh
python3 generate_dataset.py sample --output dataset-new --attempts 4 --seed 19
```

## Cách chấm

Verifier kiểm JSON đúng định dạng, mỗi môn xuất hiện đúng một lần, ca được phép, không trùng giờ và đúng thứ tự học trước. Nếu lịch sai, code trả `FAIL` kèm lý do. [Code verifier](schedule.py)

Mình thử một lịch có đủ bốn môn, mỗi ca đều hợp lệ và không trùng. Lịch xếp TOAN ở T3 sau TIN ở T2, sai yêu cầu TOAN trước TIN. Verifier trả `FAIL` đúng lý do. Mình cũng thử JSON có khóa `TOAN` lặp và verifier đã loại mẫu đó. [Kết quả và lệnh kiểm tra](2A202603843_DoTrieuDucPhuong.md#thử-ca-biên-của-verifier)

## Kết quả và giới hạn

Lô chính lấy mẫu ca với seed 19 và ưu tiên ca còn trống. Mình chạy **12 lượt trên 3 task**. Có **6 lượt PASS** và **6 lượt FAIL**. Sau khi bỏ **2 lịch trùng**, còn **4 mẫu giữ** và **8 mẫu loại**. [Log gốc](dataset/attempts.jsonl) · [Mẫu giữ](dataset/accepted.jsonl) · [Mẫu loại](dataset/rejected.jsonl) · [Số liệu](dataset/summary.json)

Dataset mới có ba đề giả lập. Mình thử thêm Qwen2.5-Coder 3B qua GPT4All 2.7.0 trên CPU, temperature 0,7. Lưu được một lượt đầy đủ. Model chọn ca không được phép cho môn ANH nên bị `FAIL`. Mình dừng lô Qwen vì chạy chậm trên CPU. [Log Qwen](dataset/qwen-pilot/attempts.jsonl)

Mình có dùng Codex để hỗ trợ viết code, kiểm thử và soạn README.

[Phần việc cá nhân](2A202603843_DoTrieuDucPhuong.md) · [Đề bài gốc](LAB_BRIEF.md) · [Rubric](RUBRIC.md)
