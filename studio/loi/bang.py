"""Đo cả 50 kịch bản bằng giọng thật và ghi Master Matrix (xlsx, csv, json)."""
import csv
import json
from pathlib import Path
import numpy as np
from . import kich_ban, man, day_chuyen, seo, khung_mc
from .chu_de import CHU_DE
from .nhan_vat import BO_DO

STUDIO = Path(__file__).resolve().parent.parent
DO = STUDIO / 'du-lieu/do-kich-ban.json'
TEN_MO = {'bd': 'Xuất phát', 'nhay': 'Nhảy bậc', 'thanh': 'Thanh xoay', 'gach': 'Gạch rơi', 'bong': 'Bóng khổng lồ rượt', 'bua': 'Búa lắc', 'cua': 'Chọn cửa', 'truot': 'Cầu trượt', 'bat': 'Nệm nhún', 'quai': 'Quái rượt', 'dang': 'Chất lỏng dâng', 'mua': 'Mưa đồ vật', 'xu': 'Nhặt xu', 'cau': 'Cầu hẹp',
          'gia': 'Đích giả', 'dich': 'Đích thật', 'rot': 'Rớt và hồi sinh', 'dien': 'Cổng tia', 'den': 'Đèn đỏ đứng im', 'hop': 'Hộp bí ẩn', 'canh': 'Bay bằng bong bóng', 'ket': 'Kết'}

TEN_CAM = {'binh_thuong': 'bình thường', 'tap_trung': 'tập trung', 'mim_cuoi': 'mỉm cười', 'cuoi_lon': 'cười lớn', 'phan_khich': 'phấn khích', 'ngac_nhien': 'ngạc nhiên', 'hoang_hot': 'hoảng hốt', 'so_hai': 'sợ hãi', 'ha_mieng': 'há miệng', 'cau_may': 'cau mày', 'kho_hieu': 'khó hiểu', 'that_vong': 'thất vọng',
           'tiec_nuoi': 'tiếc nuối', 'cang_thang': 'căng thẳng', 'dac_y': 'đắc ý', 'gian_doi': 'giận dỗi', 'hoi_hop': 'hồi hộp', 'mung_thang': 'mừng thắng', 'bat_luc': 'bất lực', 'treu_choc': 'trêu chọc'}


def do_tat_ca(in_=print):
    """Đọc mọi câu, xếp mốc, bắt lỗi. Kịch bản lệch ngoài 45-60 giây được chỉnh tốc độ đọc trong khoảng cho phép."""
    ra, hong = {}, []
    for tap in kich_ban.doc_kich_ban():
        cham = 1.06
        for _ in range(6):
            m, n, cau = kich_ban.xep(tap, day_chuyen.BUILD / 'giong', None, cham)
            T = n / 30
            if 45.5 <= T <= 59.8:
                break
            cham = round(float(np.clip(cham * (58.5 / T if T > 59.8 else 47 / T), .86, 1.15)), 3)
        ok = 45 <= T <= 60
        ra[tap['ma']] = dict(giay=round(T, 2), cham=cham, nghi_moi_nhip=m.gian, so_cau=len(cau), so_tieng=sum(len(c['tu']) for c in cau), khop_tieng=all(c['khop_tieng'] for c in cau), su_kien=len(m.sk), xu=len(m.xu), dat=ok)
        in_(tap['ma'], f'{T:5.1f} giây', f'nghỉ {m.gian}', 'ĐẠT' if ok else 'LỆCH', tap['ten'])
        if not ok:
            hong.append(tap['ma'])
    DO.parent.mkdir(exist_ok=True)
    DO.write_text(json.dumps(ra, ensure_ascii=False, indent=1), 'utf-8')
    in_(f'{len(ra) - len(hong)}/{len(ra)} kịch bản trong 45-60 giây', hong or '')
    return 1 if hong else 0


