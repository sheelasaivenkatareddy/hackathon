"""Train an RNN on NSL-KDD, then tune one weight per hidden neuron with the Dung Beetle Optimizer.
Usage: python train.py <folder with KDDTrain.txt and KDDTest.txt> <output json folder>"""
import sys,json,numpy as np,time
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
src,out=sys.argv[1:3]
C="duration protocol_type service flag src_bytes dst_bytes land wrong_fragment urgent hot num_failed_logins logged_in num_compromised root_shell su_attempted num_root num_file_creations num_shells num_access_files num_outbound_cmds is_host_login is_guest_login count srv_count serror_rate srv_serror_rate rerror_rate srv_rerror_rate same_srv_rate diff_srv_rate srv_diff_host_rate dst_host_count dst_host_srv_count dst_host_same_srv_rate dst_host_diff_srv_rate dst_host_same_src_port_rate dst_host_srv_diff_host_rate dst_host_serror_rate dst_host_srv_serror_rate dst_host_rerror_rate dst_host_srv_rerror_rate".split()
G=[9,22,31,41] # basic, content, time traffic, host traffic: four time steps
F={1:"back land neptune pod smurf teardrop apache2 udpstorm processtable worm mailbomb",2:"satan ipsweep nmap portsweep mscan saint",3:"guess_passwd ftp_write imap phf multihop warezmaster warezclient spy xlock xsnoop snmpguess snmpgetattack httptunnel sendmail named",4:"buffer_overflow loadmodule rootkit perl sqlattack xterm ps"}
L={a:k for k,v in F.items() for a in v.split()};L['normal']=0
rd=lambda f:[l.strip().split(',') for l in open(f"{src}/{f}") if l.strip()]
tr,te=rd('KDDTrain.txt'),rd('KDDTest.txt')
cats={i:sorted({r[i] for r in tr}) for i in(1,2,3)}
LOG={'duration','src_bytes','dst_bytes','hot','num_compromised','num_root','num_file_creations','num_access_files','num_failed_logins'}
num=[i for i in range(41) if i not in cats]
raw=lambda R:np.array([[np.log1p(float(r[i])) if C[i] in LOG else float(r[i]) for i in num] for r in R],np.float32)
A=raw(tr);mx=A.max(0);mx[mx==0]=1
cols=[];step=[]
for i in range(41):
  s=next(k for k,g in enumerate(G) if i<g)
  if i in cats:
    for c in cats[i]:cols.append((i,c));step.append(s)
  else:cols.append((i,None));step.append(s)
step=np.array(step);pos={c:k for k,c in enumerate(cols)}
def enc(R):
  X=np.zeros((len(R),len(cols)),np.float32);X[:,[pos[(i,None)] for i in num]]=np.minimum(raw(R)/mx,1.5)
  for n,r in enumerate(R):
    for i in cats:
      j=pos.get((i,r[i]))
      if j is not None:X[n,j]=1
  return X
X,Y=enc(tr),np.array([L[r[41]] for r in tr]);Xt,Yt=enc(te),np.array([L[r[41]] for r in te])
rng=np.random.default_rng(7);p=rng.permutation(len(X));a,b=int(.7*len(p)),int(.8*len(p))
I,V,H=p[:a],p[a:b],p[b:]   # 70% train, 10% DBO tuning, 20% hold-out
D,N,K=len(cols),32,5
P={'Ax':rng.normal(0,.15,(D,N)),'Ah':np.linalg.qr(rng.normal(size=(N,N)))[0]*.9,'tv':np.zeros(N),'Al':rng.normal(0,.1,(N,K)),'tl':np.zeros(K)}
P={k:v.astype(np.float32) for k,v in P.items()}
M=[(step==s) for s in range(4)]
def hid(X):
  h=np.zeros((len(X),N),np.float32);hs=[h]
  for m in M:h=np.tanh(X[:,m]@P['Ax'][m]+h@P['Ah']+P['tv']);hs.append(h)
  return hs
def soft(z):z=z-z.max(1,keepdims=True);e=np.exp(z);return e/e.sum(1,keepdims=True)
cw=np.sqrt(len(I)/np.bincount(Y[I]));cw=np.minimum(cw/cw[0],6).astype(np.float32)
m1={k:np.zeros_like(v) for k,v in P.items()};m2={k:np.zeros_like(v) for k,v in P.items()};t=0;EP=30;t0=time.time()
for ep in range(EP):
  q=rng.permutation(I);lr=.003*(.5*(1+np.cos(np.pi*ep/EP)))+1e-5
  for s in range(0,len(q),256):
    j=q[s:s+256];x,y=X[j],Y[j];hs=hid(x);z=soft(hs[-1]@P['Al']+P['tl']);z[np.arange(len(j)),y]-=1;z*=(cw[y]/len(j))[:,None]
    g={'Al':hs[-1].T@z,'tl':z.sum(0),'Ax':np.zeros_like(P['Ax']),'Ah':np.zeros_like(P['Ah']),'tv':np.zeros(N,np.float32)};d=z@P['Al'].T
    for k in(3,2,1,0):
      d=d*(1-hs[k+1]**2);g['Ax'][M[k]]+=x[:,M[k]].T@d;g['Ah']+=hs[k].T@d;g['tv']+=d.sum(0);d=d@P['Ah'].T
    t+=1
    for k in P:
      gg=g[k]+1e-5*P[k];m1[k]=.9*m1[k]+.1*gg;m2[k]=.999*m2[k]+.001*gg*gg;P[k]-=(lr*(m1[k]/(1-.9**t))/(np.sqrt(m2[k]/(1-.999**t))+1e-8)).astype(np.float32)
