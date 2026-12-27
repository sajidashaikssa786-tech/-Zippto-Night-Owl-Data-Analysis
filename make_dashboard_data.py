# Builds the small order file the dashboard reads. Run with the cleaned CSVs and dataset files.
import pandas as pd
d=pd.read_csv('cleaned_delivered_orders.csv',parse_dates=['created_at_ist'])
h=d.created_at_ist.dt.hour
d['cm']=(.22*(d.gmv-d.discount)+d.delivery_fee-h.map(pd.read_csv('cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)-7).round(3)
d['band']=pd.cut(h,[-1,3,9,13,17,23],labels=['00-04 night','06-10','10-14','14-18','18-24']).astype(str)
d['week']=(d.created_at_ist.dt.normalize()-d.created_at_ist.dt.weekday*pd.Timedelta('1D')).dt.strftime('%Y-%m-%d')
d['group']=d.customer_id.map(pd.read_csv('experiment_assignment.csv').set_index('customer_id').experiment_group)
d['on_time']=(d.delivered_minutes<=d.promised_minutes).astype(int)
# night store cost (4 stores x Rs 2300 x 7 days per city-week), shared equally by that city-week's night orders
night=(h<4)&(d.created_at_ist>='2026-09-28')
size=d[night].groupby(['city','week']).order_id.transform('size')
d['store_cost']=0.0
d.loc[night,'store_cost']=(4*2300*7/size).round(4)
d['cust']=d.customer_id.str[1:].astype(int)
d[['week','city','band','group','store_id','cust','gmv','cm','store_cost','on_time']].to_csv('dashboard_orders.csv.gz',index=False)
