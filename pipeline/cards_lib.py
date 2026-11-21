import requests, urllib3, re, html, json, time
from bs4 import BeautifulSoup
urllib3.disable_warnings()
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
ROOT='https://cards.web.commerce.state.mn.us'

def new_session():
    s=requests.Session(); s.headers.update({'User-Agent':UA,'Accept':'*/*'}); s.verify=False
    return s

def parse_rows(htm):
    out=[]
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>',htm,re.S):
        cells=[html.unescape(re.sub(r'<[^>]+>','',c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',row,re.S)]
        dl=re.search(r'href="(/documents/[^"]+?)"',row)
        if len(cells)>=8 and cells[0].isdigit():
            out.append({'doc':cells[1],'franchisor':cells[2],'brand':cells[3],
                        'doctype':cells[4],'year':cells[5],'file_no':cells[6],
                        'url':ROOT+html.unescape(dl.group(1)) if dl else None})
    return out

def formfields(htm):
    d={}
    for inp in BeautifulSoup(htm,'html.parser').find_all('input'):
        n=inp.get('name')
        if n: d[n]=inp.get('value','')
    return d

def search(**params):
    """Full paginated Clean FDD search. params: year=, franchiseName=, franchisor=, content="""
    s=new_session()
    p={'doSearch':'true','documentType':'Clean FDD'}; p.update({k:v for k,v in params.items() if v})
    r=s.get(ROOT+'/franchise-registrations',params=p,timeout=120)
    if r.status_code==429:
        # rate limited: an empty page here used to look like "no filings"
        raise RuntimeError('CARDS rate limited (429), try again later')
    form=formfields(r.text); recs=parse_rows(r.text); seen={x['doc'] for x in recs}
    guard=0
    while guard<40:
        guard+=1
        form['pageNumber']=str(int(form.get('pageNumber','1'))+1)
        rr=s.post(ROOT+'/api/documents/next-page',data=form,
                  headers={'HX-Request':'true','Referer':r.url,'Origin':ROOT},timeout=240)
        if rr.status_code==429:
            raise RuntimeError('CARDS rate limited (429) on page %s, try again later' % form['pageNumber'])
        nf=formfields(rr.text)
        if nf.get('pageToken'): form['pageToken']=nf['pageToken']
        if nf.get('pageNumber'): form['pageNumber']=nf['pageNumber']
        fresh=[x for x in parse_rows(rr.text) if x['doc'] not in seen]
        for x in fresh: seen.add(x['doc'])
        recs+=fresh
        if not fresh: break
        time.sleep(0.25)
    return recs
