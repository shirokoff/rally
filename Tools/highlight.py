#!/usr/bin/env python3
"""Tools/.venv/bin/python Tools/highlight.py preview|record|sound|cut [shot letters] : the half-minute highlight film, cut to Tools/highlight_music.py.
The music runs at 150 BPM, so one beat is exactly 24 frames at 60 fps and every cut lands on a beat."""
import os, sys, subprocess, glob
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); MV = R + '/Saved/Movie'; OUT = R + '/Saved/Trailer'; BEAT = 24
j = lambda *a: ' '.join(map(str, a))
tv = lambda *a: 'cam 0;' + j('tv', *a)                          # stage metre, metres right, metres up, fov
rig = lambda a, b, at, f0, f1, d, stop=4: j('rig', *a, *b, *at, f0, f1, d, stop)          # from / to: degrees from the nose, cm out, cm up
drone = lambda a, b, f0, f1, d: j('drone', *a, *b, 0, 0, 60, f0, f1, d, 0)                 # from / to: metres ahead, right, up
at = lambda s, v, pace=.97: f'demo {pace};wait 1.6;go {s} {v}'
SHOTS = [   # name, set-up, run-in s, beats, speed, [(beat, command)]
    ('a_menu', 'hud 1;menu', 2.5, 8, 1, [(2, 'pick 1'), (3, 'pick 1'), (5, 'pick -1'), (6, 'pick -1')]),
    ('b_grid', 'hud 0;start;' + rig((62, 520, 42), (18, 400, 58), (60, 0, 62), 38, 34, 2.6, 2.8), 1.0, 4, 1, []),
    ('c_ready', 'hud 1;start;cam 2;wait 1;count 2.5', .8, 4, 1, []),
    ('d_launch', 'hud 0;demo 1;count 1.25;' + rig((122, 340, 38), (150, 440, 60), (-60, 30, 50), 54, 48, 2.8, 5), 1.15, 4, 1, []),
    ('e_hairpin', 'hud 0;' + at(1548, 26) + ';' + tv(1626, -8.6, 2.6, 40), 2.5, 4, 1, []),
    ('f_wheel', 'hud 0;' + at(640, 27) + ';' + rig((108, 215, 48), (96, 235, 40), (128, 70, 42), 50, 50, 2, 4), .8, 4, 1, []),
    ('g_drone', 'hud 0;' + at(3560, 30) + ';' + drone((20, 2.5, 1.6), (9, -1.5, 3.2), 46, 58, 2.6), 1.0, 4, 1, []),
    ('h_cockpit', 'hud 0;' + at(2850, 27) + ';cam 2', 2.0, 4, 1, []),
    ('i_chase', 'hud 1;' + at(2070, 27) + ';cam 0', 1.3, 4, 1, []),
    ('j_side', 'hud 0;' + at(3600, 29) + ';' + rig((-115, 430, 55), (-62, 400, 60), (0, 0, 60), 56, 60, 2.6, 0), 1.0, 4, 1, []),
    ('k_jump', 'hud 0;cv r.LensFlareQuality 0;' + at(2290, 31) + ';' + tv(2392, 3.4, .8, 30), 2.45, 8, .35, []),
    ('l_slide', 'hud 0;cv r.LensFlareQuality 2;' + at(4515, 26) + ';' + rig((40, 520, 40), (-35, 470, 70), (0, 0, 60), 42, 40, 1.0, 2.8), 2.0, 4, .3, []),
    ('m_pass', 'hud 0;' + at(3290, 31) + ';' + tv(3345, -3.0, .9, 58), 1.55, 2, 1, []),
    ('n_rear', 'hud 0;' + at(2060, 27) + ';' + rig((-160, 330, 30), (-150, 300, 34), (-125, -70, 38), 52, 52, 1.2, 4), 1.2, 2, 1, []),
    ('o_bonnet', 'hud 0;' + at(3750, 31) + ';cam 3', .9, 2, 1, []),
    ('p_crash', 'hud 0;demo 0.95;wait 1.6;go 1535 31;cam 0;manual;key W 1', 1.65, 2, 1, [(1.9, 'key W 0')]),
    ('q_over', 'hud 0;' + at(4530, 25) + ';' + drone((4, 6, 17), (-7, -3, 11), 52, 56, 2.6), 1.0, 4, 1, []),
    ('r_nose', 'hud 0;' + at(3750, 31) + ';' + rig((16, 430, 62), (6, 370, 70), (40, 0, 66), 54, 60, 1.6, 0), 1.0, 2, 1, []),
    ('s_wheelhand', 'hud 0;' + at(5085, 27) + ';cam 2;look -28 -6', .9, 2, 1, []),
    ('t_finish', 'hud 0;' + at(6340, 30) + ';' + tv(6440, 3.2, 1.0, 46), 1.9, 4, 1, []),
    ('u_end', 'hud 0;menu', 2.0, 8, 1, [])]
