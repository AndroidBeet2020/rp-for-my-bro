import sys,os,re,glob,yaml
base=sys.argv[1]
def glue(path,seen=()):
    s=open(path,encoding='utf-8').read()
    m=re.search(r'^include:\s*\[(.*?)\]\s*$',s,re.M|re.S)
    pre=''
    if m:
        for inc in re.findall(r'["\']([^"\']+)["\']',m.group(1)):
            p=os.path.normpath(os.path.join(base,inc.lstrip('/'))) if inc.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(path),inc))
            pre+=glue(p)+'\n'
        s=s[:m.start()]+s[m.end():]
    return pre+s
bad=0;n=0
for f in sorted(glob.glob(base+'/*/*.yml')):
    if '/_shared/' in f or '/bauc/' in f or '/debug/' in f: continue
    try:
        d=yaml.safe_load(glue(f))
    except Exception as e:
        bad+=1;print('ERR',f,str(e)[:200]);continue
    n+=1
    size=d['size'];used={}
    for k,it in d['items'].items():
        sl=it['slot']
        sls=[]
        for p in str(sl).split(','):
            if '-' in p:a,b=p.split('-');sls+=range(int(a),int(b)+1)
            else: sls.append(int(p))
        for x in sls:
            if x>=size: bad+=1;print('OOR',f,k,x,size)
    # overlaps (excluding conditional duplicates)—report only plate overlaps
    plate=[int(x) for x in str(d['items'].get('back',{}).get('slot','')).split(',') if x.strip().isdigit()]
    for k,it in d['items'].items():
        if k=='back':continue
        sl=str(it['slot'])
        if any(str(p) in sl.split(',') for p in plate): bad+=1;print('PLATE OVERLAP',f,k)
print('menus ok',n,'bad',bad)
