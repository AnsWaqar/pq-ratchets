"""SSA -> EVM stack code. ops: (out, opname, [args]); args in EVM order (args[0]=top). 'PUSHC' op: (name,'PUSHC',[const]); 'DUPV': (name,'DUPV',[v])"""
COMM={'ADD','MUL','AND','OR','XOR','EQ'}
NOOUT={'MSTORE','POP'}
def compile_ssa(a, ops, live_out=(), floor=0):
    last={}
    for i,(o,op,args) in enumerate(ops):
        for x in args:
            if isinstance(x,str): last[x]=i
    for n in live_out: last[n]=10**9
    pre=set()
    for i,(o,op,args) in enumerate(ops):
        args=list(args)
        if op=='PUSHC': a.push(args[0],o); pre.add(o); continue
        if op=='DUPV': a.dup(args[0],o); pre.add(o); cleanup(a,last,i,floor); continue
        dies=lambda x: isinstance(x,str) and last.get(x)==i and args.count(x)==1
        if op=='MMQ':   # MULMOD(x, z, Q) with x placed first: x ; push z ; push Q ; SWAP2 ; MULMOD
            x,z,Qv=args
            d=a.depth(x)
            if dies(x) and (d==0 or a.st[-1] not in pre):
                if d: a.swap(d)
                a.st[-1]='#a'
            else: a.dup(x,'#a')
            if isinstance(z,int): a.push(z,'#a')
            else: a.dup(z,'#a')
            a.push(Qv,'#a'); a.swap(2); a.op('MULMOD',o); cleanup(a,last,i,floor); continue
        n=len(args)
        # in-place prefix: deepest m args already at top in right order and dying
        m=0
        for mm in range(n,0,-1):
            want=args[n-mm:][::-1] if False else list(reversed(args))[:mm]   # deepest first
            if len(a.st)>=mm and a.st[-mm:]==want and all(dies(x) for x in want):
                m=mm; break
        rest=args[:n-m]   # still to place, args[n-m-1] first
        if op in COMM and n==2 and m==0:
            x,y=args
            # prefer: dying operand first via swap
            if dies(x) and not dies(y): args=[y,x]
            elif dies(x) and dies(y) and isinstance(x,str) and isinstance(y,str) and a.depth(x)>a.depth(y): args=[y,x]
            rest=args
        placed=m
        for k in range(len(rest)-1,-1,-1):
            x=rest[k]
            if isinstance(x,int): a.push(x,'#a'); placed+=1; continue
            d=a.depth(x)
            if dies(x) and placed==0 and (d==0 or a.st[-1] not in pre):
                if d: a.swap(d)
                a.st[-1]='#a'; placed+=1; continue
            if dies(x) and placed==1 and d==1 and k==0:
                if op in COMM: a.st[-2]='#a'; placed+=1; continue
                a.swap(1); a.st[-1]='#a'; a.st[-2]='#a'; placed+=1; continue  # x below placed arg -> swap so x on top
            a.dup(x,'#a'); placed+=1
        a.op(op, None if op in NOOUT else o)
        cleanup(a,last,i,floor)
def cleanup(a,last,i,floor=0):
    while True:
        dead=[k for k,n in enumerate(a.st) if k>=floor and isinstance(n,str) and not n.startswith('#') and last.get(n,10**9)<=i]
        if not dead: return
        k=max(dead); d=len(a.st)-1-k
        if d: a.swap(d)
        a.op('POP')
