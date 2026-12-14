import streamlit as st
import time,secrets,re
from datetime import datetime,timezone
from catalog import Problem,handle,link,pasted,scan,plan,send

st.set_page_config(page_title='Ceylon Scene · Video desk',page_icon='🎬',layout='centered')
st.markdown("""<style>
.stApp{background:radial-gradient(ellipse at top right,#3b1325 0%,transparent 45%),#100c12;color:#fff4f6}
h1,h2{font-family:Georgia,serif!important;font-weight:400!important}
.eyebrow{font:700 11px Arial;letter-spacing:.22em;color:#ff879d;margin-top:4px}
[data-testid="stMainBlockContainer"]{padding-top:3rem;max-width:910px}
[data-testid="stHeader"]{background:transparent}
</style><div class="eyebrow">CEYLON SCENE &nbsp; / &nbsp; VIDEO DESK</div>""",unsafe_allow_html=True)
st.title('After hours.')
try:
    cfg=st.secrets.get('desk',{})
except FileNotFoundError:
    cfg={}
password=str(cfg.get('PASSWORD',''))
token=str(cfg.get('SCENE_TOKEN','')).strip()
ss=st.session_state
if len(password)<16 or password.startswith('CHANGE_'):
    st.warning('Add a private password of 16 or more characters under [desk] in Streamlit Secrets. See README.md.')
    st.stop()
if not ss.get('signed'):
    with st.form('sign',clear_on_submit=True):
        value=st.text_input('Desk password',type='password')
        if st.form_submit_button('Sign in',type='primary'):
            if secrets.compare_digest(password.encode(),value.encode()):
                ss.signed=True
                st.rerun()
            time.sleep(1)
            st.error('Check your password.')
    st.stop()
if st.sidebar.button('Sign out'):
    ss.clear()
    st.rerun()
connected=bool(re.fullmatch('[0-9a-f]{64}',token))
st.caption('TikTok  /  Public posts only     •     '+('Studio key configured' if connected else 'Preview only · no Studio key')+'     •     Drafts only')
st.write('Use permitted, non-nude videos from adult creators. Review each post before publishing.')
def record(owner,status,found,added='—'):
    row={'Time (UTC)':datetime.now(timezone.utc).strftime('%H:%M:%S'),'Creator':'@'+owner,'Status':status,'Found':found,'Drafts':str(added)}
    ss.history=[row]+ss.get('history',[])[:19]

def show(owner,r):
    ss.result=(owner,r)
    ss.version=ss.get('version',0)+1
    record(owner,r['state'],len(r['ids']))

def summary(resp):
    return f"Drafts added · {resp['added']} · {resp['found']-resp['added']} skipped. Check Studio → Video library."

with st.container(border=True):
    raw=st.text_input('Profile URL or @handle',placeholder='@creator')
    if st.button('Scan public profile',type='primary'):
        try:
            owner=handle(raw)
            ss.pop('result',None)
            with st.spinner('Checking public links…'):
                show(owner,scan(owner))
        except Problem as e:
            st.error(str(e))
    with st.expander('Have links already? Paste a batch'):
        text=st.text_area('Full video URLs for the profile above, up to 50')
        if st.button('Check pasted links'):
            try:
                owner=handle(raw)
                show(owner,{'state':'manual','ids':pasted(owner,text)})
            except Problem as e:
                st.error(str(e))

if 'result' in ss:
    owner,r=ss.result
    ids=r['ids']
    st.subheader('@'+owner+'  /  '+str(len(ids))+' videos')
    if not ids:
        st.warning({'restricted':'Access restricted. Use permitted individual links or authorized creator sync.','empty':'No public video links were visible. Try pasting individual links.','chromium missing':'Chromium missing. Add packages.txt at the repository root and reboot.','browser error':'Chromium could not complete the scan. Check the app build and available memory.'}.get(r['state'],'No links found. Check the profile or paste individual video links.'))
    with st.expander('Scan details',expanded=not bool(ids)):
        st.json({k:v for k,v in r.items() if k!='ids'})
    if ids:
        key=str(ss.version)
        selected=st.multiselect('Select clips to save',ids,default=ids,key='pick'+key)
        if selected:
            if st.toggle('Show TikTok player',key='play'+key):
                v=st.selectbox('Preview clip',selected,key='clip'+key)
                st.iframe('https://www.tiktok.com/player/v1/'+v+'?autoplay=0&controls=1',height=540)
                st.link_button('Open original',link(owner,v))
            block='\n'.join(link(owner,i) for i in selected)
            st.code(block,language=None)
            st.download_button('Download selected links',block,owner+'.txt','text/plain')
            if connected:
                st.caption('Studio accepts its next enabled cloud profile only. Keep GitHub scans paused.')
                if st.button('Save selected as drafts',type='primary'):
                    try:
                        st.success(summary(send(token,plan(token),owner,selected)))
                    except Problem as e:
                        st.error(str(e))
if connected:
    with st.container(border=True):
        st.subheader('Session sync')
        st.caption('Runs now and every 30 minutes while this tab stays connected. Checks one enabled cloud profile per run, least recently checked first. All new clips go to drafts. Empty or restricted scans pause the queue.')
        auto=st.toggle('Start session sync',key='sync')
        if not auto:
            ss.pop('halt',None)
            ss.pop('last',None)
        @st.fragment(run_every=1800 if auto else None)
        def cycle():
            if not auto:return
            if ss.get('halt'):
                st.warning('Paused. Turn sync off before retrying.')
                return
            if time.time()-ss.get('last',0)<1780:
                st.info(ss.get('note','Session active.'))
                return
            ss.last=time.time()
            try:
                with st.spinner('Checking next Studio profile…'):
                    j=plan(token)
                    name=j['handle']
                    result=scan(name)
                    state=result['state'] if result['state'] in ('ok','restricted','empty') else 'failed'
                    response=send(token,j,name,result['ids'],state)
                    record(name,result['state'],len(result['ids']),response['added'])
                    ss.note='@'+name+' · '+result['state']+' · '+summary(response)
                    if state!='ok':
                        ss.halt=True
                        st.warning(ss.note+' Sync paused.')
                    else:st.success(ss.note)
            except Problem as e:
                ss.halt=True
                st.error(str(e))
        cycle()
if ss.get('history'):
    with st.expander('Session history'):
        st.table(ss.history)
st.link_button('Open Ceylon Scene Studio','https://ceylonscene.com/admin')
