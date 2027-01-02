# Nguồn và giấy phép (kiểm tra 02/01/2027)

Không phải tư vấn pháp lý. Gói này **không kèm trọng số nào**, `install.sh` tải từ nguồn gốc và đối chiếu SHA-256 trong `config/models.json`.

| Thành phần | Phiên bản | Mã nguồn | Trọng số | Dùng cho kênh kiếm tiền |
|---|---|---|---|---|
| ISNet general (DIS) | rembg v0.0.0 | Apache-2.0 | phát hành trong dự án Apache-2.0; tập ảnh huấn luyện DIS5K có điều khoản riêng | được theo giấy phép dự án, rủi ro còn lại nằm ở dữ liệu huấn luyện |
| U²-Net human | rembg v0.0.0 | Apache-2.0 | như trên | như trên |
| ISNet anime | rembg v0.0.0 | Apache-2.0 | như trên | như trên |
| MediaPipe Face, Pose, Hand, Selfie multiclass | 0.10.32, model v1 | Apache-2.0 | Apache-2.0 | được |
| PyMatting | 1.1.16 | MIT | không có | được |
| NumPy, SciPy, Numba | 2.5.3, 1.18.1, 0.68.1 | BSD | không có | được |
| OpenCV, ONNX Runtime | 5.0.0.93, 1.29.0 | Apache-2.0, MIT | không có | được |
| FFmpeg | của máy | LGPL/GPL (x264: GPL) | không có | được, chỉ gọi như chương trình ngoài |
| Giọng Supertonic 3 (tùy chọn) | int8 2026-05-11, sherpa-onnx 2.0.4 | MIT, Apache-2.0 | OpenRAIL-M | được, **bắt buộc ghi rõ là giọng AI**, cấm mạo danh |

**Đã loại:** BRIA RMBG-2.0 (thương mại phải trả phí); giọng Piper `vais1000` bản trên sherpa-onnx (dẫn xuất từ Lessac, không cho thương mại); VieNeu-TTS (giấy phép tốt nhưng phải tải từ Hugging Face); BiRefNet (giấy phép tốt, vượt 8 GB RAM khi thử).

Ảnh mẫu: `mc-cherry`, `mc-mint`, nền và mặt bàn vẽ bằng mã cho gói này. `avatar.png` là avatar khối của chủ repo `gameplay`, đã tách nền, chỉ để kiểm thử.
