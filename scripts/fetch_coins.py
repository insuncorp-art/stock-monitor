"""코인 검색 목록 만들기 → _site/data/coins.json
- 바이낸스 USDT 거래쌍 전체 (거래대금 순)  →  BINANCE:XXXUSDT
- 업비트 원화 마켓 전체 (한글 이름 포함)    →  UPBIT:XXXKRW
한글 이름은 업비트 목록에서 가져와 바이낸스 코인에도 붙임.
실패해도 사이트 배포는 계속되도록 항상 0으로 끝남.
"""
import json, os, sys, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else '_site/data/coins.json'
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

kr, en, upbit = {}, {}, []
try:
    for m in get('https://api.upbit.com/v1/market/all?isDetails=false'):
        q, b = m['market'].split('-', 1)
        kr.setdefault(b, m['korean_name']); en.setdefault(b, m['english_name'])
        if q == 'KRW': upbit.append(b)
except Exception as e:
    print('업비트 목록 실패:', e)

binance = []
for host in ['https://data-api.binance.vision', 'https://api.binance.com']:   # 미국 서버에서도 되는 공개 시세 주소 먼저
    try:
        info = get(host + '/api/v3/exchangeInfo?permissions=SPOT')
        vol = {t['symbol']: float(t.get('quoteVolume') or 0) for t in get(host + '/api/v3/ticker/24hr')}
        pairs = [s for s in info['symbols'] if s['quoteAsset'] == 'USDT' and s['status'] == 'TRADING']
        pairs.sort(key=lambda s: -vol.get(s['symbol'], 0))
        binance = [s['baseAsset'] for s in pairs]
        break
    except Exception as e:
        print('바이낸스 목록 실패:', host, e)

out = []          # [표시 이름, 심볼, 영문 이름]
for b in binance:
    out.append([kr.get(b, b), 'BINANCE:' + b + 'USDT', en.get(b, '')])
upbit_rank = sorted(upbit, key=lambda b: binance.index(b) if b in binance else 10**6)
for b in upbit_rank:
    out.append([kr.get(b, b) + ' (업비트 원화)', 'UPBIT:' + b + 'KRW', en.get(b, '')])
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print(f'코인 저장: 바이낸스 {len(binance)}개, 업비트 원화 {len(upbit)}개')
