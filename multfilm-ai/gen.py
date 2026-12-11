import json, os, sys, time, base64, urllib.request, ssl
os.environ.setdefault('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt')
CTX = ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt')
BASE = 'https://openrouter.ai/api/v1'
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ai', 'costs.log')

def req(method, url, body=None, raw=False, timeout=300):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, context=CTX, timeout=timeout) as f:
            b = f.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code}: {e.read().decode()[:1500]}')
    return b if raw else json.loads(b)

def durl(path):
    ext = 'jpeg' if path.lower().endswith(('jpg', 'jpeg')) else 'png'
    return f'data:image/{ext};base64,' + base64.b64encode(open(path, 'rb').read()).decode()

def log(kind, name, cost):
    with open(LOG, 'a') as f:
        f.write(f'{time.strftime("%H:%M:%S")}\t{kind}\t{name}\t{cost}\n')

def img(prompt, refs, out, aspect='16:9', res='1K', model='google/gemini-nano-banana-3'):
    body = {'model': model, 'prompt': prompt, 'aspect_ratio': aspect, 'resolution': res, 'response_format': 'b64_json',
            'input_references': [{'type': 'image_url', 'image_url': {'url': durl(p)}} for p in refs]}
    if not refs: del body['input_references']
    r = req('POST', BASE + '/images', body)
    d = r['data'][0]
    b = base64.b64decode(d['b64_json']) if d.get('b64_json') else req('GET', d['url'], raw=True)
    open(out, 'wb').write(b)
    cost = (r.get('usage') or {}).get('cost')
    log('img', out, cost)
    return cost

def vid(prompt, first, out, model='google/veo-3.1-fast', duration=8, resolution='720p', audio=False, aspect='16:9', last=None):
    body = {'model': model, 'prompt': prompt, 'duration': duration, 'resolution': resolution, 'aspect_ratio': aspect, 'generate_audio': audio}
    fr = []
    if first: fr.append({'type': 'image_url', 'image_url': {'url': durl(first)}, 'frame_type': 'first_frame'})
    if last: fr.append({'type': 'image_url', 'image_url': {'url': durl(last)}, 'frame_type': 'last_frame'})
    if fr: body['frame_images'] = fr
    r = req('POST', BASE + '/videos', body)
    pu = r['polling_url']
    while True:
        time.sleep(8)
        s = req('GET', pu)
        if s['status'] == 'completed':
            open(out, 'wb').write(req('GET', s['unsigned_urls'][0], raw=True, timeout=600))
            cost = (s.get('usage') or {}).get('cost')
            log('vid', out, cost)
            return cost, s
        if s['status'] in ('failed', 'cancelled', 'expired'):
            log('vid-FAIL', out, json.dumps(s.get('error'))[:300])
            raise RuntimeError(f"{s['status']}: {s.get('error')}")

def balance():
    d = req('GET', BASE + '/key')['data']
    return d['usage'], d['limit_remaining']

def tts(text, out, model, voice=None, speed=None, instructions=None, fmt='mp3'):
    body = {'model': model, 'input': text, 'response_format': fmt}
    if voice: body['voice'] = voice
    if speed: body['speed'] = speed
    if instructions: body['instructions'] = instructions
    b = req('POST', BASE + '/audio/speech', body, raw=True, timeout=180)
    open(out, 'wb').write(b)
    log('tts', out, len(text))
    return len(b)
