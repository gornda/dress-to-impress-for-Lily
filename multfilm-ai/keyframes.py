import gen, json, sys, concurrent.futures as cf
sb = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'storyboard.json')))
C = sb['characters']
BASE = ('A single cinematic frame from a magical 3D animated fairy-tale feature film. Match the character model sheet exactly '
        '(same faces, hair, outfits, colours and rendering style) and the visual style of the second reference frame. ')
TAIL = (' Characters: ' + C['lily'] + '; ' + C['pugovka'] + '; ' + C['iskorka'] + '. '
        'Only include the characters the scene mentions. All hands, paws and limbs anatomically correct and fully visible, five fingers on each hand. '
        'Soft cinematic lighting, rich detail, 16:9, no text, no letters, no captions.')
EXTRA = {
 7: ' The sky is completely empty of stars.',
 9: ' Night, the forest is dark blue and purple, lit only by the warm glow from the little dragon.',
 10: ' Night scene. The stars in the branches are dull grey, not glowing, with sad faces, small and cute.',
 11: ' Night scene. The little star is dull grey, not glowing, sad and teary, very cute.',
 12: ' Night scene in the forest. The little star in her hands is dull grey but looks up at her with hope.',
 18: ' Night scene.', 14: ' Deep blue night sky.', 16: ' Night sky. The Moon Queen: kind graceful lady with long silver-white hair, silver crown, pale-blue starry gown, sitting on a glowing crescent moon (match the third reference image).',
}
ids = [int(a) for a in sys.argv[1:]] or [s['id'] for s in sb['shots'] if s['id'] != 3]
def run(s):
    p = BASE + 'Scene: ' + s['image'] + '.' + EXTRA.get(s['id'], '') + TAIL
    out = f"ai/img/shot{s['id']:02d}.png"
    for attempt in range(2):
        try: return s['id'], gen.img(p, ['ai/img/sheet_v1.png', 'ai/img/shot03c.png'] + (['ai/img/shot17.png'] if s['id']==16 else []), out, aspect='16:9', res='2K')
        except Exception as e: err = str(e)[:300]
    return s['id'], 'ERR ' + err
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(run, [s for s in sb['shots'] if s['id'] in ids]): print(r, flush=True)
print(gen.balance())