def dong():
    do = json.loads(DO.read_text('utf-8')) if DO.exists() else {}
    ra = []
    for t in kich_ban.doc_kich_ban():
        d, q = do.get(t['ma'], {}), {}
        for f in (STUDIO / f"du-lieu/qa/{t['ma']}.json", day_chuyen.BUILD / t['ma'] / 'qa.json'):
            if f.exists():
                q = json.loads(f.read_text('utf-8'))
        st = day_chuyen.BUILD / t['ma'] / 'trang-thai.json'
        cp = json.loads(st.read_text('utf-8'))['chang'] if st.exists() else {}
        cau = [dict(chu=c) for b in t['nhip'] for c in (b['loi1'], b['loi2']) if c]
        s = seo.sieu_du_lieu(t, d.get('giay', 0), cau)
        loai = [e for b in t['nhip'] for e in [b['mo']]]
        ban = sorted({a for b in t['nhip'] for a in b['a'].split(':') if a in ('bi', 'teo')})
        cam = list(dict.fromkeys(c for b in t['nhip'] for c in (b['cam1'], b['cam2']) if c))
        diem = [b['diem'] for b in q.get('bang', []) if b['diem'] is not None]
        ra.append({
            'ID': t['ma'], 'Tiêu đề': t['ten'], 'Chủ đề': CHU_DE[t['chu_de']]['ten'], 'Kịch bản': ' → '.join(f"{i + 1}. {TEN_MO[b['mo']]}" + (f" ({b['a']})" if b['a'] else '') for i, b in enumerate(t['nhip'])),
            'Lời thoại': '\n'.join(c['chu'] for c in cau), 'Thời lượng (giây)': d.get('giay'), 'Trang phục MC': f"{t['bo']} {BO_DO[t['bo']]['ten']}", 'Nhân vật': 'MC, Bi, Tèo', 'Màn chơi': f"{len(loai) - 2} thử thách, bối cảnh {CHU_DE[t['chu_de']]['ten']}",
            'Sự kiện gameplay': ', '.join(dict.fromkeys(TEN_MO[x] for x in loai)) + (f" | bị loại: {', '.join({'bi': 'Bi', 'teo': 'Tèo'}[b] for b in ban)}" if ban else ''), 'Biểu cảm': ', '.join(TEN_CAM[c] for c in cam),
            'Chuyển động': 'Tự sinh từ sự kiện (Reaction Engine), hạt giống ' + str(kich_ban.hat_giong(t)), 'Âm thanh': f"Giọng vais1000, nhạc tự soạn mẫu {CHU_DE[t['chu_de']]['nhac'] + 1} trên 6, tiếng động theo sự kiện", 'Hook': cau[0]['chu'], 'Twist': t['twist'], 'Nợ trà sữa': f"{t['no_truoc']} → {t['no_sau']}",
            'Trạng thái sản xuất': {'PASS': 'XONG', 'REVIEW': 'CHỜ DUYỆT', 'HOLD': 'HOLD'}.get(q.get('ket_luan'), 'KỊCH BẢN XONG') if q else 'KỊCH BẢN XONG', 'Điểm QA thấp nhất': min(diem) if diem else None, 'Người chấm': q.get('nguoi_duyet') or '', 'Tiêu chí chưa chấm': ', '.join(b['tieu_chi'] for b in q.get('bang', []) if b['trang_thai'] == 'REVIEW'), 'Lỗi': '; '.join(q.get('ly_do', []) + [f"{b['tieu_chi']}: {', '.join(b['khong_dat']) or b['ghi_chu']}" for b in q.get('bang', []) if b['trang_thai'] == 'HOLD']),
            'Checkpoint': ', '.join(cp) or ('đã đo lời và mốc' if d else ''), 'Đường dẫn thành phẩm': f"build/{t['ma']}/{t['ma']}.mp4" if q else '', 'SEO tiêu đề': s['tieu_de'], 'SEO mô tả': s['mo_ta'], 'SEO hashtag': ' '.join(s['hashtag']), 'SEO từ khóa': ', '.join(s['tu_khoa'])})
    return ra


