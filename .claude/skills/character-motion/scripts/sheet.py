#!/usr/bin/env python3
"""Contact sheet with time stamps, read back from the finished video."""
import argparse, subprocess, json, cv2, numpy as np
def frames(f, times):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', f], capture_output=True, text=True).stdout)['streams'][0]; w, h = r['width'], r['height']; a, b = map(int, r['r_frame_rate'].split('/')); fps = a/b
    want = {round(t*fps) for t in times}; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL); out = {}; i = 0
    while (q := p.stdout.read(w*h*3)) and len(q) == w*h*3:
        if i in want: out[i] = np.frombuffer(q, np.uint8).reshape(h, w, 3).copy()
        i += 1
    p.wait(); return [(t, out[round(t*fps)]) for t in times if round(t*fps) in out]
def sheet(f, times, out, cols=4, width=480, crop=None):
    T = []
    for t, im in frames(f, times):
        if crop: x, y, w, h = crop; im = im[y:y+h, x:x+w]
        im = cv2.resize(im, (width, round(im.shape[0]*width/im.shape[1])), interpolation=cv2.INTER_AREA).copy(); cv2.rectangle(im, (0, 0), (86, 24), (0, 0, 0), -1); cv2.putText(im, f'{t:.2f}s', (6, 18), 0, .55, (255, 255, 255), 1, cv2.LINE_AA); T.append(im)
    while len(T) % cols: T.append(np.zeros_like(T[0]))
    cv2.imwrite(str(out), np.vstack([np.hstack(T[i:i+cols]) for i in range(0, len(T), cols)]), [1, 90])
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('out'); p.add_argument('--times', required=True); p.add_argument('--cols', type=int, default=4); p.add_argument('--width', type=int, default=480); p.add_argument('--crop'); a = p.parse_args()
    sheet(a.video, [float(x) for x in a.times.split(',')], a.out, a.cols, a.width, [int(v) for v in a.crop.split(',')] if a.crop else None)