def run(res, pre, on, off, gfx, log, only):
    s = f'wait 25;exec DisableAllScreenMessages;gfx {gfx};{pre}'
    for n, setup, lead, beats, sp, mid in SHOTS:
        if only and n[0] not in only: continue
        ln = beats * BEAT / 60 * sp + .1 * sp; s += f'{setup};wait {lead};' + (f'slow {sp};' if sp != 1 else '') + on(n) + ';'; t = 0
        for b, c in mid: s += f'wait {b * BEAT / 60 * sp - t};{c};'; t = b * BEAT / 60 * sp
        s += f'wait {ln - t};{off(n)};slow 1;wait .3;'
    subprocess.run([R + '/Tools/play.sh', '-windowed', f'-ResX={res[0]}', f'-ResY={res[1]}', '-unattended', f'-RallyScript={s}quit', '-log'], stdout=open(log, 'w'), stderr=subprocess.STDOUT)
what = sys.argv[1] if len(sys.argv) > 1 else ''; only = sys.argv[2] if len(sys.argv) > 2 else None
if what in ('preview', 'record'):
    os.makedirs(MV, exist_ok=True)
    for f in glob.glob(MV + '/*.png'):
        if not only or os.path.basename(f)[0] in only: os.remove(f)
    run((960, 540) if what == 'preview' else (2560, 1440), 'fixed 60;', lambda n: 'dump ' + n, lambda n: 'dump', 1 if what == 'preview' else 2, '/tmp/rally_highlight.log', only)
    for n, _, _, b, *_ in SHOTS:
        if not only or n[0] in only: print(n, len(glob.glob(f'{MV}/{n}_*.png')), 'of', b * BEAT)
if what == 'preview':
    from PIL import Image, ImageDraw
    row = [s for s in SHOTS if not only or s[0][0] in only]; im = Image.new('RGB', (4 * 480, len(row) * 270))
    for y, (n, _, _, b, *_) in enumerate(row):
        for x in range(4):
            f = f'{MV}/{n}_{2 + int((b * BEAT - 3) * x / 3):05d}.png'
            if os.path.exists(f): im.paste(Image.open(f).convert('RGB').resize((480, 270)), (x * 480, y * 270))
        ImageDraw.Draw(im).text((8, y * 270 + 6), n, fill=(255, 255, 0))
    H = 8 * 270; [im.crop((0, k, 1920, min(im.height, k + H))).save(f'{MV}/sheet{k // H}.jpg') for k in range(0, im.height, H)]
if what == 'sound': run((960, 540), '', lambda n: 'rec 1', lambda n: 'rec 0 hl_' + n, 0, '/tmp/rally_highlight_snd.log', only); print(sorted(os.path.basename(x) for x in glob.glob(R + '/Saved/Shots/hl_*.wav')))