print('trained',round(time.time()-t0),'s')
def met(y,pr):
  y,pr=y>0,pr>0;tp,tn,fp,fn=[int(v) for v in((y&pr).sum(),(~y&~pr).sum(),(~y&pr).sum(),(y&~pr).sum())]
  return dict(tp=tp,tn=tn,fp=fp,fn=fn,acc=(tp+tn)/len(y),sens=tp/(tp+fn),spec=tn/(tn+fp),prec=tp/max(1,tp+fp),npv=tn/max(1,tn+fn),fpr=fp/(fp+tn),f1=2*tp/(2*tp+fp+fn))
hv,hh,ht=hid(X[V])[-1],hid(X[H])[-1],hid(Xt)[-1]
pred=lambda h,w:((h*w)@P['Al']+P['tl']).argmax(1)
def ob(w):
  m=met(Y[V],pred(hv,w));return -(m['acc']+m['prec']+m['npv']+1-m['fpr'])
# Dung Beetle Optimizer: 10 beetles, 50 iterations, one weight in [0.01, 0.99] per hidden neuron
lo,hi,B,T=.01,.99,10,50;r=np.random.default_rng(3)
x=r.uniform(.5,hi,(B,N));x[0]=hi;f=np.array([ob(v) for v in x]);pb=x.copy();old=x.copy();gb,gf=pb[f.argmin()].copy(),f.min();hist=[gf]
for it in range(1,T+1):
  R=1-it/T;worst=pb[f.argmax()];loc=pb[f.argmin()].copy();clip=lambda v:np.clip(v,lo,hi);prev=pb.copy()
  for i in range(B):
    c=pb[i]
    if i<2:
      n=c+(1 if r.random()<.9 else -1)*.1*old[i]*.02+.3*np.abs(c-worst) if r.random()<.9 else c+np.tan(r.uniform(0,np.pi))*np.abs(c-old[i])
    elif i<4:l,u=clip(loc*(1-R)),clip(loc*(1+R));n=np.clip(loc+r.random(N)*(c-l)+r.random(N)*(c-u),l,u)
    elif i<6:l,u=clip(gb*(1-R)),clip(gb*(1+R));n=c+r.normal()*(c-l)+r.random(N)*(c-u)
    else:n=gb+.5*r.normal(size=N)*(np.abs(c-loc)+np.abs(c-gb))
    n=clip(n);v=ob(n)
    if v<f[i]:f[i]=v;pb[i]=n
  old=prev
  if f.min()<gf:gf=f.min();gb=pb[f.argmin()].copy()
  hist.append(gf)
one=np.ones(N);S={}
lr=LogisticRegression(max_iter=300).fit(X[I],Y[I]>0);dt=DecisionTreeClassifier(random_state=0,max_depth=12).fit(X[I],Y[I]>0)
for n,xx,yy,h in(('holdout',X[H],Y[H],hh),('official',Xt,Yt,ht)):
  S[n]={'WRNN (DBO)':met(yy,pred(h,gb)),'RNN':met(yy,pred(h,one)),'Logistic regression':met(yy,lr.predict(xx)),'Decision tree':met(yy,dt.predict(xx))}
  cm=np.zeros((5,5),int);np.add.at(cm,(yy,pred(h,gb)),1);S[n+'_cm']=cm.tolist()
  for k,v in S[n].items():print(n,k,{a:(round(b,4) if b<=1 else b) for a,b in v.items()})
print('tuning objective',hist[0],'->',hist[-1]);print(np.array(S['official_cm']))
R4=lambda v:np.round(np.asarray(v,float),5).tolist()
json.dump({'columns':C,'cols':cols,'step':step.tolist(),'numIdx':num,'max':R4(mx),'log':sorted(LOG),'w':R4(gb),**{k:R4(v) for k,v in P.items()}},open(out+'/model.json','w'),separators=(',',':'))
S.update(hist=R4([-v for v in hist]),sizes=dict(train=len(I),tune=len(V),holdout=len(H),official=len(te)));json.dump(S,open(out+'/metrics.json','w'))
q=np.random.default_rng(1).permutation(len(te))[:400];zz=soft((ht[q]*gb)@P['Al']+P['tl'])
json.dump([{'r':te[k][:41],'y':int(Yt[k]),'a':te[k][41]} for k in q],open(out+'/samples.json','w'),separators=(',',':'))
json.dump(R4(zz),open('/tmp/check.json','w'))
