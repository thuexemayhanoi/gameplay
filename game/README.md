# Máy làm Shorts chia hình

Ra clip dọc 1080×1920, 30 hình/giây: 688 điểm trên là ảnh MC, 1232 điểm dưới là màn game. Chạy bằng CPU, không dùng dịch vụ trả phí.

Cần: Node 20 trở lên, Playwright và Chrome (đặt `PLAYWRIGHT`, `CHROME` nếu ở chỗ khác), ffmpeg, Python có numpy. Máy 2 nhân quay một tập 24 giây mất khoảng 6 phút.

```sh
sh game/lam.sh thap-dung-nham ../tam thap.mp4                                     # cả tập
sh game/lam.sh thap-dung-nham ../tam-hong thap-hong.mp4 anh-mc/08-cong-chua-hong-dao.png   # đổi đồ MC
node game/quay.mjs thap-dung-nham ../xem --giay 0.8,9.8,19.6                      # xem nhanh vài khung
```

Đổi ảnh hay sửa cảnh thì dùng thư mục tạm mới, vì khung cũ được giữ lại để quay nối tiếp.

| Tệp | Việc |
|---|---|
| `thap-dung-nham.js` | màn game: đường chạy, máy quay, Bi, Tèo, bẫy, hạt |
| `khung-mc.js` | nửa trên: đẩy máy, rung, ánh đèn theo mốc game |
| `giao-dien.js` | phụ đề từng tiếng, xu, đồng hồ, phím bấm, chữ bật |
| `am-thanh.py` | trộn giọng, nhạc, tiếng động; −14 LUFS |
| `moc-cu-dong.py` | đổi mốc game ra kịch bản `events` cho `motion/render.mjs` |
| `giong-mc.json` | công thức giọng MC |

Trong `tap/<tên tập>/`: `loi-moc.json` là lời và mốc từng tiếng, `giong/` là giọng từng câu, `moc.json` và `muc.json` do máy ghi ra.

## Ảnh MC

Ảnh dọc 1024×1536, khung MC là 1024×652 trên cùng; phần minh họa game phía dưới không dùng. Ảnh MC được giữ nguyên: máy chỉ đẩy khung hình, rung và thêm ánh đèn, không sửa mặt, miệng hay tay. Nhân vật trong game (`AO_NU` trong `thap-dung-nham.js`) đang mặc theo bộ 09, đổi bộ khác thì sửa màu ở đó.

## Nguồn

`kho/` chép từ `thuexemayhanoi/bi-video` (commit 10a8607): 6 tệp dựng khối và 10 tiếng. Giọng đọc là giọng AI (VieNeu-TTS), khi đăng nhớ bật nhãn nội dung AI.
