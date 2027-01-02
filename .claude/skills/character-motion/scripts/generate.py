#!/usr/bin/env python3
"""Checks whether new frames could be generated here. This package ships no image-to-video model, so it says so instead of faking it with the rig."""
import json, os, shutil, subprocess
def probe():
    gpu = None
    if shutil.which('nvidia-smi'):
        r = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True); gpu = r.stdout.strip() or None
    ram = os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30 if hasattr(os, 'sysconf') else 0
    try: import torch; t = torch.__version__
    except Exception: t = None
    miss = ['không kèm mô hình image-to-video nào và không tự tải']
    if not gpu: miss.append('không có GPU')
    if ram < 24: miss.append(f'RAM {ram:.0f} GB, ít so với các mô hình image-to-video mở hiện nay')
    if not t: miss.append('chưa có PyTorch')
    return dict(available=False, status='UNAVAILABLE', gpu=gpu, ram_gb=round(ram, 1), cpu=os.cpu_count(), torch=t, missing=miss, note='Muốn clip sinh bằng AI thì dùng dịch vụ ngoài như Kling, Veo hay Flow; gói này không gửi ảnh đi đâu.')
if __name__ == '__main__': print(json.dumps(probe(), ensure_ascii=False, indent=1))
