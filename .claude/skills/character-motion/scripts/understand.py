#!/usr/bin/env python3
"""Vietnamese sentence -> ordered beats. No network, no model. Says what it cannot do instead of quietly skipping it."""
import argparse, json, re, sys, unicodedata
from common import config, Fail
def strip(t): return ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D')
NUM = r'(\d+(?:[.,]\d+)?)'
def understand(text, seconds=10., view='bust', rig=None, direction_ref='viewer', speech=()):
    speech = list(speech)
    lx = config('actions'); raw = unicodedata.normalize('NFC', text.strip()); warn = []; cannot = []
    if not raw: raise Fail('Câu mô tả đang trống')
    said = re.findall(r'[“"«]([^”"»]{2,})[”"»]', raw); body = re.sub(r'[“"«][^”"»]{2,}[”"»]', ' §nói§ ' if said else ' ', raw).lower()
    plain = strip(body) == body; norm = (lambda p: strip(p)) if plain else (lambda p: p)
    if plain: warn.append('Câu không dấu: hiểu theo mặt chữ, nên viết có dấu để chắc nghĩa')
    # time marks: "0-2 giây", "từ giây 2 đến giây 4", "giây 3", "trong 2 giây"
    marks = []
    for m in re.finditer(norm(r'(?:từ\s*)?(?:giây\s*(?:thứ\s*)?)?')+NUM+norm(r'\s*(?:giây\s*)?(?:-|–|—|đến|tới)\s*(?:giây\s*(?:thứ\s*)?)?')+NUM+norm(r'\s*(?:giây|s\b)?'), body): marks.append((m.start(), m.end(), float(m[1].replace(',', '.')), float(m[2].replace(',', '.'))))
    clean = body
    for a, b, *_ in marks: clean = clean[:a]+' '*(b-a)+clean[b:]
    lens = [(m.start(), m.end(), float(m[1].replace(',', '.'))) for m in re.finditer(norm(r'trong\s*(?:khoảng\s*)?')+NUM+norm(r'\s*(?:giây|s\b)'), clean)]
    at = [(m.start(), m.end(), float(m[1].replace(',', '.'))) for m in re.finditer(norm(r'(?:ở|lúc|đến|tới|tại)\s*giây\s*(?:thứ\s*)?')+NUM, clean)]
    for a, b, *_ in lens+at: clean = clean[:a]+' '*(b-a)+clean[b:]
    hits = []
    for act in lx['actions']:
        for p in act['say']:
            for m in re.finditer(r'(?<!\w)(?:'+norm(p)+r')(?!\w)', clean): hits.append((m.start(), m.end(), act))
    hits.sort(key=lambda h: (h[0], -(h[1]-h[0]))); pick = []
    for h in hits:
        if pick and h[0] < pick[-1][1]:
            if h[1]-h[0] > pick[-1][1]-pick[-1][0]: pick[-1] = h
            continue
        pick.append(h)
    beats = []; used = [False]*len(clean)
    for n, (a, b, act) in enumerate(pick):
        for i in range(a, b): used[i] = True
        before = clean[max(0, a-16):a]
        if re.search(norm(r'(không|đừng|chưa|chẳng)\s*(?:được\s*|có\s*)?$'), before): warn.append(f'Bỏ "{clean[a:b]}" vì câu nói không làm'); continue
        nxt = pick[n+1][0] if n+1 < len(pick) else len(clean); prv = pick[n-1][1] if n else 0
        stop = re.search(norm(r'[,.;]|(?<!\w)(rồi|sau đó|và|xong|tiếp theo|cuối cùng)(?!\w)'), clean[b:nxt]); tail = clean[b:b+stop.start()] if stop else clean[b:nxt]; head = re.split(norm(r'[,.;]|(?<!\w)(?:rồi|sau đó|và|xong|tiếp theo|cuối cùng)(?!\w)'), clean[prv:a])[-1]; near = head+' '+clean[a:b]+' '+tail
        if act['id'] == 'cannot' or (view == 'bust' and act.get('needs') == 'full') or (view == 'full' and act.get('needs') == 'desk') or act.get('needs') == 'none':
            cannot.append(dict(text=clean[a:b].strip(), why=act.get('why', 'ảnh không có đủ dữ liệu cho động tác này'))); continue
        d = None
        if act.get('dir'):
            l = re.search(r'(?<!\w)'+norm('trái')+r'(?!\w)', near); r = re.search(r'(?<!\w)'+norm('phải')+r'(?!\w)', near); d = 'left' if l and not r else 'right' if r and not l else ('left' if l and l.start() < r.start() else 'right') if l else None
            if d is None: d = act['dir']; warn.append(f'"{clean[a:b].strip()}" không nói trái hay phải, tôi chọn {"trái" if d == "left" else "phải"}')
            if direction_ref == 'character': d = {'left': 'right', 'right': 'left'}[d]
        k = 1.
        if re.search(norm(r'(?<!\w)(mạnh|thật nhanh|hết cỡ|rất|dữ dội|phá lên|sặc sụa|lớn|thật to)(?!\w)'), near): k = 1.25
        if re.search(norm(r'(?<!\w)(nhẹ|khẽ|hơi|một chút|chậm rãi|từ từ)(?!\w)'), near): k = .6
        if re.search(norm('bất ngờ|đột ngột|giật mình'), head) and act['id'] != 'startle': k = max(k, 1.1)
        t = next(((x, y) for s, e, x, y in reversed(marks) if s < a and not any(s2 > s and s2 < a for s2, *_ in marks if s2 != s)), None); mid = [s for s, *_ in marks if s < a]
        t = next(((x, y) for s, e, x, y in marks if mid and s == max(mid)), None); ln = next((v for s, e, v in lens if a-22 < s < nxt), None); st = next((v for s, e, v in at if prv-1 <= s < a or b <= s < b+14), None)
        bt = dict(action=act['id'], intensity=round(k, 2), want=ln or act['seconds'], text=clean[a:b].strip().replace('§', ''), pos=a)
        if d: bt['direction'] = d
        if act['id'] == 'speak': bt['words'] = said[min(sum(x['action'] == 'speak' for x in beats), len(said)-1)] if said else ''
        if t: bt['window'] = t
        if ln: bt['fixed'] = True
        if st is not None: bt['at'] = st
        beats.append(bt)
    beats = [b for b in beats if not (b['action'] == 'speak' and not b.get('words'))] if said else beats
    left = re.sub(r'§nói§', '', ''.join(c if not used[i] else '|' for i, c in enumerate(clean))); skip = set(norm(lx['filler']).split())
    for piece in re.split(norm(r'[|,.;:!?\n]|(?<!\w)(?:rồi|sau đó|tiếp theo|và|xong|cuối cùng)(?!\w)'), left):
        w = [x for x in re.findall(r'\w+', piece) if x not in skip and not x.isdigit()]
        if len(w) >= 2: warn.append(f'Chưa hiểu đoạn: "{" ".join(piece.split())}"')
    if cannot and view: 
        for c in cannot: warn.append(f'KHÔNG LÀM ĐƯỢC "{c["text"]}": {c["why"]}')
    if not beats: raise Fail('Không nhận ra động tác nào làm được trong câu này. '+' '.join(warn))
    for i in range(len(beats)-2, -1, -1):      # "giật mình né": one move, not two
        if beats[i]['action'] == 'startle' and beats[i+1]['action'] == 'dodge' and beats[i].get('window') == beats[i+1].get('window'): beats[i+1]['intensity'] = max(1.1, beats[i+1]['intensity']); beats[i+1]['text'] = beats[i]['text']+', '+beats[i+1]['text']; del beats[i]
    sp = [b for b in beats if b['action'] == 'speak']
    for b, n in zip(sp, speech): b['want'] = n; b['fixed'] = b['rigid'] = True
    # lay the beats on the timeline
    if any('window' in b for b in beats):
        for w in {b.get('window') for b in beats}:
            g = [b for b in beats if b.get('window') == w]
            if w is None: continue
            rg = sum(b['want'] for b in g if b.get('rigid')); tot = sum(b['want'] for b in g if not b.get('rigid')) or 1; room = max(.3*len(g), w[1]-w[0]-rg); t = w[0]
            for b in g: b['start'] = t; t += b['want'] if b.get('rigid') else b['want']/tot*room; b['end'] = t
            if t > w[1]+.25: warn.append(f'Lời thoại dài hơn đoạn {w[0]:g}–{w[1]:g} giây, các động tác sau bị lùi lại')
        free = [b for b in beats if 'start' not in b]; end = max(b['end'] for b in beats if 'end' in b)
        for b in free: b['start'] = end; end += b['want']; b['end'] = end
    else:
        soft = [b for b in beats if b['action'] in lx['stretch'] and not b.get('fixed')]; hard = sum(b['want'] for b in beats if b not in soft); room = seconds-hard; sw = sum(b['want'] for b in soft)
        ks = max(.35, room/sw) if sw else 1; tot = hard+sw*ks; kh = seconds/tot if (tot > seconds or not soft) else 1; kh = min(kh, 1.6); t = 0.
        for b in beats:
            n = b['want']*(1 if b.get('rigid') else (ks if b in soft else 1)*kh); b['start'] = t; t += n; b['end'] = t
        if kh < .6: warn.append(f'Nhiều động tác so với {seconds:g} giây, mỗi động tác sẽ rất ngắn')
    for b in beats:
        if 'at' in b: n = b['end']-b['start']; b['start'], b['end'] = b['at'], b['at']+n
        b['start'], b['end'] = round(min(b['start'], seconds), 3), round(min(b['end'], seconds), 3)
        for k in ('want', 'window', 'pos', 'fixed', 'rigid', 'at'): b.pop(k, None)
    for p, q in zip(beats, beats[1:]):         # eyes leave for the camera while the body is still settling
        if q['action'] == 'look_camera' and p['action'] in ('dodge', 'lean', 'play', 'watch') and p['end']-p['start'] > .8: q['start'] = round(q['start']-.22, 3); q['end'] = round(q['end']-.14, 3); i = beats.index(q)+1; (beats[i].__setitem__('start', round(beats[i]['start']-.14, 3)) if i < len(beats) else None)
    out = [b for b in beats if b['end']-b['start'] > .05]
    for b in beats:
        if b not in out: warn.append(f'"{b["text"]}" rơi ngoài {seconds:g} giây nên không dựng')
    return dict(version=1, text=raw, seconds=seconds, view=view, direction_ref=direction_ref, beats=sorted(out, key=lambda b: b['start']), unsupported=cannot, warnings=warn)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('text'); p.add_argument('--seconds', type=float, default=10); p.add_argument('--view', default='bust', choices=['bust', 'full']); p.add_argument('--direction-ref', default='viewer', choices=['viewer', 'character']); a = p.parse_args()
    try: print(json.dumps(understand(a.text, a.seconds, a.view, direction_ref=a.direction_ref), ensure_ascii=False, indent=1))
    except Fail as e: print('LỖI:', e, file=sys.stderr); sys.exit(3)
