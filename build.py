import sqlite3, re, sys, os, pandas as pd
src = sys.argv[1] if len(sys.argv)>1 else 'raw'
db = sqlite3.connect(':memory:')
for name,f in [('raw_orders','orders.csv'),('stores','stores.csv'),('experiment_assignment','experiment_assignment.csv'),('rider_cost','cost_rider_by_hour.csv')]:
    pd.read_csv(os.path.join(src,f), dtype={'is_test':str,'night_enabled':str}).to_sql(name,db,index=False)
db.executescript(open('clean.sql').read())
answers={}
for k,q in re.findall(r'-- (Q\d+)\n(.*?);(?=\n-- Q|\s*$)', open('questions.sql').read(), re.S):
    answers[k]=(q, pd.read_sql(q,db))
os.makedirs('data',exist_ok=True)
pd.read_sql("select o.order_id,o.customer_id,o.store_id,o.city,o.d,o.hr,o.gmv,o.discount,o.delivery_fee,o.refund,o.on_time,o.net_revenue,o.rider_cost,o.packaging,e.experiment_group from orders o left join experiment_assignment e using(customer_id)",db).to_csv('data/orders_clean.csv.gz',index=False,float_format='%.2f')
pd.read_sql('select * from store_nights',db).to_csv('data/store_nights.csv',index=False)
if __name__=='__main__':
    for k,(q,r) in answers.items(): print(k,r.to_dict('records'))
