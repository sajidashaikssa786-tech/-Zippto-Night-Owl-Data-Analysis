# Zippto: answers Q1-5, Q8, Q9. Run in the folder with the cleaned CSVs.
# Q10 and Q11 come from clean_zippto.py (see cleaning_summary.txt).
# Refunds are counted against the original order's date and night/day slot.
import pandas as pd
d=pd.read_csv('cleaned_delivered_orders.csv',parse_dates=['created_at_ist'])
r=pd.read_csv('cleaned_refund_rows.csv',parse_dates=['created_at_ist'])
r['oid']=r.order_id.str.replace(r'-R$','',regex=True)
m=r[['oid','gmv']].rename(columns={'oid':'order_id','gmv':'ref'}).groupby('order_id',as_index=False).ref.sum()
d=d.merge(m,on='order_id',how='left').fillna({'ref':0})
d['ref']=-d.ref
a=d[d.created_at_ist>='2026-09-28'].copy()
a['seg']=a.created_at_ist.dt.hour.lt(4).map({True:'night',False:'day'})
a['ontime']=a.delivered_minutes<=a.promised_minutes
print('Q1',len(d))
g=a.groupby('city')[['gmv','ref']].sum(); print('Q2',(g.gmv-g.ref).sort_values(ascending=False).round(2))
print('Q3',(a.seg=='night').mean()*100, len(a))
print('Q4/5',a.groupby('seg')[['gmv','ontime']].mean())
c=a[a.seg=='night'].customer_id.value_counts(); print('Q8',(c>=2).mean()*100,len(c))
z=a.groupby('seg')[['ref','gmv']].sum(); print('Q9',z.ref/z.gmv*100)

# ---- Q6, Q7, Q12 (also needs stores, cost and experiment files from the dataset) ----
import json
cs=json.load(open('cost_sheet.json'))
rc=pd.read_csv('cost_rider_by_hour.csv')
st=pd.read_csv('stores.csv')
ex=pd.read_csv('experiment_assignment.csv')
a['hour']=a.created_at_ist.dt.hour
a=a.merge(rc,on='hour',how='left')
a['cm']=(cs['gross_margin_on_goods']*(a.gmv-a.discount)+a.delivery_fee
         -a.rider_cost_per_order-cs['packaging_cost_per_order'])
nights=(a.created_at_ist.max().normalize()-pd.Timestamp('2026-09-28')).days+1
en=st[st.night_enabled]
store_cost=en.groupby('city').size()*nights*cs['night_store_cost_per_store_per_night_inr']
n=a[a.seg=='night']
print('nights',nights,'night stores',len(en),'night orders at other stores',(~n.store_id.isin(en.store_id)).sum())
night_cm=(n.cm.sum()-store_cost.sum())/len(n)
print('Q6 night',round(night_cm,2),'day',round(a[a.seg=='day'].cm.mean(),2))
print('Q7',((n.groupby('city').cm.sum()-store_cost)/n.groupby('city').size()).sort_values().round(2))
ex['night_orders']=ex.customer_id.map(n.customer_id.value_counts()).fillna(0)
g=ex.groupby('experiment_group').night_orders.mean()
print('Q12',g.round(4),'lift %',round((g['free_delivery']/g['control']-1)*100,2))
