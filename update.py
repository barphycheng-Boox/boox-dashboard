import time, re, xml.etree.ElementTree as ET
import json, urllib.request, urllib.parse, datetime, pathlib

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'BOOX-dashboard/1.0'}),timeout=25) as r:return json.load(r)
d={'updated':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec='minutes'),'papers':[],'quotes':[]}
try:
    base='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
    ids=get(base+'esearch.fcgi?'+urllib.parse.urlencode({'db':'pubmed','term':'(Impella[tiab] OR microaxial[tiab] OR cardiogenic shock[tiab] OR ECPELLA[tiab] OR ECMELLA[tiab] OR (mechanical circulatory support[tiab] AND (shock[tiab] OR unloading[tiab]))) AND ("last 30 days"[edat])','sort':'relevance','retmax':20,'retmode':'json'}))['esearchresult']['idlist']
    if ids:
        r=get(base+'esummary.fcgi?db=pubmed&retmode=json&id='+','.join(ids))['result']
        d['papers']=[dict(id=i,title=r[i]['title'],journal=r[i]['source']+' | '+r[i]['pubdate'], online=r[i].get('epubdate','')) for i in ids]
        time.sleep(0.4)
        try:
            with urllib.request.urlopen(base+'efetch.fcgi?db=pubmed&retmode=xml&id='+','.join(ids),timeout=35) as response:
                root=ET.fromstring(response.read())
            byid={p['id']:p for p in d['papers']}
            for article in root.findall('.//PubmedArticle'):
                p=byid.get(article.findtext('./MedlineCitation/PMID'))
                if not p:continue
                parts=[(a.get('Label',''),''.join(a.itertext())) for a in article.findall('./MedlineCitation/Article/Abstract/AbstractText')]
                p['abstract']='\n'.join(((label+': ') if label else '')+t for label,t in parts)
                selected=[(label,t) for label,t in parts if re.search('result|conclu|finding',label,re.I)] or parts
                p['highlight']='\n'.join(((label+': ') if label else '')+t for label,t in selected)[:1800]
                if p['highlight']:
                    try:
                        url='https://translate.googleapis.com/translate_a/single?'+urllib.parse.urlencode({'client':'gtx','sl':'en','tl':'zh-TW','dt':'t','q':p['highlight']})
                        p['highlight_zh']=''.join(x[0] for x in get(url)[0] if x[0])
                    except Exception:pass
                    time.sleep(.5)
        except Exception as e:print('Abstract fetch:',type(e).__name__)
except Exception as e:d['paper_error']='PubMed 暫時無法取得資料';print(type(e).__name__)
for s in ['0050.TW','00901.TW','JNJ','^TWII','^GSPC','^IXIC']:
    q={'symbol':s}
    try:
        r=get('https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(s,safe='')+'?range=5d&interval=1d')['chart']['result'][0]['meta'];q.update(price=r['regularMarketPrice'],currency=r.get('currency',''),date=datetime.datetime.fromtimestamp(r['regularMarketTime'],datetime.timezone.utc).isoformat(timespec='minutes'))
    except Exception as e:print(s,type(e).__name__)
    d['quotes'].append(q)
pathlib.Path('site/data.json').write_text(json.dumps(d,ensure_ascii=False))
