// Adapted from hoathinh/modules/wuxia/hinh/nhan-vat/{xuong2,ban-tay}.js
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const D2 = Math.PI / 180, NG = [{ z: .0850, y: .0285, l: [.0385, .0245, .0200], r: .0098 }, { z: .0885, y: .0098, l: [.0425, .0275, .0210], r: .0100 }, { z: .0855, y: -.0088, l: [.0395, .0260, .0205], r: .0095 }, { z: .0780, y: -.0262, l: [.0305, .0195, .0180], r: .0084 }], CAI = { goc: [.0075, .0235, .0175], l: [.0400, .0290, .0235], r: .0122 };
export const GIOI_HAN = { than_gap: [-32, 62], than_xoay: 42, than_nghieng: 30, dau_gap: [-48, 42], dau_xoay: 72, dau_nghieng: 36, khuyu: [32, 176], goi: [28, 178], co_chan: [-55, 30], ngon_chan: [-20, 62], co_tay_gap: 72, co_tay_nghieng: 34, cang_tay: 88 };
export const DOT = [0, .042, .084, .126, .168, .214, .268, .328, .396, .483]; const GAP = [0, .17, .36, .54, .69, .80, .88, .94, .98, 1], XOAY = [0, .03, .07, .12, .20, .33, .50, .69, .87, 1], NGH = [0, .18, .36, .52, .66, .77, .86, .93, .98, 1];
export function kepThan(P) { const g = GIOI_HAN, sr = [...P.sr], hr = [...P.hr], hd = [...P.hd]; const X = g.than_xoay * D2, du = sr[1] > X ? sr[1] - X : sr[1] < -X ? sr[1] + X : 0; sr[1] -= du; hr[1] += du; const a = g.than_gap[0] * D2, b = g.than_gap[1] * D2, dg = sr[0] > b ? sr[0] - b : sr[0] < a ? sr[0] - a : 0; sr[0] -= dg; hr[0] += dg * .8; const n = g.than_nghieng * D2, dn = sr[2] > n ? sr[2] - n : sr[2] < -n ? sr[2] + n : 0; sr[2] -= dn; hr[2] += dn * .8; hd[0] = cl(hd[0], g.dau_gap[0] * D2, g.dau_gap[1] * D2); hd[1] = cl(hd[1], -g.dau_xoay * D2, g.dau_xoay * D2); hd[2] = cl(hd[2], -g.dau_nghieng * D2, g.dau_nghieng * D2); return { ...P, sr, hr, hd }; }
export const GIOI_HAN_TAY = { goc: [-18, 90], giua: [0, 105], dau: [0, 72], xoe: [-14, 14], cai: [[-8, 58], [-12, 48], [0, 58], [-8, 72], [0, 62]] };
const g4 = (a, b, c, x = [3, 1, -2, -5]) => [0, 1, 2, 3].map(i => [a[i] ?? a, b[i] ?? b, c[i] ?? c, x[i]]);
// dáng tay: tên cũ giữ nguyên nghĩa, thêm dáng mới
export const DANG_TAY = {
  dat: { n: g4([10, 12, 14, 18], [16, 18, 20, 22], [9, 10, 11, 12], [5, 1, -3, -7]), c: [34, 0, 8, 8, 24] },
};
const kep = (v, [a, b]) => cl(v, a, b);
export const kepTay = h => ({ n: h.n.map(([a, b, c, x]) => [kep(a, GIOI_HAN_TAY.goc), kep(b, GIOI_HAN_TAY.giua), Math.min(kep(c, GIOI_HAN_TAY.dau), kep(b, GIOI_HAN_TAY.giua) * .78 + 8), kep(x, GIOI_HAN_TAY.xoe) * (1 - .9 * cl(a / 70))]), c: h.c.map((v, i) => kep(v, GIOI_HAN_TAY.cai[i])) });
// —— dãy khớp một ngón: [gốc, khớp 2, khớp 3, đầu ngón] và hướng từng đốt ——
export function dayNgon(i, [a, b, c, x]) { const q = NG[i], P = [[0, q.y, q.z]], H = []; let g = 0; const sx = Math.sin(x * D2), cx = Math.cos(x * D2); [a, b, c].forEach((u, j) => { g += u * D2; const s = Math.sin(g), k = Math.cos(g), d = [s, k * sx, k * cx]; H.push(d); const p = P[j]; P.push([p[0] + d[0] * q.l[j], p[1] + d[1] * q.l[j], p[2] + d[2] * q.l[j]]); }); return { P, H, r: q.r }; }
export { NGH };
