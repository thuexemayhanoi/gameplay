"""Từ mốc của màn game và mốc từng tiếng, ghi kịch bản cử động cho nữ streamer (đúng định dạng motion/render.mjs).
  python3 game/moc-cu-dong.py <moc.json> <loi-moc.json> <ra.json>"""
import json, sys
M, L = (json.load(open(f)) for f in sys.argv[1:3])
ev = [[0.55, 'nod'], [1.45, 'mouse'], [1.6, 'click'], [1.78, 'key']]
ev += [[round(t + .02, 2), 'key2'] for t in M['nhay']]                                  # mỗi cú nhảy một lần gõ phím nhảy
ev += [[round(t + .05, 2), 'key'] for t in (3.72, 4.6, 5.5, 6.35, 7.25, 10.5, 11.4, 14.62, 15.2, 15.8, 16.4)]   # đổi hướng chạy
ev += [[t, 'mouse'] for t in (2.2, 5.0, 8.3, 12.3, 13.7, 17.9, 20.0)] + [[M['hatTeo'] + .1, 'nod'], [6.5, 'lean'], [7.9, 'nod'], [12.0, 'nod'], [13.9, 'lean'], [15.5, 'lean'], [18.0, 'nod'], [18.5, 'nod'], [M['sap'] + .15, 'nod'], [20.3, 'lean'], [22.0, 'nod'], [22.9, 'lean']]
json.dump({'seconds': M['giay'], 'mouth': [549, 194], 'tu': [w for l in L for w in l['tu']], 'events': sorted(ev)}, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
