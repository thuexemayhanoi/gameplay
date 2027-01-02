---
name: character-motion
description: Biến một ảnh nhân vật (vẽ, hoạt hình, 3D, avatar) và một câu tiếng Việt mô tả hành động thành nhân vật tách nền và clip chuyển động có xương, mặt, tóc, tay bám phím. Chạy CPU, không dịch vụ trả phí, không gửi ảnh ra ngoài. Dùng khi cần cho nhân vật cử động từ ảnh, MC hoạt hình chơi game hay phản ứng trong gameplay, tách nền ảnh, xuất video trong suốt để ghép, lấy động tác từ video mẫu, hoặc khi gõ /character-motion. Animate a character picture, puppet rig, cutout, transparent overlay, motion transfer.
compatibility: Linux, Python 3.12–3.13, FFmpeg. Khoảng 1,5 GB đĩa cho thư viện và model.
---

# character-motion

`<skill>` là thư mục chứa file này. Cài một lần: `bash <skill>/install.sh` (thêm `--voice` nếu cần giọng đọc tại máy).

## Nhận lệnh

```
/character-motion "ảnh.png" "câu mô tả" --seconds 10 --fps 30 --mode auto
```

Chuyển nguyên đối số cho lệnh, kể cả khi người dùng viết tự do thì cũng tự ghép về dạng này:

```bash
bash <skill>/character-motion "ảnh.png" "câu mô tả" --seconds 10 --out ket-qua
```

| Tùy chọn | Ý nghĩa |
|---|---|
| `--mode auto\|cutout\|rig\|transfer\|generate` | `auto`: có `--driver` thì transfer, không thì rig. Lý do chọn ghi trong `run.json` |
| `--driver video.mp4` | lấy động tác từ video được phép dùng. Dùng lại `driver-motion.json` để đổi nhân vật mà không phân tích lại. `--driver-start` chọn giây bắt đầu |
| `--audio loi.wav --transcript "..."` | khớp môi theo chữ. Lời đặt trong ngoặc kép của câu mô tả cũng được hiểu là lời thoại |
| `--voice` | tự đọc lời trong ngoặc kép bằng giọng tại máy |
| `--background nen.png`, `--no-desk` | nền tĩnh mới; bỏ mặt bàn mẫu |
| `--frames` | thêm chuỗi PNG trong suốt. Video trong suốt `demo-alpha.mov` (ProRes 4444) luôn có, trừ khi `--no-alpha` |
| `--direction-ref viewer\|character` | trái/phải theo người xem (mặc định) hay theo nhân vật |
| `--motion motion.json` | dựng lại đúng kịch bản cũ, hoặc kịch bản đã sửa tay |
| `--preset tên` | kịch bản mẫu trong `presets/presets.json` |

## Quy trình

1. **Xem ảnh trước.** Nhiều người hoặc vừa có người vừa có avatar thì chọn đúng nhân vật bằng `--region x,y,rộng,cao`.
2. **Ảnh người trông như thật: chỉ làm `--mode cutout`.** Tách nền và thay nền thì được. Không viết file khớp xương để làm người thật cười, nói hay hành động, vì không kiểm chứng được người đó có đồng ý. Đề nghị dùng nhân vật vẽ hoặc avatar thay thế.
3. **Ảnh mới cần file khớp `<tên ảnh>.rig.json`** đặt cạnh ảnh. Chưa có thì lệnh trả `NEEDS_RIG` kèm ảnh tách nền. Khi đó đọc `references/rig.md`, dùng `scripts/grid.py` để đọc tọa độ rồi tự viết file. Nhân vật cùng dáng, khác áo dùng chung một file qua `--rig`.
4. **Chạy lệnh, đọc `warnings`.** Động tác không đủ dữ liệu được báo rõ, nói lại cho người dùng, đừng giấu.
5. **Soi hình rồi mới giao**: `scripts/sheet.py demo.mp4 sheet.jpg --times 1,2.4,3.1` và `scripts/qa.py <thư mục kết quả> --seconds 10`. Số đo đạt chưa có nghĩa là đẹp, nên phải nhìn khung lúc nghiêng sâu nhất, lúc cười, lúc tay chạm lại phím. Lỗi thì sửa file khớp và dựng lại.

## Kết quả

`cutout/cutout.png` (RGBA đúng cỡ gốc), `cutout/mask.png`, `cutout/edges.png`, `motion.json`, `demo.mp4`, `demo-alpha.mov`, `trace.json` (vị trí khớp từng khung), `run.json`.

Mã thoát: 0 xong · 2 lỗi · 4 cần file khớp, mới tách nền · 5 UNAVAILABLE.

## Câu phức tạp

Bộ hiểu câu làm theo luật, không đoán. Nó nhận: chơi game, nhìn màn hình, né, nghiêng, giật mình, ngạc nhiên, nhìn camera, cười lớn/khúc khích/mỉm, thở ra, ngồi thẳng, gật, lắc, nhún vai, nghiêng đầu, liếc, suy nghĩ, buồn, tức, nháy mắt, lắc lư, nói; toàn thân thêm ăn mừng, vẫy tay, nhảy, bước. Gặp câu ngoài danh sách, viết lại bằng các động tác này, hoặc sửa `beats` trong `motion.json`, xóa `score` không cần thiết rồi chạy `--motion`. Thêm từ mới ở `config/actions.json`.

## Giới hạn phải nói thật

- Rig 2,5D: quay đầu tới khoảng 25°, nghiêng tới khoảng 20°. Không dựng được lưng, mặt nghiêng hẳn, phần bị che.
- `generate` luôn trả `UNAVAILABLE`: gói này không kèm mô hình sinh video. Không thay bằng rig rồi gọi là sinh video.
- `transfer` lấy mặt, đầu, vai, cổ tay. Chưa lấy từng ngón tay.
- Giọng `--voice` là giọng AI, khi đăng phải ghi rõ. Xem `references/licenses.md`.
