import json,sys,random,urllib.request
exec(open('/home/claude/core/model.py').read().split('def ref_core')[0])
Q=12289;N=512
code='0x'+open(sys.argv[1] if len(sys.argv)>1 else '/home/claude/inv2/inv2.hex').read().strip()
A='0x00000000000000000000000000000000000000dd'
def rpc(m,p):
    r=urllib.request.Request('http://127.0.0.1:8545',json.dumps({'jsonrpc':'2.0','id':1,'method':m,'params':p}).encode(),{'content-type':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=300))
def pack(v): return ''.join(format(sum(v[16*w+j]<<(16*j) for j in range(16)),'064x') for w in range(32))
def unpackout(h):
    b=bytes.fromhex(h[2:]); ws=[int.from_bytes(b[32*i:32*i+32],'big') for i in range(32)]
    return [(ws[k>>4]>>(16*(k&15)))&0xffff for k in range(512)]
def call(a_,trace=False):
    data='0xd477f5cb'+pack(a_)
    if trace:
        tr=rpc('debug_traceCall',[{'to':A,'data':data,'gas':'0x1c9c380'},'latest',{'stateOverrides':{A:{'code':code}},'disableStorage':True,'disableMemory':True,'disableStack':True}])['result']
        return sum(l['gasCost'] for l in tr['structLogs']),tr['failed']
    r=rpc('eth_call',[{'to':A,'data':data,'gas':'0x1c9c380'},'latest',{A:{'code':code}}])
    return r
random.seed(11); bad=0
for t in range(6):
    a_=[random.randrange(Q) for _ in range(N)] if t<4 else ([Q-1]*N if t==4 else [0]*N)
    r=call(a_)
    if 'error' in r: print('ERR',r['error']); bad+=1; continue
    got=unpackout(r['result']); exp=ref_inv(a_)
    if got!=exp: bad+=1; print('mismatch at',[i for i in range(N) if got[i]!=exp[i]][:8])
a_=[random.randrange(Q) for _ in range(N)]; a_[77]=Q; r=call(a_); print('oor input reverts:', 'error' in r)
print('mismatches',bad,'| size',len(code)//2-1,'| gas',call([random.randrange(Q) for _ in range(N)],True))
