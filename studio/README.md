# Studio: video game chia hình, tự động từ kịch bản tới MP4

Một lệnh cho một tập. Chạy trên CPU, không Canvas, không trình duyệt, không Hugging Face, không API trả phí, không tự đăng YouTube.

```sh
sudo apt-get install -y ffmpeg g++ && pip install -r studio/requirements.txt
python3 studio/studio.py lam 001            # một tập
python3 studio/studio.py lam 001-010,015    # nhiều tập; đứt giữa chừng thì chạy lại đúng lệnh này
```

Kết quả nằm trong `build/<mã>/`: `<mã>.mp4`, `<mã>.srt`, `<mã>.jpg` (thumbnail), `<mã>.json` (SEO), `qa.json`, `su-kien.json` (mốc game, phím, phản ứng, lời).

| Lệnh khác | Việc |
|---|---|
| `lam 001 --mc khoi` | khung trên là MC khối 3D diễn trọn (tệp `001-khoi.mp4`) |
| `do` | đọc cả 50 kịch bản bằng giọng thật, xếp mốc, báo tập lệch 45–60 giây |
| `bang` | ghi lại `MASTER-MATRIX.xlsx`, `du-lieu/master-matrix.csv`, `du-lieu/master-matrix.json` |
| `kiem` | chạy bộ kiểm thử |

Trên GitHub: **Actions → Studio → Run workflow**, điền mã tập như `001-010`. Mỗi tập là một việc riêng, video nằm ở Artifacts trong 7 ngày.

## Khung trên

| Kiểu | Chọn khi | Trạng thái QA |
|---|---|---|
| `anh` (mặc định) | giữ nguyên ảnh MC trong `anh-mc/`; đèn phòng và gấu trên kệ phản ứng, góc tròn có MC khối diễn theo game | luôn **HOLD** vì người trong ảnh đứng yên |
| `clip` | có sẵn clip MC: đặt `mc/<mã>.mp4`, máy tự dùng | chấm theo phiếu duyệt |
| `khoi` | muốn MC chuyển động trọn khung ngay, không cần clip ngoài | chấm theo phiếu duyệt |

Studio không làm cử động mặt, miệng, người hay tay của cô gái trong ảnh.

## Dây chuyền

kịch bản → giọng đọc → mốc sự kiện → Reaction Engine → dựng game → khẩu hình và tay → nhạc, tiếng động → ghép → phụ đề → QA → tự sửa → thumbnail → SEO

- `kich-ban.txt`: 50 kịch bản. Sửa chữ ở đây rồi chạy lại, chỉ câu đổi mới đọc lại.
- `loi/man.py`: 22 mô-đun màn chơi, mỗi mô-đun tự phát sự kiện (rớt, suýt, nhặt xu, đích giả…).
- `loi/phan_ung.py`: 20 biểu cảm, mức ưu tiên, độ trễ, thời gian nguội, khẩu hình theo âm vị, chớp mắt và nhịp thở theo hạt giống.
- `may/dung.cpp`: máy dựng hình CPU, tự biên dịch ở lần chạy đầu.
- `loi/day_chuyen.py`: bộ nhớ đệm theo mã băm từng chặng, hình dựng theo khúc 120 khung, tự sửa tối đa 3 vòng.
- `cau-hinh.json`: tên MC trên màn hình, kiểu khung trên, bật tắt chat và góc phản ứng, mức nén.

## QA

`qa.json` chấm 15 tiêu chí riêng, không lấy trung bình. Dưới 8 là **HOLD**. Máy chỉ tự cho điểm phần đo được trọn vẹn (đồng bộ, thông số render). Phần cảm quan để **REVIEW** tới khi người xem điền `studio/duyet/<mã>.json`:

```json
{"nguoi_duyet": "Tú", "diem": {"2": {"diem": 8, "ghi_chu": "0:12 hoảng hốt rõ, 0:31 cười tự nhiên"}}}
```

Số trong `diem` là số thứ tự tiêu chí. Có phép đo không đạt thì phiếu duyệt không kéo lên được.

## Nguồn và ghi công

- Giọng: Piper `vi_VN-vais1000-medium`, dữ liệu VAIS-1000, giấy phép CC BY 4.0: ghi "Giọng đọc: VAIS-1000 (CC BY 4.0)" trong mô tả video.
- Nghe lại để chấm lời: zipformer-vi qua sherpa-onnx. Cả hai tải từ GitHub Releases `k2-fsa/sherpa-onnx`, kiểm mã SHA-256, lưu ở `~/.studio-model`.
- Chữ: Baloo (OFL), giấy phép trong `chu/`.
- Nhân vật, màn chơi, nhạc và phần lớn tiếng động làm bằng mã; một số tiếng lấy từ `kho/am`.
- Video có giọng và hình tạo bằng máy: bật nhãn nội dung AI khi đăng.
