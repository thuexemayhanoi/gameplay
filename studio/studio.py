#!/usr/bin/env python3
"""Xưởng làm video game chia hình, một lệnh cho mỗi việc.

  python3 studio/studio.py lam 001            làm trọn một tập: MP4, SRT, JPG, JSON, QA (tự sửa tối đa 3 vòng)
  python3 studio/studio.py lam 001-005,012    nhiều tập nối tiếp; đứt giữa chừng thì chạy lại lệnh cũ
  python3 studio/studio.py lam 001 --mc khoi  khung trên là MC khối 3D; --mc clip dùng mc/001.mp4
  python3 studio/studio.py do                 đo thời lượng thật và kiểm lỗi cả 50 kịch bản, không dựng hình
  python3 studio/studio.py bang               ghi lại Master Matrix (xlsx, csv, json)
  python3 studio/studio.py kiem               chạy bộ kiểm thử
"""
import argparse
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def day_ma(s):
    ra = []
    for p in s.split(','):
        a, _, b = p.partition('-')
        ra += [f'{i:03d}' for i in range(int(a), int(b or a) + 1)]
    return ra


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('viec', choices=['lam', 'do', 'bang', 'kiem'])
    p.add_argument('ma', nargs='?', default='')
    p.add_argument('--mc', choices=['anh', 'clip', 'khoi'])
    p.add_argument('--lam-lai', action='store_true', help='xóa thư mục build của tập rồi làm từ đầu')
    a = p.parse_args()
    from loi import bang, day_chuyen
    if a.viec == 'kiem':
        import subprocess
        sys.exit(subprocess.call([sys.executable, str(Path(__file__).parent / 'kiem_thu.py')]))
    if a.viec == 'do':
        sys.exit(bang.do_tat_ca())
    if a.viec == 'bang':
        print(bang.ghi())
        return
    if not a.ma:
        p.error('thiếu mã tập, ví dụ: lam 001')
    hong = []
    for ma in day_ma(a.ma):
        print(f'== {ma}', flush=True)
        try:
            if a.lam_lai:
                import shutil
                shutil.rmtree(day_chuyen.BUILD / ma, ignore_errors=True)
            ra, bc = day_chuyen.tu_sua(ma, a.mc)
            print(json.dumps(dict(tep=str(ra), giay=bc['giay'], ket_luan=bc['ket_luan'], hold=[b['tieu_chi'] for b in bc['bang'] if b['trang_thai'] == 'HOLD'], ly_do=bc['ly_do'], may=bc['may']), ensure_ascii=False), flush=True)
        except Exception:                                  # một tập hỏng không chặn các tập sau
            traceback.print_exc()
            hong.append(ma)
    if hong:
        sys.exit('Tập lỗi: ' + ', '.join(hong))


if __name__ == '__main__':
    main()
