# Round 2 assembly: chained hard cuts, longer dissolves only between places/times, no freeze frames,
# narration as a continuous track (may spill into the next shot), narration ~3 dB quieter.
import json, subprocess, sys, os, concurrent.futures as cf
SRC = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}       # {"7": "ai/vid/shot07.mp4", ...}
TAG = sys.argv[2] if len(sys.argv) > 2 else 'r2'
MUS = 'ai/aud/music_b.mp3'; FONT = 'ai/fonts/Lobster.ttf'
D = {int(k): x for k, x in json.load(open('ai/aud/gemini_durations.json')).items()}
# transition after shot i: seconds of dissolve (0 = cut)
TR = {1: 1.0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 1.5, 7: 0, 8: 1.0, 9: 1.0, 10: 0, 11: 0, 12: 0, 13: 0, 14: 1.0, 15: 1.0, 16: 1.0, 17: 1.2}
NV = 1.15; MV = 0.55
def run(a): subprocess.run(a, check=True)
def src(i): return SRC.get(str(i), f'ai/vid2/shot{i:02d}.mp4')
F, L = {}, {}
for i in range(1, 19):
    din = TR.get(i - 1, 0)
    lead = 1.0 if i == 1 else 0.4 + din / 2
    need = lead + D[i] + 0.6
    F[i] = min(1.2, max(1.0, need / 8.0))
    L[i] = 8.0 * F[i]
L[18] = max(L[18], 0.4 + 0.5 + D[18] + 0.6 + 3.0)
def prep(i):
    f = F[i]
    vf = f'scale=1280:720,fps=24'
    if f > 1.01: vf += f',setpts={f:.4f}*PTS,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
    vf += f',tpad=stop_mode=clone:stop_duration=6,trim=duration={L[i]:.3f},setpts=PTS-STARTPTS,format=yuv420p'
    if i == 1:
        vf += (f",drawtext=fontfile={FONT}:text='Принцесса Лили':fontsize=96:fontcolor=white:borderw=6:bordercolor=0xE0568F:x=(w-tw)/2:y=40:alpha='if(lt(t,0.3),0,if(lt(t,1),(t-0.3)/0.7,if(lt(t,4.5),1,if(lt(t,5.3),(5.3-t)/0.8,0))))'"
               f",drawtext=fontfile={FONT}:text='и Звёздный бал':fontsize=64:fontcolor=0xFFE066:borderw=5:bordercolor=0x7A5CC7:x=(w-tw)/2:y=150:alpha='if(lt(t,0.6),0,if(lt(t,1.3),(t-0.6)/0.7,if(lt(t,4.5),1,if(lt(t,5.3),(5.3-t)/0.8,0))))'")
    if i == 18:
        s = L[i] - 3.4
        vf += f",drawtext=fontfile={FONT}:text='Конец':fontsize=120:fontcolor=0xFFE066:borderw=7:bordercolor=0xE0568F:x=(w-tw)/2:y=60:alpha='if(lt(t,{s}),0,min(1,(t-{s})/0.8))',fade=t=out:st={L[i]-1.2:.2f}:d=1.2"
    if i == 1: vf += ',fade=t=in:d=0.8'
    out = f'ai/vid2/p{i:02d}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-i', src(i), '-vf', vf, '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', out])
    return i
PREP = [int(x) for x in os.environ['PREP'].split(',')] if os.environ.get('PREP') else list(range(1, 19))
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(prep, [i for i in PREP if 1 <= i <= 18]))
for i in range(1, 19):  # use the real clip lengths for the timeline
    L[i] = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'ai/vid2/p{i:02d}.mp4'], capture_output=True, text=True).stdout)
# timeline
T = {1: 0.0}; acc = L[1]
for i in range(2, 19):
    d = TR[i - 1]; T[i] = acc - d; acc = T[i] + L[i]
total = acc
# narration placement
S = {}; prev_end = 0
for i in range(1, 19):
    lead = 1.0 if i == 1 else 0.4 + TR[i - 1] / 2
    S[i] = max(T[i] + lead, prev_end + 0.35); prev_end = S[i] + D[i]
    spill = prev_end - (T[i] + L[i])
    print(f'shot {i:2d} start {T[i]:6.2f} len {L[i]:5.2f} f {F[i]:.2f} narr {S[i]:6.2f}-{prev_end:6.2f} spill {spill:+.2f}')
print('total', round(total, 2))
inp, fc = [], []
for i in range(1, 19): inp += ['-i', f'ai/vid2/p{i:02d}.mp4']
for i in range(1, 19): fc.append(f'[{i-1}:v]settb=AVTB,setpts=PTS-STARTPTS[s{i}]')
prev = 's1'; cur = L[1]
for i in range(2, 19):
    d = TR[i - 1]; o = f'v{i}'
    if d > 0: fc.append(f'[{prev}][s{i}]xfade=transition=fade:duration={d}:offset={cur - d:.3f}[{o}]'); cur = cur - d + L[i]
    else: fc.append(f'[{prev}][s{i}]concat=n=2:v=1:a=0,settb=AVTB[{o}]'); cur += L[i]
    prev = o
for i in range(1, 19): inp += ['-i', f'ai/aud/gemini_{i:02d}.wav']
inp += ['-i', MUS]
na = []
for i in range(1, 19):
    ms = int(S[i] * 1000); fc.append(f'[{18+i-1}:a]aresample=48000,adelay={ms}|{ms},volume={NV}[n{i}]'); na.append(f'[n{i}]')
fc.append(''.join(na) + f'amix=inputs=18:normalize=0,apad,atrim=duration={total:.3f}[narr]')
fc.append('[narr]asplit=2[narrA][narrB]')
fc.append(f'[36:a]aresample=48000,apad,atrim=duration={total:.3f},volume={MV},afade=t=in:d=1.5,afade=t=out:st={total-4:.2f}:d=4[mus]')
fc.append('[mus][narrB]sidechaincompress=threshold=0.04:ratio=4:attack=120:release=900[duck]')
fc.append('[duck][narrA]amix=inputs=2:normalize=0,alimiter=limit=0.95[aout]')
run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', f'[{prev}]', '-map', '[aout]',
     '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'ai/multfilm_{TAG}.mp4'])
print('done', f'ai/multfilm_{TAG}.mp4')
