# Clip MC của từng tập

Đặt clip MC vào đây với tên `<mã tập>.mp4`, ví dụ `mc/001.mp4`. Chạy lại `python3 studio/studio.py lam 001` thì khung trên tự dùng clip đó thay cho ảnh; game, giọng và nhạc lấy lại từ bộ nhớ đệm nên không phải dựng lại.

- Khổ ngang, tỉ lệ gần 1080×688 (máy tự cắt giữa). Clip ngắn hơn tập thì giữ khung cuối.
- Tiếng trong clip bị bỏ. Muốn miệng khớp lời, dựng clip theo mốc giây trong `build/<mã>/<mã>.srt` hoặc tiếng `build/<mã>/tieng.wav`.
- Tệp MP4 trong thư mục này không được đưa lên Git.
