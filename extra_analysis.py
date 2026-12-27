# M1 data quality, M2 margin by hour band and city, M4 experiment readout.
# Run in one folder with the cleaned CSVs and the dataset files.
import json, pandas as pd, numpy as np
from scipy import stats
raw=pd.read_csv('orders.csv'); raw.columns=raw.columns.str.strip()
good=['Bengaluru','Mumbai','Gurugram','Hyderabad']
ded=raw.drop_duplicates('order_id')
q={'rows':len(raw),'dup':len(raw)-len(ded),'city':int((~raw.city.isin(good)).sum()),
   'utc':int(raw.created_at.str.endswith('Z').sum()),'test':int(ded.is_test.sum())}
ded=ded[~ded.is_test]
q.update(clean=len(ded),refund=int((ded.status=='REFUNDED').sum()),cancel=int((ded.status=='CANCELLED').sum()),delivered=int((ded.status=='DELIVERED').sum()))
print('M1',q)
d=pd.read_csv('cleaned_delivered_orders.csv',parse_dates=['created_at_ist'])
d=d.merge(pd.read_csv('cost_rider_by_hour.csv').assign(hour=lambda x:x.hour),left_on=d.created_at_ist.dt.hour,right_on='hour')
d['cm']=.22*(d.gmv-d.discount)+d.delivery_fee-d.rider_cost_per_order-7
a=d[d.created_at_ist>='2026-09-28'].copy()
a['band']=pd.cut(a.hour,[-1,3,9,13,17,23],labels=['00-04 night','06-10','10-14','14-18','18-24'])
store=4*2300*56
t=a.pivot_table(index='city',columns='band',values='cm',aggfunc='sum',observed=True)
c=a.pivot_table(index='city',columns='band',values='cm',aggfunc='size',observed=True)
t['00-04 night']-=store
m2=(t/c).round(2); allm=t.sum()/c.sum(); print('M2\n',m2,'\nall',allm.round(2))
ex=pd.read_csv('experiment_assignment.csv').merge(pd.read_csv('customers.csv'),on='customer_id')
pre=d[d.created_at_ist<'2026-09-28'].groupby('customer_id').size()
n=a[a.hour<4]
def per(s): return ex.customer_id.map(s).fillna(0)
ex['pre']=per(pre); ex['night_orders']=per(n.groupby('customer_id').size()); ex['converted']=(ex.night_orders>0).astype(float)
ex['night_margin']=per(n.groupby('customer_id').cm.sum()); ex['all_orders']=per(a.groupby('customer_id').size()); ex['all_margin']=per(a.groupby('customer_id').cm.sum())
T=ex[ex.experiment_group=='free_delivery']; C=ex[ex.experiment_group=='control']
chk={'sizes':(len(T),len(C)),'srm_p':stats.chisquare([len(T),len(C)]).pvalue,
 'city_p':stats.chi2_contingency(pd.crosstab(ex.experiment_group,ex.city)).pvalue,
 'pre':(T.pre.mean(),C.pre.mean(),stats.ttest_ind(T.pre,C.pre,equal_var=False).pvalue)}
print('balance',chk)
def cmp(x,y):
    diff=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    return [y.mean(),x.mean(),diff,diff-1.96*se,diff+1.96*se,stats.ttest_ind(x,y,equal_var=False).pvalue]
res={k:cmp(T[k],C[k]) for k in ['converted','night_orders','night_margin','all_orders','all_margin']}
res['orders_per_converted']=cmp(T[T.converted==1].night_orders,C[C.converted==1].night_orders)
nn=n.merge(ex[['customer_id','experiment_group']],on='customer_id')
g=lambda k:nn[nn.experiment_group==k]
# AOV: one value per customer, because customers were randomised
aov=lambda k:g(k).groupby('customer_id').gmv.mean()
res['night_aov']=cmp(aov('free_delivery'),aov('control'))
print('M4 [control, free, diff, lo, hi, p]')
for k,v in res.items(): print(k,[float(f'{z:.4g}') for z in v])
wk=(nn.created_at_ist-pd.Timestamp('2026-09-28')).dt.days//7+1
w=nn.groupby([wk,'experiment_group']).size().unstack()
w=w/pd.Series({'free_delivery':len(T),'control':len(C)})
lift=((w.free_delivery/w.control-1)*100).round(1); print('weekly lift',lift.to_dict())
