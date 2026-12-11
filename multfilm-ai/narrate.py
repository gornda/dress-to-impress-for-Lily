import gen, json, sys, subprocess, concurrent.futures as cf
VOICES = {
 'gemini': dict(model='google/gemini-3.8-flash-tts', voice='Aoede', fmt='wav',
                instructions='Читай как добрая сказочница для маленьких детей: тепло, ласково, неторопливо, с улыбкой в голосе. Реплики героев в кавычках произноси живо и выразительно.'),
 'masha': dict(model='microsoft/mai-voice-2.1', voice='ru-RU-Masha:MAI-Voice-2.1', fmt='mp3'),
 'alice': dict(model='elevenlabs/eleven-v3', voice='alice', fmt='mp3'),
 'matilda': dict(model='elevenlabs/eleven-v3', voice='matilda', fmt='mp3'),
}
v = sys.argv[1]; cfg = VOICES[v]
sb = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'storyboard.json')))
def run(s):
    raw = f"ai/aud/{v}_{s['id']:02d}.{cfg['fmt']}"; wav = f"ai/aud/{v}_{s['id']:02d}.wav"
    for a in range(3):
        try:
            gen.tts(s['voice'], raw, cfg['model'], cfg['voice'], instructions=cfg.get('instructions'), fmt=cfg['fmt'])
            break
        except Exception as e: err = e
    else: return s['id'], 'ERR ' + str(err)[:200]
    if raw != wav or True:
        subprocess.run(['ffmpeg','-v','error','-y','-i',raw,'-ar','48000','-ac','2',wav+'.tmp.wav'],check=True)
        subprocess.run(['mv',wav+'.tmp.wav',wav],check=True)
    d = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',wav]))
    return s['id'], round(d,2)
with cf.ThreadPoolExecutor(6) as ex:
    res = dict(ex.map(run, sb['shots']))
print(res); json.dump(res, open(f'ai/aud/{v}_durations.json','w'))
print(gen.balance())
