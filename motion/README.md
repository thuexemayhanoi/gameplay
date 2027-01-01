# Chuyển động nữ streamer trên ảnh nguyên nền

Chạy tại thư mục gốc bằng Node.js 20 trở lên và FFmpeg có ffprobe, libx264. Chỉ dùng CPU. Đặt ảnh cá nhân bên ngoài thư mục Git. Ảnh phải theo bố cục bộ kính màu, gồm khung nữ streamer 1024 × 652 nằm trên cùng ảnh 1024 × 1536. Có thể dùng riêng khung trên. Không phải cắt người khỏi phòng.

```sh
node motion/test.mjs
node motion/test.mjs ../anh/*.png
node motion/render.mjs ../anh/09-cong-chua-xanh-troi.png mau.mp4
node motion/render.mjs ../anh/09-cong-chua-xanh-troi.png doc.mp4 motion/demo.json ../game.mp4 ../giong.wav
```

Mặc định xuất 6 giây khung trên, H.264 30 fps. Đặt tên đầu ra mới mỗi lần. Truyền video chơi game để ghép khung dọc 1080 × 1920. Video dưới giữ tỉ lệ, thêm viền khi cần và lặp nếu thiếu thời lượng. Âm thanh chỉ lấy từ tệp giọng tùy chọn. Dùng dấu `-` thay đường dẫn game nếu chỉ muốn ghép giọng. Phần minh họa game tĩnh trong ảnh gốc không xuất hiện trong clip.

## Điều khiển

Sao chép demo.json rồi sửa mốc theo giây. Ví dụ cho đoạn ngắn

```json
{
  "seconds": 2,
  "mouth": [549,194],
  "tu": [[0.2,0.48,"bấm"],[0.55,0.95,"đi"]],
  "events": [[0.3,"mouse"],[0.46,"click"],[0.75,"key"],[0.95,"nod"],[1.5,"lean"]]
}
```

- Mốc sự kiện là đỉnh chuyển động. Dùng mouse để di chuột, click để nhấn, key và key2 cho hai ngón phím, nod để gật, lean để nghiêng. Thở và dịch vai nhẹ tự động.
- Đặt mouth theo tâm môi tính bằng pixel. Khi có tu, mỗi tiếng gồm thời điểm đầu, cuối và chữ, xếp tăng dần. Nếu chỉ có giọng, độ mở dựa trên âm lượng. Nếu không có cả hai, giữ nụ cười.
- Căn sự kiện theo cảnh chơi thật. Không tự dò thao tác từ video. Ảnh khác bố cục cần chỉnh tọa độ lưới trong rig.mjs.

## Nguồn và giới hạn

Chuyển từ [modules/wuxia tại dfce615](https://github.com/thuexemayhanoi/hoathinh/tree/dfce6150d7138d40d9deebb5b0be5007eb8d4154/modules/wuxia). Giữ bộ phân âm dong-co/khau-am.js. Trích giới hạn khớp, mười đốt sống và động học ngón từ hinh/nhan-vat/xuong2.js và ban-tay.js. Lưới độ sâu đầu và phép chiếu lên khung ảnh là phần mới.

Đây là mô hình 2,5D cho chuyển động nhỏ, không có dữ liệu phần bị khuất. Có thể xê dịch viền tóc và ghế. Khẩu hình chỉ biến đổi vùng môi có sẵn, không dựng răng, lưỡi hoặc khuôn mặt nhìn ngang. Giữ kính đi cùng đầu. Khi thử, kiểm tra vùng miệng, gọng kính, tiếp xúc phím và nền gần vai trước khi dựng hàng loạt.
