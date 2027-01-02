# Viết file khớp cho ảnh mới

Mục tiêu: đánh dấu từng bộ phận trên **một ảnh phẳng**. Máy tự cắt lớp, vẽ bù phần bị che và gắn xương. Mọi tọa độ là điểm ảnh của ảnh gốc.

Mở ảnh có lưới: `python scripts/grid.py anh.png luoi.jpg --crop 250,700,460,640 --step 20`. Hai mẫu hoàn chỉnh: `samples/mc-cherry.rig.json` (bán thân, có bàn phím) và `samples/avatar.rig.json` (toàn thân). Sao chép mẫu gần nhất rồi sửa.

## Khung chính

| Khóa | Nội dung |
|---|---|
| `size`, `view`, `unit` | cỡ ảnh; `bust` hoặc `full`; tỉ lệ so với nhân vật có đầu cao khoảng 390 điểm (avatar mẫu: 0.45) |
| `source: "cutout"` | dùng ảnh đã tách nền. Bắt buộc khi nền lọt qua khe tóc, khe tay |
| `mask_edit` | file JSON vùng `keep` / `remove` / `refine` / `only` / xóa theo `color` |
| `frame` | vùng ảnh đưa vào clip, chừa chỗ cho tay và nhún |
| `parts` | danh sách từ **sau ra trước** |
| `joints` | `hip, chest, neck, head`, thêm `shoulder/elbow/wrist_l/_r` dạng `[x, y, z]` với z là độ gần ống kính |
| `limits`, `scene`, `base` | giới hạn góc; nền và mặt bàn; biểu cảm ban đầu |

`_l` là bên **trái người xem**.

## Mỗi bộ phận

`id`, `polygons` (viền sát nét ngoài), `attach`, và khi cần: `depth`, `line` (bề dày nét viền), `stroke` (vẽ lại viền ở phần bị che), `erase` (xóa mắt, miệng, kính khỏi mặt), `clone` (chép họa tiết lặp như phím), `paint` (vá màu lấy từ điểm `from`), `only` (chỉ giữ một chất liệu, ví dụ tóc đen), `ghost: true` (chỉ che, không cử động, như mặt bàn).

| `attach` | Dùng cho |
|---|---|
| `head` | mặt, tóc, tai nghe, kính, nơ. Cần `depth`: `{"flat": z}` hoặc `{"center","radius","offset"}` |
| `chain` | tóc dài, kèm khóa `chain.points` từ gốc tới ngọn |
| `neck`, `torso` | cổ, thân |
| `arm_l`, `arm_r` | cả tay áo lẫn cánh tay, cẳng tay (gập ở khuỷu) |
| `hand_l`, `hand_r`, `prop` | bàn tay bám điểm chạm; đồ vật đứng yên. Khai báo `hands.*.pivot` và `fingers` |
| `bone:tên` | tay, chân khối xoay quanh một khớp, khai báo trong `bones` |

Chi tiết phụ của đầu: `lock` (lọn tóc mai), `swing` (nơ), `slip` (tai nghe trễ nhẹ), `turn: ±1` (ốp tai lộ ra hay khuất đi khi quay).

## Mặt

`face.eyes[]`: `upper`, `lower` (đường mí, trái sang phải), `iris: [x, y, bán kính]`, `side`. Thêm `lash_color`, `skin_line`, `brows`, `mouth.center/half/depth` và màu. Mắt nằm sau kính râm thì bỏ `eyes` và ghi vào `cannot`.

## Kiểm tra

Dựng thử `"nghiêng sang trái né xe"` rồi `"... phải ..."`, soi khuỷu tay, cổ, viền mặt. Lỗi thường gặp:

- **Quầng tối quanh mắt, mày:** vùng `erase` còn nhỏ.
- **Viền lẫn nền cũ:** giảm `outset` về 0 hoặc dùng `source: "cutout"`.
- **Khuỷu tay gấp nếp:** đặt `elbow` vào đúng chỗ gập, tăng `z` của `wrist`.
- **Hở nền khi nghiêng:** kéo viền bộ phận phía sau sâu hơn vào dưới bộ phận phía trước.
