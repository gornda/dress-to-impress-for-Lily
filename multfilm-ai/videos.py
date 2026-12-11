import gen, json, sys, os, concurrent.futures as cf
from PIL import Image
sb = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'storyboard.json')))
SUF = (' 3D animated fairy-tale film style, smooth gentle natural motion, expressive but calm. '
       'Keep every character\'s appearance exactly as in the first frame (faces, hair, tiara, gown, kitten, dragon). '
       'Anatomically correct hands. No text, no captions.')
ids = [int(a) for a in sys.argv[1:]] or [s['id'] for s in sb['shots']]
def run(s):
    i = s['id']; src = f'ai/img/shot{i:02d}.png'; jp = f'ai/img/shot{i:02d}_v.jpg'
    Image.open(src).convert('RGB').resize((1920, 1080)).save(jp, quality=92)
    out = f'ai/vid/shot{i:02d}.mp4'
    for a in range(2):
        try:
            c, _ = gen.vid(s['motion'] + '.' + SUF, jp, out, model='google/veo-3.1-fast', duration=8)
            return i, c
        except Exception as e:
            err = str(e)[:400]
    return i, 'ERR ' + err
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(run, [s for s in sb['shots'] if s['id'] in ids]): print(r, flush=True)
print('BAL', gen.balance(), flush=True)
