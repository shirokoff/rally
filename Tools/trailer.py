#!/usr/bin/env python3
"""Tools/.venv/bin/python Tools/trailer.py preview|record|sound|cut : the trailer, shot by shot, from the running game.
record = every frame at a fixed 60 fps on Ultra (slower than real time), sound = the same shots again in real time, cut = Saved/Trailer/ApexRally_trailer.mp4"""
import os, sys, subprocess, glob, shutil
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); MV = R + '/Saved/Movie'; OUT = R + '/Saved/Trailer'
TV = lambda *a: 'tv ' + ' '.join(map(str, a))
SHOTS = [   # name, set-up, run-in seconds, length
    ('a_menu', 'hud 0;menu', 2.0, 4.0),
    ('b_hairpin', 'hud 0;demo 0.97;wait 1.6;go 1548 26;' + TV(1626, -8.6, 4.0, 44), .8, 4.4),
    ('c_chase', 'hud 1;demo 0.95;wait 1.6;go 380 28;cam 0', .9, 4.6),
    ('d_jump', 'hud 0;demo 0.97;wait 1.6;go 2290 30;' + TV(2398, 3.6, 1.2, 40), 2.4, 2.4),
    ('e_cockpit', 'hud 1;demo 0.95;wait 1.6;go 5290 26;cam 2', .8, 4.8),
    ('f_left', 'hud 0;demo 0.97;wait 1.6;go 2868 22;' + TV(2925, -4.6, 3.6, 52), .8, 4.0),
    ('g_high', 'hud 1;demo 0.95;wait 1.6;go 4500 25;cam 1', .9, 5.0),
    ('h_jump', 'hud 0;demo 0.95;wait 1.6;go 5290 26;' + TV(5398, -3.6, 1.1, 46), 2.4, 2.8),
    ('i_bonnet', 'hud 1;demo 0.97;wait 1.6;go 3750 31;cam 3', .9, 3.8),
    ('j_crash', 'hud 0;demo 0.95;wait 1.6;go 1535 31;cam 0;manual;key W 1', .8, 3.0),
    ('jj_damage', 'hud 1;key W 0;demo 0.9;wait 1.6;go 3900 24;cam 0;hit 13 -200 70 90;hit 11 -60 -95 60;hit 9 190 60 50', 1.0, 4.2),
    ('k_finish', 'hud 1;demo 0.97;wait 1.6;go 6325 31;cam 0', .9, 4.4),
    ('l_end', 'hud 0;menu', 2.0, 4.0)]
def run(res, pre, mark, end, gfx, log, only=None):
    s = f'wait 25;gfx {gfx};{pre}'
    for n, setup, lead, ln in SHOTS:
        if only and n[0] not in only: continue
        s += f'{setup};wait {lead};{mark(n)};wait {ln};{end(n)};wait .3;'
    subprocess.run([R + '/Tools/play.sh', '-windowed', f'-ResX={res[0]}', f'-ResY={res[1]}', '-unattended', f'-RallyScript={s}quit', '-log'], stdout=open(log, 'w'), stderr=subprocess.STDOUT)
what = sys.argv[1]; only = sys.argv[2] if len(sys.argv) > 2 else None
if what in ('preview', 'record'):
    os.makedirs(MV, exist_ok=True)
    for f in glob.glob(MV + '/*.png'):
        if not only or os.path.basename(f)[0] in only: os.remove(f)
    run((960, 540) if what == 'preview' else (2560, 1440), 'fixed 60;', lambda n: 'dump ' + n, lambda n: 'dump', 1 if what == 'preview' else 2, '/tmp/rally_trailer.log', only)
    for n, *_ in SHOTS: print(n, len(glob.glob(f'{MV}/{n}_*.png')))
if what == 'sound': run((960, 540), '', lambda n: 'rec 1', lambda n: 'rec 0 tr_' + n, 0, '/tmp/rally_trailer_snd.log', only); print(sorted(os.path.basename(x) for x in glob.glob(R + '/Saved/Shots/tr_*.wav')))
if what == 'cut':
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(OUT, exist_ok=True); F = lambda n, s: ImageFont.truetype(f'{R}/SourceAssets/fonts/{n}.ttf', s)
    def card(path, big, small):
        im = Image.new('RGBA', (2560, 1440), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i in range(760): d.line([(0, i), (2560, i)], fill=(0, 0, 0, int(110 * (1 - i / 760))))
        d.text((1280, 330), big, font=F('Barlow-BlackItalic', 250), fill=(255, 255, 255, 255), anchor='mm'); w = d.textlength(big, font=F('Barlow-BlackItalic', 250)); d.polygon([(1280 - w / 2, 475), (1280 + w / 2 + 10, 475), (1280 + w / 2, 487), (1280 - w / 2 - 10, 487)], fill=(225, 30, 38, 255)); d.text((1280, 545), small, font=F('BarlowSemiCondensed-SemiBold', 66), fill=(255, 255, 255, 235), anchor='mm'); im.save(path)
    card(OUT + '/t1.png', 'APEX RALLY', 'MOUNTAIN STAGES'); card(OUT + '/t2.png', 'APEX RALLY', 'SS07  RIDGE CLIMB'); parts = []
    for n, *_ in SHOTS:
        N = len(glob.glob(f'{MV}/{n}_*.png')) - 2; L = N / 60; o = f'{OUT}/{n}.mov'; t = {'a_menu': 't1', 'l_end': 't2'}.get(n); parts.append(o)
        v = '[0:v]format=gbrp[b];' + (f'[2:v]format=rgba,fade=in:st=0.7:d=0.6:alpha=1[t];[b][t]overlay=format=gbrp:shortest=1' if t else '[b]null') + (',fade=in:d=0.7' if t == 't1' else f',fade=out:st={L - .9}:d=0.9' if t == 't2' else '') + ',scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]'
        a = f'[1:a]aresample=48000,apad,atrim=0:{L},afade=in:d=0.04,afade=out:st={L - (.9 if t == "t2" else .06)}:d={.9 if t == "t2" else .06}[a]'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '60', '-i', f'{MV}/{n}_%05d.png', '-i', f'{R}/Saved/Shots/tr_{n}.wav'] + (['-loop', '1', '-framerate', '60', '-i', f'{OUT}/{t}.png'] if t else []) + ['-filter_complex', v + ';' + a, '-map', '[v]', '-map', '[a]', '-t', str(L), '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'pcm_s16le', o], check=True)
    open(OUT + '/list.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts)); full = OUT + '/ApexRally_trailer.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', OUT + '/list.txt', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', full], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', full, '-vf', 'scale=1920:1080:flags=lanczos', '-c:v', 'libx264', '-crf', '21', '-preset', 'slow', '-c:a', 'copy', '-movflags', '+faststart', OUT + '/ApexRally_trailer_1080p.mp4'], check=True)
    for p in parts + [OUT + '/list.txt', OUT + '/t1.png', OUT + '/t2.png']: os.remove(p)
