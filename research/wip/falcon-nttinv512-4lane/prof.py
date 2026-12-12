import json,sys,random
exec(open('test.py').read().split('random.seed(11)')[0])
marks=json.loads(sys.argv[2])
random.seed(2); a_=[random.randrange(Q) for _ in range(N)]
data='0xd477f5cb'+pack(a_)
tr=rpc('debug_traceCall',[{'to':A,'data':data,'gas':'0x1c9c380'},'latest',{'stateOverrides':{A:{'code':code}},'disableStorage':True,'disableMemory':True,'disableStack':True}])['result']
ks=sorted(marks.items(),key=lambda x:x[1]); tot={}
for l in tr['structLogs']:
    ph='disp'
    for n,p in ks:
        if l['pc']>=p: ph=n
    tot[ph]=tot.get(ph,0)+l['gasCost']
print(tot, sum(tot.values()))
