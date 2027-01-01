# MC livestream · Tháp dung nham

Dùng video dọc đã ghép có bảng tên và âm thanh của tập Tháp dung nham. Giữ phần game, phụ đề, dải phân cách và âm thanh, dựng lại phần MC từ ảnh 09 trong repo. Chạy từ thư mục gốc trên Linux với Bash, Node.js 20+, g++ 11+ có OpenMP, FFmpeg/ffprobe có libx264. Chạy offline bằng CPU, không cần trình duyệt, Canvas, Hugging Face, GPU hoặc API.

```sh
node motion/live/test.mjs
bash motion/live/render.sh ../Thap_dung_nham_MC_that.mp4 ../MC-live.mp4
```

- Đầu vào đã thử là 512×910, 30 fps, 708 khung, âm thanh AAC. Script cũng có cấu hình cắt 1080×1920 cho bản gốc cùng bố cục và thời lượng. Không chạy `game/lam.sh` nếu đã có MP4.
- Đầu ra 1080×1920, 30 fps, H.264 + bản sao luồng âm thanh gốc. Dùng tên mới. Script kiểm tra số khung và SHA-256 các gói âm thanh trước khi chuyển kết quả ra. Tăng hoặc giảm `OMP_NUM_THREADS` nếu cần (mặc định 4).
- `performance.mjs` dùng mốc lời, mức giọng và mốc game trong `tap/thap-dung-nham`, bộ khẩu âm tiếng Việt và giới hạn khớp trong `motion/wuxia`. Bảng acting định hướng thân, đầu, cảm xúc. Bảng aiming điều khiển chuột. Các cú nhảy lấy từ `moc.json`.
- `streamer.cpp` chiếu riêng lưới thân và đầu có độ sâu, dựng phần nền lộ ra, giữ chuột theo tay, điều khiển ngón, hàm, miệng, chân mày, nơ và ánh kính. Dải sóng cạnh tên dùng mức giọng của từng khung hình.

Góc xoay và phần bị khuất là ước lượng từ một ảnh. Mắt sau kính không được tái tạo. Đổi trang phục, bố cục hoặc tập phim cần căn lại đường viền và các mốc diễn. Tập này có thể xem nhanh ở 6,2 giây (Bi rơi), 11 giây (né), 17,8 giây (mừng thắng), 19,6 giây (đích giả) và 22 giây (chơi lại).
