#!/usr/bin/env python3
"""Writes co-driver lines (macOS `say`) for every pace note into Build_Data/voice and links file names in stage.json."""
import json, os, subprocess, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); D = R + '/Build_Data/voice'; os.makedirs(D, exist_ok=True); V = os.environ.get('VOICE', 'Daniel')
st = json.load(open(R + '/Content/StageData/stage.json')); W = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}; DW = {-1: 'left', 1: 'right'}
notes = sorted([dict(n, c=0) for n in st['notes']] + [dict(s=c['s'], e=c['s'] + 12, c=2 if c['jump'] else 1) for c in st['crests']], key=lambda n: n['s'])
def words(n): 
    if n['c']: return 'jump!' if n['c'] == 2 else 'over crest'
    return (f"hairpin {DW[n['dir']]}" if n['sev'] == 0 else f"{DW[n['dir']]} {W[n['sev']]}") + (' ' + n['mod'] if n['mod'] else '')
lines = {f'n{i:02d}': words(n) for i, n in enumerate(notes)}
for i, n in enumerate(notes):
    if i + 1 < len(notes):
        gap = notes[i + 1]['s'] - n['e']
        if gap < 35 : lines[f'n{i:02d}'] += ', into'
        elif gap > 70: lines[f'n{i:02d}'] += f', {int(gap // 10 * 10) if gap < 100 else int(gap // 50 * 50)}'
lines |= dict(c5='five', c4='four', c3='three', c2='two', c1='one', go='go! go! go!', finish='And finish! Well done.', fast='Good. We are up on the split.', slow='We are losing time, push!', ouch0='Careful!', ouch1='Oh, that was a big one!', punct='Puncture! Puncture!', retire="That's it, we're out. Car is done.", reset="Okay, back on the road.")
if '--dry' in sys.argv: print(lines); sys.exit()
for k, t in lines.items():
    subprocess.run(['say', '-v', V, '-r', '215', '-o', f'{D}/{k}.aiff', t], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{D}/{k}.aiff', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,highpass=f=280,lowpass=f=4200,acompressor=threshold=-20dB:ratio=5:makeup=6,acrusher=bits=10:mix=0.18,volume=1.6,alimiter=limit=0.9', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', f'{D}/{k}.wav'], check=True); os.remove(f'{D}/{k}.aiff')
print(len(lines), 'lines')
