import json, subprocess, sys
v = sys.argv[1]
D = {int(k): x for k, x in json.load(open(f'ai/aud/{v}_durations.json')).items()}
X = 0.5; LEAD = {1: 1.0}; FONT = 'ai/fonts/Lobster.ttf'
def run(a): subprocess.run(a, check=True)
L = {}
for i in range(1, 19):
    lead = LEAD.get(i, 0.5)
    L[i] = max(8.0, lead + D[i] + 0.7) + (1.8 if i == 18 else 0)
    f = min(L[i] / 8.0, 1.2)
    vf = f'scale=1280:720,fps=24,setpts={f:.3f}*PTS,tpad=stop_mode=clone:stop_duration=6,trim=duration={L[i]:.3f},format=yuv420p'
    if i == 1:
        vf += (f",drawtext=fontfile={FONT}:text='Принцесса Лили':fontsize=96:fontcolor=white:borderw=6:bordercolor=0xE0568F:x=(w-tw)/2:y=40:alpha='if(lt(t,0.3),0,if(lt(t,1),(t-0.3)/0.7,if(lt(t,4.5),1,if(lt(t,5.3),(5.3-t)/0.8,0))))'"
               f",drawtext=fontfile={FONT}:text='и Звёздный бал':fontsize=64:fontcolor=0xFFE066:borderw=5:bordercolor=0x7A5CC7:x=(w-tw)/2:y=150:alpha='if(lt(t,0.6),0,if(lt(t,1.3),(t-0.6)/0.7,if(lt(t,4.5),1,if(lt(t,5.3),(5.3-t)/0.8,0))))'")
    if i == 18:
        s = L[i] - 3.2
        vf += f",drawtext=fontfile={FONT}:text='Конец':fontsize=120:fontcolor=0xFFE066:borderw=7:bordercolor=0xE0568F:x=(w-tw)/2:y=60:alpha='if(lt(t,{s}),0,min(1,(t-{s})/0.8))',fade=t=out:st={L[i]-1.2:.2f}:d=1.2"
    run(['ffmpeg', '-v', 'error', '-y', '-i', f'ai/vid/shot{i:02d}.mp4', '-vf', vf, '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', f'ai/vid/p{i:02d}.mp4'])
# timeline
T = {}; t = 0.0
for i in range(1, 19): T[i] = t; t += L[i] - X
total = t + X
print('total', round(total, 2), {i: round(L[i], 2) for i in L})
# video xfade chain
inp = []; fc = []
for i in range(1, 19): inp += ['-i', f'ai/vid/p{i:02d}.mp4']
prev = '0:v'; acc = L[1]
for i in range(2, 19):
    off = acc - X; out = f'v{i}'
    fc.append(f'[{prev}][{i-1}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[{out}]')
    prev = out; acc = acc + L[i] - X
# audio: narration
for i in range(1, 19): inp += ['-i', f'ai/aud/{v}_{i:02d}.wav']
inp += ['-i', 'ai/aud/music.mp3']
na = []
for i in range(1, 19):
    d = int((T[i] + LEAD.get(i, 0.5)) * 1000)
    fc.append(f'[{18+i-1}:a]adelay={d}|{d},volume=1.6[n{i}]'); na.append(f'[n{i}]')
fc.append(''.join(na) + f'amix=inputs=18:normalize=0,apad,atrim=duration={total:.3f}[narr]')
fc.append('[narr]asplit=2[narrA][narrB]')
fc.append(f'[36:a]aresample=48000,apad,atrim=duration={total:.3f},volume=0.55,afade=t=in:d=1.5,afade=t=out:st={total-4:.2f}:d=4[mus]')
fc.append('[mus][narrB]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=700[duck]')
fc.append('[duck][narrA]amix=inputs=2:normalize=0,alimiter=limit=0.95[aout]')
run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', f'[{prev}]', '-map', '[aout]',
     '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'ai/multfilm_{v}.mp4'])
print('done')
