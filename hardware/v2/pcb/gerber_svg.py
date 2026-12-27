#!/usr/bin/env python3
"""Draw the exported Gerber files, so the picture shows what the factory gets:  python3 gerber_svg.py top|bottom|in1|in2 out.svg"""
import math, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); Z = zipfile.ZipFile(HERE + '/fab/Saffron_Grow_Controller_v2_gerber.zip'); W, H = 115, 90
f = lambda v: f'{v:.3f}'.rstrip('0').rstrip('.')


def layer(ext):
    """one Gerber file as SVG shapes that take their colour from the group"""
    t = Z.read(next(n for n in Z.namelist() if n.endswith(ext))).decode(); mac = {m[1]: m[2] for m in re.finditer(r'%AM(\w+)\*(.*?)%', t, re.S)}; ap = {}; out = []; cur = None; x = y = 0; mode = 1; reg = None; path = []; w = 0
    for m in re.finditer(r'%ADD(\d+)(\w+),?([^*]*)\*%', t): ap[m[1]] = (m[2], [float(v) for v in m[3].split('X') if v])
    t = re.sub(r'%.*?%', '', t, flags=re.S)
    def flush():
        nonlocal path
        if len(path) > 1: out.append(f'<path d="M{" ".join(path)}" fill="none" stroke="currentColor" stroke-width="{f(w)}"/>')
        path = []
    def flash(x, y):
        k, p = ap[cur]
        if k == 'C': out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(p[0] / 2)}" fill="currentColor"/>')
        elif k in 'RO': out.append(f'<rect x="{f(x - p[0] / 2)}" y="{f(y - p[1] / 2)}" width="{f(p[0])}" height="{f(p[1])}" rx="{f(min(p) / 2 if k == "O" else 0)}" fill="currentColor"/>')
        elif k == 'RoundRect': r, x1, y1, x2, y2 = p[:5]; X, Y = max(abs(x1), abs(x2)) + r / 2, max(abs(y1), abs(y2)) + r / 2; out.append(f'<rect x="{f(x - X)}" y="{f(y - Y)}" width="{f(2 * X)}" height="{f(2 * Y)}" rx="{f(r / 2)}" fill="currentColor"/>')
        elif k in mac:
            for prim in mac[k].split('*'):
                v = prim.split(',')
                if v[0] == '4': n = int(v[2]); q = [float(c) for c in v[3:3 + 2 * n + 2]]; out.append('<polygon points="' + ' '.join(f'{f(x + q[i])},{f(y + q[i + 1])}' for i in range(0, len(q), 2)) + '" fill="currentColor"/>')
    for c in t.split('*'):
        c = c.strip()
        if c.startswith('G04') or not c: continue
        if c == 'G36': flush(); reg = []; continue
        if c == 'G37': out.append(f'<path d="{" ".join(reg)}Z" fill="currentColor" fill-rule="evenodd"/>'); reg = None; continue
        if m := re.match(r'(?:G54)?D(\d\d+)$', c): flush(); cur = m[1]; w = ap[cur][1][0] if ap[cur][1] else 0; continue
        if m := re.match(r'G0?([123])(?!\d)', c): mode = int(m[1])
        m = re.search(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])$', c)
        if not m: continue
        nx, ny = int(m[1]) / 1e5 if m[1] else x, int(m[2]) / 1e5 if m[2] else y; d = m[5]
        if d == '3': flush(); flash(nx, ny)
        elif d == '2':
            if reg is not None: reg.append(('Z' if reg else '') + f'M{f(nx)} {f(ny)}')
            else: flush(); path = [f'{f(nx)} {f(ny)}']
        else:
            if mode == 1: s = f'L{f(nx)} {f(ny)}'
            else:
                i, j = int(m[3] or 0) / 1e5, int(m[4] or 0) / 1e5; r = math.hypot(i, j); a0, a1 = math.atan2(-j, -i), math.atan2(ny - y - j, nx - x - i); da = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
                if math.hypot(nx - x, ny - y) < 1e-4: s = f'A{f(r)} {f(r)} 0 1 {int(mode == 3)} {f(x + 2 * i)} {f(y + 2 * j)}A{f(r)} {f(r)} 0 1 {int(mode == 3)} {f(nx)} {f(ny)}'
                else: s = f'A{f(r)} {f(r)} 0 {int(da > math.pi)} {int(mode == 3)} {f(nx)} {f(ny)}'
            (reg if reg is not None else path).append(s)
        x, y = nx, ny
    flush(); return '\n'.join(out)


def drills():
    s = ''
    for n in ('Drill_PTH_Through.DRL', 'Drill_NPTH_Through.DRL'):
        tools, t = {}, 0
        for l in Z.read(n).decode().splitlines():
            if m := re.match(r'T(\d+)C([\d.]+)', l): tools[m[1]] = float(m[2])
            elif m := re.match(r'T(\d+)$', l): t = tools[m[1]]
            elif m := re.match(r'X([-\d.]+)Y([-\d.]+)(?:G85X([-\d.]+)Y([-\d.]+))?', l): s += f'<path d="M{m[1]} {m[2]}L{m[3] or m[1]} {m[4] or m[2]}" stroke="#fff" stroke-width="{t}" stroke-linecap="round"/>'
    return s


def board(side):
    g = lambda ext, col, op=1: f'<g color="{col}" opacity="{op}" stroke-linecap="round" stroke-linejoin="round">{layer(ext)}</g>'
    body = f'<rect width="{W}" height="{H}" rx="2" fill="#0b3d2e"/>'
    if side == 'top': body += g('.GTL', '#2a7d57') + g('.GTS', '#d9b45b') + drills() + g('.GTO', '#ffffff')
    elif side == 'bottom': body += g('.GBL', '#2a7d57') + g('.GBS', '#d9b45b') + drills() + g('.GBO', '#ffffff')
    else: body += g('.G1' if side == 'in1' else '.G2', '#c98a3d') + drills()
    flip = f'translate({W + 1} {H + 1}) scale(-1 -1)' if side == 'bottom' else f'translate(1 {H + 1}) scale(1 -1)'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W + 2} {H + 2}" width="{(W + 2) * 16}" height="{(H + 2) * 16}"><rect width="100%" height="100%" fill="#fff"/><g transform="{flip}">{body}</g></svg>'


if __name__ == '__main__': open(sys.argv[2], 'w').write(board(sys.argv[1]))
