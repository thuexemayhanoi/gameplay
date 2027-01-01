"""Thumbnail JPG và JSON siêu dữ liệu cho từng tập."""
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .khung_mc import ANH
from .chu_de import CHU_DE

CHU = str(Path(__file__).resolve().parent.parent / 'chu/BalooStudio.ttf')


def thumbnail(tap, m, n, d, tep, goc, phim):
    """Khung cảm xúc mạnh nhất không dính chữ, ảnh MC nguyên bản phía trên, chữ lớn ở giữa."""
    hang = {'dich_gia': 5, 'rot': 4, 'bi_duoi': 4.5, 'bi_danh': 4, 'bay_len': 3, 'suyt': 3.5, 'bat_ngo': 3.2, 'ban_rot': 3, 'thang': 2}
    e = max((e for e in m.sk if e['loai'] in hang and 2 < e['t'] < n / 30 - 2), key=lambda e: hang[e['loai']])
    f = int((e['t'] + {'bi_duoi': 1.1, 'dich_gia': .30, 'rot': .15, 'bay_len': .5}.get(e['loai'], .3)) * 30)
    o = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(d / 'game/ds.txt'), '-vf', f'select=eq(n\\,{f})', '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    a = Image.new('RGB', (1080, 1920))
    a.paste(Image.open(ANH[tap['bo']]).convert('RGB').crop((0, 0, 1024, 652)).resize((1080, 688), Image.LANCZOS), (0, 0))
    a.paste(Image.fromarray(np.frombuffer(o, np.uint8).reshape(1232, 1080, 3)), (0, 688))
    v = ImageDraw.Draw(a)
    chu = (tap.get('kieu') or tap['ten']).upper().split()
    # chia 1-3 dòng sao cho dòng dài nhất ngắn nhất có thể
    cach = [[chu]] + [[chu[:i], chu[i:]] for i in range(1, len(chu))] + [[chu[:i], chu[i:j], chu[j:]] for i in range(1, len(chu)) for j in range(i + 1, len(chu))]
    dong = min(([' '.join(d) for d in c] for c in cach), key=lambda c: max(max(map(len, c)), 7) + 1.6 * len(c))
    y = 688 - 20
    for i, s in enumerate(dong[:3]):
        co = 190
        while v.textlength(s, font=ImageFont.truetype(CHU, co)) > 980:
            co -= 6
        v.text((540, y + co * .5), s, font=ImageFont.truetype(CHU, co), fill='#ffe14a' if i % 2 == 0 else '#ffffff', stroke_width=16, stroke_fill='#14121a', anchor='mm')
        y += co * .98
    a.save(tep, quality=90, optimize=True)


def sieu_du_lieu(tap, giay, cau, bc=None):
    cd = CHU_DE[tap['chu_de']]['ten']
    hook = cau[0]['chu'] if cau else ''
    td = f"{tap['ten']} 😱 Nợ trà sữa tập {int(tap['ma'])}"
    mo = (f"{hook}\n\n{tap['twist']}\n\nSổ nợ trà sữa sau tập này: {tap['no_sau']} ly. Theo bạn tập sau trả được mấy ly?\n\n"
          f"Màn chơi: {cd}. Game khối, nhân vật, nhạc và tiếng động đều tự làm.\nHình ảnh và giọng đọc có dùng AI; khung chat là lời dựng sẵn.\nGiọng: VAIS-1000 (CC BY 4.0) qua Piper.")
    tu = ['game khối', 'vượt chướng ngại vật', 'parkour hài', 'nữ streamer', 'nợ trà sữa', cd.lower(), tap['ten'].lower(), 'chơi game hài hước', 'shorts game việt']
    return dict(ma=tap['ma'], tieu_de=td[:100], mo_ta=mo, hashtag=['#shorts', '#gamehaihuoc', '#notrasua', '#parkour', '#' + ''.join(c for c in cd.lower().title() if c.isalnum())], tu_khoa=tu, danh_muc='Gaming', ngon_ngu='vi', giay=round(giay, 2), noi_dung_ai=True,
                danh_cho_tre_em='cần chủ kênh tự khai', tep=dict(video=f"{tap['ma']}.mp4", srt=f"{tap['ma']}.srt", thumbnail=f"{tap['ma']}.jpg", qa='qa.json'), qa=(bc or {}).get('ket_luan'))
