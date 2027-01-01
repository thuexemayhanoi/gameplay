# gameplay

Shorts chia hình: trên là nữ MC, dưới là game khối tự làm. Toàn bộ nhân vật, màn chơi, nhạc và tiếng làm bằng mã, không lấy tài sản của Roblox hay game khác.

| Thư mục | Nội dung |
|---|---|
| [`studio/`](studio/README.md) | xưởng tự động: 50 kịch bản, một lệnh ra MP4, phụ đề, thumbnail, SEO và QA |
| [`mc/`](mc/README.md) | chỗ đặt clip MC tự dựng cho từng tập |
| [`game/`](game/README.md) | máy quay màn game, phụ đề, trộn tiếng, ghép với ảnh MC |
| `tap/<tên tập>/` | lời, giọng và mốc thời gian của từng tập |
| `anh-mc/` | 10 bộ đồ của MC, cùng một góc ngồi |
| `kho/` | phần kho khối 3D và âm thanh chép từ repo `bi-video` |
| [`motion/`](motion/README.md) | bộ thử chuyển động trên ảnh, có từ trước |
| [`motion/live/`](motion/live/README.md) | Dựng MC Tháp dung nham từ MP4 đã ghép, giữ game và tiếng gốc |

Tập đã có: **Tháp dung nham** (`thap-dung-nham`), 23,6 giây.

```sh
sh game/lam.sh thap-dung-nham ../tam thap.mp4
```
