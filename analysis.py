"""Economics, experiment, forecast and halo analysis. Run: python analysis.py <raw_data_folder>"""
from build import *
import numpy as np
o=pd.read_sql('select * from orders',db); o['cm']=o.net_revenue-o.rider_cost-o.packaging
a=o[o.since_launch==1].copy()
a['band']=pd.cut(a.hr,[-1,3,9,15,21,23],labels=['00-04','04-10','10-16','16-22','22-24'])
sc=pd.read_sql('select city,sum(cost) c from store_nights group by 1',db).set_index('city').c
t=a.groupby(['band','city'],observed=True).agg(n=('cm','size'),gmv=('gmv','mean'),nr=('net_revenue','mean'),rider=('rider_cost','mean'),cm=('cm','sum'))
for c in sc.index: t.loc[('00-04',c),'cm']-=sc[c]
t['cm']/=t.n; print(t.round(2))
n=a[a.hr<4]; print('night parts',n[['gmv','discount','net_revenue','delivery_fee','rider_cost']].mean(),len(n),sc.sum(),n.cm.sum(), (n.cm.sum()-sc.sum()-0.22*n.refund.sum())/len(n))
d=a[a.hr>=4]; print('day refundadj',(d.cm.sum()-0.22*d.refund.sum())/len(d))
e=pd.read_sql('select * from experiment_assignment',db); c=pd.read_csv(os.path.join(src,'customers.csv')); e=e.merge(c,how='left')
print(e.assigned_at.value_counts().head(), pd.crosstab(e.city,e.experiment_group,margins=True))
pre=o[o.since_launch==0].groupby('customer_id').agg(po=('gmv','size'),pg=('gmv','sum'))
e=e.join(pre,on='customer_id').fillna({'po':0,'pg':0}); e['age']=(pd.Timestamp('2026-09-28')-pd.to_datetime(e.signup_date)).dt.days
ng=n.groupby('customer_id').agg(nn=('gmv','size'),ng=('gmv','sum'),ncm=('cm','sum'),nfee=('delivery_fee','mean'))
dg=d.groupby('customer_id').agg(dn=('gmv','size'),dcm=('cm','sum'))
e=e.join(ng,on='customer_id').join(dg,on='customer_id').fillna({'nn':0,'ng':0,'ncm':0,'dn':0,'dcm':0})
e['conv']=(e.nn>0)*1.0; e['tcm']=e.ncm+e.dcm; e['tn']=e.nn+e.dn
print('fees',n.merge(e[['customer_id','experiment_group']]).groupby('experiment_group').delivery_fee.value_counts())
import numpy as np
from scipy import stats
def cmp(col):
    x=e[e.experiment_group=='free_delivery'][col]; y=e[e.experiment_group=='control'][col]
    diff=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    print(f'{col}: T={x.mean():.4f} C={y.mean():.4f} diff={diff:.4f} CI=[{diff-1.96*se:.4f},{diff+1.96*se:.4f}] lift={100*diff/y.mean():.2f}% p={stats.ttest_ind(x,y,equal_var=False).pvalue:.3g}')
for col in ['po','pg','age','conv','nn','ncm','dn','dcm','tn','tcm']: cmp(col)
cnt=e.experiment_group.value_counts(); print(cnt,'SRM p',stats.chisquare(cnt).pvalue,'city p',stats.chi2_contingency(pd.crosstab(e.city,e.experiment_group)).pvalue)
# ratio metrics, clustered by user (delta method)
def ratio(num,den):
    out={}
    for g,x in e.groupby('experiment_group'):
        r=x[num].sum()/x[den].sum(); se2=(x[num]-r*x[den]).var()/len(x)/x[den].mean()**2; out[g]=(r,se2)
    (a1,v1),(a0,v0)=out['free_delivery'],out['control']; d_=a1-a0; se=np.sqrt(v1+v0)
    print(num,'per',den,a1,a0,d_,d_-1.96*se,d_+1.96*se,2*stats.norm.sf(abs(d_/se)))
ratio('ng','nn'); ratio('ncm','nn')
n=n.copy(); n['wk']=(pd.to_datetime(n.d)-pd.Timestamp('2026-09-28')).dt.days//7+1
wkt=n.merge(e[['customer_id','experiment_group']]).groupby(['wk','experiment_group']).size().unstack()/cnt
w=wkt
w['lift']=(w.free_delivery/w.control-1)*100; print(w.round(4))
print(n.groupby('wk').size())
# bonus: night users' day orders, before vs after launch
e['nu']=e.nn>0; e['pre_w']=e.po/8; e['post_w']=e.dn/8
print(e.groupby('nu')[['pre_w','post_w']].mean())
o2=pd.read_csv('data/orders_clean.csv.gz',parse_dates=['d']); n=o2[(o2.hr<4)&(o2.d>='2026-09-28')].copy(); n['cm']=n.net_revenue-n.rider_cost-n.packaging
e=pd.read_sql('select * from experiment_assignment',db); c=pd.read_csv(os.path.join(src,'customers.csv')); e=e.merge(c)
users=e.groupby('city').size(); cu=e[e.experiment_group=='control'].groupby('city').size()
k=n[n.experiment_group=='control'].groupby('city'); orders=k.size()/cu*users; v=k.cm.mean(); fixed=4*56*2300
print(pd.DataFrame({'orders_nofree':orders,'var_cm':v,'cm':v-fixed/orders,'total':orders*v-fixed,'actual_total':n.groupby('city').cm.sum()-fixed,'breakeven_per_store_night':2300/v,'actual':orders/224}).round(2).to_string())
w=n.groupby(['city',((n.d-pd.Timestamp('2026-09-28')).dt.days//7+1)]).size().unstack(0); print(w)
# Forecast: flat 4-week moving average (weekly night orders, all cities and by city)
wk=n.groupby(((n.d-pd.Timestamp('2026-09-28')).dt.days//7+1)).size()
print('forecast/week',wk.tail(4).mean(),'backtest wk7-8 forecast',wk.loc[3:6].mean(),'actual',wk.loc[7:8].tolist())
print('forecast by city\n',w.tail(4).mean())
