# character-motion 1.0.0

Một ảnh nhân vật và một câu tiếng Việt → nhân vật tách nền và clip chuyển động, chạy CPU.

```bash
bash install.sh            # cài vào ~/.cache/character-motion; thêm --voice để có giọng đọc
bash character-motion samples/mc-cherry.png "Cô gái đang chơi game, bất ngờ nghiêng sang trái né xe, nhìn camera bật cười rồi tiếp tục bấm phím" --seconds 10 --out ket-qua
bash character-motion samples/avatar.png --preset ne-va-cuoi-3s --out avatar
~/.cache/character-motion/venv/bin/python -m unittest discover -s tests
```

Dùng như skill: chép cả thư mục vào `.claude/skills/character-motion` rồi gõ `/character-motion "ảnh" "câu mô tả"`.

Cấu trúc: `SKILL.md` hướng dẫn cho Claude · `scripts/` mã · `config/` từ điển động tác và danh sách model · `presets/` kịch bản mẫu · `samples/` ảnh mẫu kèm file khớp · `references/` cách làm ảnh mới, giấy phép · `tests/` kiểm thử.
