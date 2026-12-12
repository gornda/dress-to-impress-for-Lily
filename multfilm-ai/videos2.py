import gen, json, sys, concurrent.futures as cf
from PIL import Image
# Round 2: closed mouths (off-screen narrator), calm hair, chained shots (last frame = next keyframe)
M = {
 1: "Slow camera push-in toward the castle. The flowers gently sway, golden sparkles drift. Lily stands calmly and smiles, the kitten sits, the dragon hovers with slow soft wing beats",
 2: "Lily smiles warmly at the camera and blinks softly, the kitten slowly blinks and purrs. Near the end the baby dragon glides in from the right and hovers beside the balcony",
 3: "The dragon hovers with gentle wing beats, the kitten playfully paws the air, Lily smiles at her friends. Then a small white envelope with little wings appears in the sky and flutters toward the balcony",
 4: "The winged envelope flutters down, Lily catches it in both hands and unfolds it into an invitation card, the dragon lands on the balustrade beside her, the camera slowly moves closer",
 5: "The golden letters on the invitation shimmer, Lily's eyes widen with joy. Then she puts the card away, steps back from the balustrade and begins to twirl in her gown, the camera gently pulls back",
 6: "Lily twirls slowly and gracefully in place, her gown flares out with sparkles; the kitten stays on the left and hops happily, the dragon flutters on the right",
 7: "The sky slowly darkens from sunset to a smooth deep navy-blue night sky gradient; the sky stays completely empty, absolutely no stars appear. Lily slowly lifts her gaze to the empty sky with a quiet, slightly worried expression, her lips softly pressed together the whole time; the kitten and the dragon look up too",
 8: "Lily nods bravely and clenches her small fist, the kitten and the dragon nod too",
 9: "Tracking shot as the friends walk forward along the forest path, the dragon's warm glow lights the way, fireflies drift",
 10: "The dim grey stars on the branches sway gently and sniffle, tears drip. Lily slowly reaches out a hand toward them with a tender closed-lip smile. There is only ONE dragon: the baby dragon keeps hovering in the air with gentle wing beats exactly where it is in the first frame; the kitten sits and watches. No new characters enter the scene",
 11: "The little grey star sniffles quietly, a tear rolls down its cheek, its lips tremble. Lily looks at it tenderly",
 12: "Lily kneels and holds the little star in her palms, smiling tenderly at it; the star looks up at her with hope. Then Lily gently lets the star float up into the tree, rises to her feet and begins to dance",
 13: "Lily twirls gracefully, glittering light spirals from her dress up into the old tree, one by one the stars in the branches begin to glow warm gold",
 14: "Each star lights up in turn and smiles, the whole tree fills with warm golden light. Then the stars rise from the branches in a sparkling swirl up into the night sky",
 15: "The golden stars line up into a sparkling staircase leading up into the sky, glittering light flows along the steps, the friends watch in wonder",
 16: "The friends climb the star steps one by one, each star step lights up under their feet, the Moon Queen smiles and welcomes them",
 17: "Joyful dance: Lily dances gracefully in place, the kitten and the dragon hop happily beside her, little stars circle around them, sparkles everywhere, the Moon Queen smiles. Exactly ONE white kitten and exactly ONE blue dragon for the whole shot: the characters never duplicate, no new animals or characters appear",
 18: "The little star winks, Lily waves at the camera, slow camera pull-back",
}
CHAIN = {2: 3, 3: 4, 4: 5, 5: 6, 12: 13, 13: 14}
SUF = (' Exactly one of each character as in the first frame (only ONE kitten, only ONE dragon); characters never duplicate and no new characters appear.'
       ' Off-screen narration only: nobody in this shot speaks. Every character keeps the mouth gently closed in a soft smile, '
       'no talking, no lip movement. Lily\'s hair is calm and heavy: her curls hang naturally and only sway very slightly when she moves, '
       'no wind, no bouncing or wobbling hair. Smooth, slow, natural motion, 3D animated fairy-tale film style. '
       'Keep every character\'s appearance exactly as in the first frame (faces, hair, tiara, gown, kitten, dragon). '
       'Anatomically correct hands. No text, no captions.')
NEG = ('talking, speaking, lip sync, moving lips, mouth opening and closing, chattering, wind blowing hair, bouncing curls, '
       'wobbling hair, floating hair, duplicate characters, two kittens, second kitten, extra animals, morphing faces, deformed hands, extra fingers, text, captions, subtitles')
def jpg(i):
    jp = f'ai/img/shot{i:02d}_v.jpg'
    Image.open(f'ai/img/shot{i:02d}.png').convert('RGB').resize((1920, 1080)).save(jp, quality=92)
    return jp
def run(i):
    out = f'ai/vid2/shot{i:02d}.mp4'; last = jpg(CHAIN[i]) if i in CHAIN else None
    p = M[i] + ('. The shot ends exactly on the given last frame.' if last else '.') + SUF
    err = ''
    for a in range(2):
        try:
            c, _ = gen.vid(p, jpg(i), out, model='google/veo-3.1-fast', duration=8, last=last, neg=NEG)
            return i, c
        except Exception as e:
            err = str(e)[:400]
    return i, 'ERR ' + err
if __name__ == '__main__':
    ids = [int(a) for a in sys.argv[1:]] or list(range(1, 19))
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(run, ids): print(r, flush=True)
    print('BAL', gen.balance(), flush=True)