def ghi():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule
    D = dong()
    wb = Workbook()
    w = wb.active
    w.title = 'Matrix'
    cot = list(D[0])
    rong = {'ID': 6, 'Tiêu đề': 26, 'Chủ đề': 20, 'Kịch bản': 46, 'Lời thoại': 62, 'Thời lượng (giây)': 11, 'Trang phục MC': 22, 'Nhân vật': 13, 'Màn chơi': 24, 'Sự kiện gameplay': 38, 'Biểu cảm': 34, 'Chuyển động': 26, 'Âm thanh': 28, 'Hook': 38, 'Twist': 42, 'Nợ trà sữa': 11, 'Trạng thái sản xuất': 17, 'Điểm QA thấp nhất': 11, 'Người chấm': 30, 'Tiêu chí chưa chấm': 26, 'Lỗi': 44, 'Checkpoint': 26, 'Đường dẫn thành phẩm': 26, 'SEO tiêu đề': 38, 'SEO mô tả': 50, 'SEO hashtag': 32, 'SEO từ khóa': 40}
    w.append(cot)
    for d in D:
        w.append([d[c] for c in cot])
    for i, c in enumerate(cot, 1):
        w.column_dimensions[get_column_letter(i)].width = rong[c]
        q = w.cell(1, i)
        q.font, q.fill, q.alignment = Font(name='Arial', bold=True, color='FFFFFF'), PatternFill('solid', fgColor='2F2B3A'), Alignment(wrap_text=True, vertical='center')
    for r in w.iter_rows(min_row=2):
        w.row_dimensions[r[0].row].height = 120
        for c in r:
            c.font, c.alignment = Font(name='Arial', size=10), Alignment(wrap_text=True, vertical='top')
    w.freeze_panes, w.auto_filter.ref = 'C2', f'A1:{get_column_letter(len(cot))}{len(D) + 1}'
    L = get_column_letter(cot.index('Trạng thái sản xuất') + 1)
    v = DataValidation(type='list', formula1='"KỊCH BẢN XONG,CHỜ DUYỆT,XONG,HOLD"', allow_blank=True)
    w.add_data_validation(v)
    v.add(f'{L}2:{L}{len(D) + 1}')
    for chu, mau in (('HOLD', 'F8D0D0'), ('CHỜ DUYỆT', 'FFF0C2'), ('XONG', 'CDEFD6')):
        w.conditional_formatting.add(f'{L}2:{L}{len(D) + 1}', CellIsRule(operator='equal', formula=[f'"{chu}"'], fill=PatternFill('solid', bgColor=mau)))
    # tổng hợp bằng công thức để sửa Matrix là số đổi theo
    s = wb.create_sheet('Tổng hợp')
    T = get_column_letter(cot.index('Thời lượng (giây)') + 1)
    B = get_column_letter(cot.index('Trang phục MC') + 1)
    C = get_column_letter(cot.index('Chủ đề') + 1)
    hang = [('Số tập', f"=COUNTA(Matrix!A2:A{len(D) + 1})"), ('Thời lượng ngắn nhất (giây)', f'=MIN(Matrix!{T}2:{T}{len(D) + 1})'), ('Thời lượng dài nhất (giây)', f'=MAX(Matrix!{T}2:{T}{len(D) + 1})'), ('Tổng thời lượng (phút)', f'=ROUND(SUM(Matrix!{T}2:{T}{len(D) + 1})/60,1)'), (None, None), ('Trạng thái', 'Số tập')]
    hang += [(k, f'=COUNTIF(Matrix!{L}2:{L}{len(D) + 1},"{k}")') for k in ('KỊCH BẢN XONG', 'CHỜ DUYỆT', 'XONG', 'HOLD')] + [(None, None), ('Trang phục', 'Số tập')]
    hang += [(f"{k} {b['ten']}", f'=COUNTIF(Matrix!{B}2:{B}{len(D) + 1},"{k} *")') for k, b in BO_DO.items()] + [(None, None), ('Chủ đề', 'Số tập')]
    hang += [(c['ten'], f"=COUNTIF(Matrix!{C}2:{C}{len(D) + 1},\"{c['ten']}\")") for c in CHU_DE.values()]
    for a in hang:
        s.append(a)
    s.column_dimensions['A'].width, s.column_dimensions['B'].width = 34, 14
    for r in s.iter_rows():
        for c in r:
            c.font = Font(name='Arial', size=11, bold=r[1].value == 'Số tập')
    wb.save(STUDIO / 'MASTER-MATRIX.xlsx')
    (STUDIO / 'du-lieu').mkdir(exist_ok=True)
    with open(STUDIO / 'du-lieu/master-matrix.csv', 'w', newline='', encoding='utf-8-sig') as f:
        q = csv.DictWriter(f, cot)
        q.writeheader()
        q.writerows(D)
    (STUDIO / 'du-lieu/master-matrix.json').write_text(json.dumps([{**d, 'nhip': t['nhip']} for d, t in zip(D, kich_ban.doc_kich_ban())], ensure_ascii=False, indent=1), 'utf-8')
    return f'Đã ghi {len(D)} tập vào MASTER-MATRIX.xlsx, du-lieu/master-matrix.csv, du-lieu/master-matrix.json'
