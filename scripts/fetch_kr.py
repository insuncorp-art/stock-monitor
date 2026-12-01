"""한국 종목·지수 봉 데이터를 네이버에서 받아 _site/data/kr/{코드}.json 으로 저장.
GitHub Actions에서 매일 장 마감 뒤 실행 → 페이지가 중계 서버 없이 바로 읽음.
파일 형식: {"d": [[YYYYMMDD,시,고,저,종], ...최근 약 400거래일], "w": [[주 첫날,시,고,저,종], ...최근 약 5년 주봉]}
"""
import json, os, re, sys, time, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '_site', 'data', 'kr')
os.makedirs(OUT, exist_ok=True)

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
m = re.search(r'window\.KR_LIST=("(?:[^"\\]|\\.)*")', html)
codes = [l.split('|')[0] for l in json.loads(m.group(1)).split('\n') if l]
codes += ['KOSPI', 'KOSDAQ', 'KPI200']

def fetch(code):
    url = f'https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=1300&requestType=0'
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://finance.naver.com/'})
            x = urllib.request.urlopen(req, timeout=20).read().decode('euc-kr', 'ignore')
            rows = []
            for d in re.findall(r'data="([^"]+)"', x):
                p = d.split('|')
                try:
                    t, o, h, l, c = p[0][:8], float(p[1]), float(p[2]), float(p[3]), float(p[4])
                except (ValueError, IndexError):
                    continue
                if c <= 0: continue
                o = o or c; h = h or max(o, c); l = l or min(o, c)
                rows.append([t, o, h, l, c])
            return code, rows
        except Exception:
            time.sleep(1 + i)
    return code, None

def num(v):
    return int(v) if float(v).is_integer() else round(v, 2)

def weekly(rows):
    out = []
    for t, o, h, l, c in rows:
        d = datetime.date(int(t[:4]), int(t[4:6]), int(t[6:8]))
        key = (d - datetime.timedelta(days=d.weekday())).isoformat()
        if out and out[-1][0] == key:
            w = out[-1]; w[3] = max(w[3], h); w[4] = min(w[4], l); w[5] = c
        else:
            out.append([key, t, o, h, l, c])
    return [[w[1], w[2], w[3], w[4], w[5]] for w in out]

ok = fail = 0
with ThreadPoolExecutor(12) as ex:
    for code, rows in ex.map(fetch, codes):
        if not rows:
            fail += 1; continue
        rows.sort(key=lambda r: r[0])
        data = {'d': [[r[0]] + [num(v) for v in r[1:]] for r in rows[-400:]],
                'w': [[r[0]] + [num(v) for v in r[1:]] for r in weekly(rows)[-262:]]}
        with open(os.path.join(OUT, code + '.json'), 'w') as f:
            json.dump(data, f, separators=(',', ':'))
        ok += 1
with open(os.path.join(OUT, '_meta.json'), 'w') as f:
    json.dump({'updated': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'ok': ok, 'fail': fail}, f)
print(f'저장 {ok}개, 실패 {fail}개')
if ok < len(codes) * 0.5:
    sys.exit('너무 많이 실패함')
