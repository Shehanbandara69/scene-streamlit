import json,os,re,subprocess,sys,threading
from pathlib import Path
import httpx

BASE='https://ceylonscene.com/api/reel-catalog/'
LOCK=threading.Lock()

class Problem(Exception):
    pass

def handle(raw):
    hit=re.fullmatch(r'(?:(?:https://)?(?:(?:www|m)\.)?tiktok\.com/)?@([a-z0-9_.]{1,24})/?(?:[?#]\S*)?',raw.strip(),re.I|re.ASCII)
    if not hit or hit[1].endswith('.'):
        raise Problem('Enter @creator or a full TikTok profile link.')
    return hit[1].lower()

def link(owner,vid):
    if handle('@'+owner)!=owner or not re.fullmatch('[0-9]{15,21}',vid):
        raise Problem('Invalid post.')
    return f'https://www.tiktok.com/@{owner}/video/{vid}'

def pasted(owner,text):
    ids={}
    for line in text.split():
        m=re.fullmatch(r'https://(?:www\.)?tiktok\.com/@([a-z0-9_.]{1,24})/video/([0-9]{15,21})/?(?:[?#]\S*)?',line,re.ASCII|re.I)
        if not m or m[1].lower()!=owner:
            raise Problem('Use full TikTok video URLs for the selected creator only.')
        ids[m[2]]=None
    if not 1<=len(ids)<=50:
        raise Problem('Use 1 to 50 distinct links.')
    return list(ids)

def scan(owner):
    if handle('@'+owner)!=owner:
        raise Problem('Invalid handle.')
    if not LOCK.acquire(blocking=False):
        raise Problem('A scan is already running. Try again shortly.')
    try:
        env={k:os.environ[k] for k in ('HOME','PATH','LANG','LD_LIBRARY_PATH','TMPDIR','BROWSER_BIN','VIRTUAL_ENV') if k in os.environ}
        out=subprocess.run([sys.executable,str(Path(__file__).with_name('scanner.py')),owner],capture_output=True,timeout=72,env=env,check=True)
        result=json.loads(out.stdout)
        for v in result['ids']:
            link(owner,v)
        return result
    except subprocess.TimeoutExpired:
        raise Problem('Timed out. No changes saved.') from None
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):
        raise Problem('Browser could not start. Check packages.txt and the build log.') from None
    finally:
        LOCK.release()

def api(token,action,body):
    if not re.fullmatch('[0-9a-f]{64}',token):
        raise Problem('Set a new SCENE_TOKEN in Streamlit Secrets to connect Studio.')
    try:
        r=httpx.post(BASE+action,json=body,headers={'Authorization':'Bearer '+token},timeout=20,follow_redirects=False)
        if r.status_code!=200:
            raise Problem({401:'Replace the catalog key in Streamlit Secrets.',409:'This scan expired or was replaced. Start another scan.'}.get(r.status_code,'Studio returned HTTP '+str(r.status_code)))
        return r.json()
    except (httpx.HTTPError,ValueError):
        raise Problem('Studio connection failed. Refresh Studio before retrying.') from None

def plan(token):
    jobs=api(token,'plan',{'mode':'test'}).get('jobs',[])
    if not jobs:
        raise Problem('Enable a profile in Studio → Video Sources → Cloud catalog.')
    job=jobs[0]
    if handle('@'+job['handle'])!=job['handle']:
        raise Problem('Invalid Studio profile.')
    return job

def send(token,job,owner,ids,state='ok'):
    if job['handle']!=owner:
        raise Problem('Next Studio profile is @'+job['handle']+'. Pause other profiles in Cloud catalog or use the downloaded links.')
    if state not in ('ok','failed','empty','restricted') or bool(ids)!=(state=='ok') or len(ids)>50:
        raise Problem('Invalid selection.')
    return api(token,'deploy',dict(id=job['id'],ticket=job['ticket'],urls=[link(owner,v) for v in ids],outcome=state))
