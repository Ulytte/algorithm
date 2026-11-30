"""Exact protein-only bucket pruning, 0/1 selection."""
def solve(items, target, budget=10000, size=32):
    if target <= 0:
        return 0, [], 0, 0
    a = sorted([(c,p,i) for i,(c,p) in enumerate(items) if 0<c<=budget and p>0], key=lambda x:x[0]/x[1])
    best, answer, nodes, skipped = budget+1, [], 0, 0
    if not a:
        return None, [], 0, 0
    ec,ep,_ = a[0]
    # Select exact maximum efficiency even if floating sorting ties.
    for c,p,i in a:
        if p*ec>ep*c: ec,ep=c,p
    c=p=0
    ids=[]
    for v,w,i in a:
        c+=v; p+=w; ids.append(i)
        if p>=target:
            if c<best: best,answer=c,ids[:]
            break
    for c,p,i in a:
        if p>=target and c<best: best,answer=c,[i]
    buckets=[a[i:i+size] for i in range(0,len(a),size)]
    buckets.sort(key=lambda b:abs(b[len(b)//2][1]-target))
    d={0:(0,())}
    for b in buckets:
        mc=min(x[0] for x in b); mp=max(x[1] for x in b)
        if all((c+mc)*ep+max(0,target-p-mp)*ec>=best*ep for p,(c,ids) in d.items()):
            skipped+=1; continue
        for c,p,i in b:
            if c>=best: continue
            for q,(v,ids) in list(d.items()):
                nodes+=1
                w=q+p; z=v+c
                if z>=best: continue
                if w>=target:
                    best,answer=z,list(ids)+( [i] ); continue
                if z*ep+(target-w)*ec>=best*ep: continue
                if z<d.get(w,(best,()))[0]: d[w]=(z,ids+(i,))
    return (best if best<=budget else None),answer,nodes,skipped