if what == 'cut':
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy.io import wavfile
    from scipy.signal import butter, sosfilt
    os.makedirs(OUT, exist_ok=True); W, H = 2560, 1440; F = lambda n, s: ImageFont.truetype(f'{R}/SourceAssets/fonts/{n}.ttf', s); SR = 48000
    total = sum(s[3] for s in SHOTS) * BEAT; silent = OUT + '/hl_v.mp4'; DROPS = (16, 44, 56, 76)          # beats that get a white flash
    LIFT = dict(p_crash=1.16, r_nose=1.12, t_finish=1.2, m_pass=1.1, n_rear=1.15, h_cockpit=1.08, s_wheelhand=1.12, d_launch=1.06)      # shots in the shade
    title = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(title); big = F('Barlow-BlackItalic', 290); w = d.textlength('APEX RALLY', font=big); d.text((W / 2, 560), 'APEX RALLY', font=big, fill=(255, 255, 255, 255), anchor='mm')
    d.polygon([(W / 2 - w / 2, 722), (W / 2 + w / 2 + 12, 722), (W / 2 + w / 2, 738), (W / 2 - w / 2 - 12, 738)], fill=(225, 30, 38, 255)); d.text((W / 2, 808), 'SS07  RIDGE CLIMB', font=F('BarlowSemiCondensed-SemiBold', 74), fill=(255, 255, 255, 240), anchor='mm')
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', silent], stdin=subprocess.PIPE)
    beat = 0; fx = np.zeros((total * SR // 60 + SR, 2))
    for n, _, _, b, sp, _ in SHOTS:
        lut = np.array([255 * (i / 255) ** (1 / LIFT.get(n, 1)) for i in range(256)]).round().astype(np.uint8)
        for k in range(b * BEAT):
            im = Image.open(f'{MV}/{n}_{k + 2:05d}.png').convert('RGB'); z = 1 + (.045 * np.exp(-k / 5) if 16 <= beat < 76 and sp == 1 else 0) + (.05 * k / (b * BEAT) if n in ('u_end', 'k_jump') else 0)
            if z > 1.0005: a, c = W / 2 * (1 - 1 / z), H / 2 * (1 - 1 / z); im = im.resize((W, H), Image.BICUBIC, box=(a, c, W - a, H - c))      # a small punch-in on every cut
            if n == 'u_end':
                im = Image.blend(im, Image.new('RGB', (W, H)), min(.42, k / 20)); q = 1 + .5 * np.exp(-k / 3.2); a, c = W / 2 * (1 - 1 / q), 640 * (1 - 1 / q); im.paste(*(lambda T: (T, (0, 0), T))(title.resize((W, H), Image.BICUBIC, box=(a, c, a + W / q, c + H / q))))
            x = lut[np.asarray(im)]; g = 0
            if beat in DROPS and k < 9: g = .85 * (1 - k / 9) ** 2
            f = beat * BEAT + k; dim = min(1, f / 40, (total - f) / 50)
            if g or dim < 1: x = np.clip((x * (1 - g) + 255 * g) * dim, 0, 255).astype(np.uint8)
            enc.stdin.write(x.tobytes())
        # the game's own sound, under the music
        sr, y = wavfile.read(f'{R}/Saved/Shots/hl_{n}.wav'); y = y.astype(float) / 32768; y = np.stack([y, y], 1) if y.ndim == 1 else y[:, :2]; m = b * BEAT * SR // 60; y = np.stack([np.interp(np.arange(m) * sr / SR, np.arange(len(y)), y[:, c]) for c in (0, 1)], 1); e = np.minimum(1, np.minimum(np.arange(m), m - np.arange(m)) / 700)[:, None]
        if sp != 1: y = sosfilt(butter(2, 500 / (SR / 2), 'low', output='sos'), y, axis=0)
        rms = np.sqrt((y ** 2).mean()) + 1e-6; i = beat * BEAT * SR // 60; fx[i:i + m] += y * e * min(6, dict(a_menu=.02, u_end=.02, b_grid=.05, c_ready=.09, d_launch=.12, p_crash=.13).get(n, .085) / rms); print(n, round(20 * np.log10(rms), 1), 'dB'); beat += b
    enc.stdin.close(); enc.wait(); L = total * SR // 60; sr, mu = wavfile.read(OUT + '/highlight_music.wav'); fade = np.minimum(1, (L - np.arange(L)) / (SR * 1.0))[:, None]; wavfile.write(OUT + '/hl_a.wav', SR, (np.clip((mu[:L] / 32768 * .72 + fx[:L]) * fade, -1.4, 1.4)).astype(np.float32))
    full = OUT + '/ApexRally_highlight.mp4'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', silent, '-i', OUT + '/hl_a.wav', '-af', 'loudnorm=I=-13:TP=-1.2:LRA=9,aresample=48000', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', full], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', full, '-vf', 'scale=1920:1080:flags=lanczos', '-c:v', 'libx264', '-crf', '21', '-preset', 'slow', '-c:a', 'copy', '-movflags', '+faststart', OUT + '/ApexRally_highlight_1080p.mp4'], check=True); os.remove(silent); os.remove(OUT + '/hl_a.wav')
