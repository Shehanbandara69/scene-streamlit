"""One public profile per short-lived browser process. No credentials or saved sessions."""
import json, os, re, shutil, sys
from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

INSPECT = r"""handle => {
 const visible = a=>a.getClientRects().length && getComputedStyle(a).visibility!=='hidden';
 const text=(document.body?.innerText||'').slice(0,6000).toLowerCase();
 if([...document.querySelectorAll('iframe[src*="captcha"],#captcha_container,[data-e2e="login-modal"]')].some(visible) ||
   /verify to continue|complete the puzzle|access denied|too many requests|log in to (view|see|continue)|this account is private/.test(text) ||
   /^\/(login|verify)/.test(location.pathname))return {state:'restricted'};
 if(location.origin!=='https://www.tiktok.com'||location.pathname.toLowerCase().replace(/\/$/,'')!=='/@'+handle)return {state:'redirect'};
 const ids=new Set();
 for (const a of document.querySelectorAll('a[href]')){
   if(!['https://www.tiktok.com','https://tiktok.com','https://m.tiktok.com'].includes(a.origin)||!visible(a))continue;
   const m=a.pathname.match(/^\/(?:@|%40)([\w.]+)\/video\/(\d{15,21})\/?$/i);
   if(m && m[1].toLowerCase()===handle)ids.add(m[2]);
 }
 return {state:ids.size?'ok':text.includes('something went wrong')?'page error':'empty',ids:[...ids].slice(0,50)};
}"""

def scan(page, handle, delay=1600):
    if not re.fullmatch('[a-z0-9_.]{1,24}',handle) or handle.endswith('.'):
        raise ValueError("Invalid handle")
    result={'state':'empty','ids':[], 'http':0, 'errors':{}}
    def response(r):
        if r.request.resource_type in ('fetch','script','xhr') and r.status>=400:
            key=str(r.status)
            result['errors'][key]=result['errors'].get(key,0)+1
    page.on('response',response)
    def route_request(route):
        req=route.request
        if req.resource_type=='media' or (req.is_navigation_request() and req.frame==page.main_frame and not req.url.startswith('https://www.tiktok.com/')):
            route.abort()
        else:
            route.continue_()
    page.route('**/*',route_request)
    r=page.goto('https://www.tiktok.com/@'+handle,wait_until='domcontentloaded',timeout=20000)
    result['http']=r.status if r else 0
    if not r or not r.ok:
        result['state']='restricted' if result['http'] in (401,403,429) else 'failed'
        return result
    found={}
    scrolls=0
    for _ in range(16):
        page.wait_for_timeout(delay)
        snap=page.evaluate(INSPECT,handle)
        result['state']=snap['state']
        if snap['state'] in ('restricted','redirect') or '429' in result['errors']:
            result['state']='restricted'
            return result
        for video in snap['ids']:
            if re.fullmatch(r'[0-9]{15,21}',video):
                found[video]=None
        if found:
            if len(found)>=50 or scrolls>=4 or {'401','403'} & result['errors'].keys():
                break
            page.evaluate('window.scrollBy(0,innerHeight*.85)')
            scrolls+=1
    if found:
        result.update(state='ok',ids=list(found)[:50])
    elif {'401','403'} & result['errors'].keys():
        result['state']='restricted'
    return result

def main():
    binary=os.environ.get('BROWSER_BIN') or shutil.which('chromium') or shutil.which('chromium-browser')
    if not binary:
        return {'state':'chromium missing','ids':[]}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=binary,headless=True,args=['--disable-gpu','--disable-dev-shm-usage'],timeout=16000)
        try:
            page=browser.new_page(viewport={'width':1280,'height':850},service_workers='block')
            return scan(page,sys.argv[1])
        finally:
            browser.close()

if __name__=='__main__':
    try:
        print(json.dumps(main()))
    except BrowserTimeout:
        print(json.dumps({'state':'timeout','ids':[]}))
    except Exception:
        print(json.dumps({'state':'browser error','ids':[]}))
