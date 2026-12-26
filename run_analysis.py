"""Zippto Night Owl - runs the SQL pipeline (SQLite) and the experiment / bonus analysis.
Usage: python run_analysis.py   -> writes outputs/*.csv and zippto.db"""


import sqlite3, json, re, numpy as np, pandas as pd
from scipy import stats
D='data/'; con=sqlite3.connect('zippto.db')


pd.read_csv(D+'orders.csv',dtype=str).astype({'gmv':float,'discount':float,'delivery_fee':float,
    'promised_minutes':float,'delivered_minutes':float}).to_sql('orders_raw',con,if_exists='replace',index=False)
pd.read_csv(D+'stores.csv',dtype=str).to_sql('stores',con,if_exists='replace',index=False)
pd.read_csv(D+'customers.csv').to_sql('customers',con,if_exists='replace',index=False)
pd.read_csv(D+'experiment_assignment.csv').to_sql('experiment',con,if_exists='replace',index=False)
pd.read_csv(D+'cost_rider_by_hour.csv').to_sql('cost_rider',con,if_exists='replace',index=False)


for f in ['sql/01_load_and_clean.sql','sql/02_unit_economics.sql']: con.executescript(open(f).read())
con.execute('CREATE INDEX IF NOT EXISTS i1 ON delivered(store_id,order_date,day_night)')
q=lambda s: pd.read_sql(s,con)
out={}
# ---- 12 questions
parts=re.split(r'^-- (Q\d+)\s*$',open('sql/03_twelve_questions.sql').read(),flags=re.M)
for k,sql in zip(parts[1::2],parts[2::2]):
    out[k]=q(sql); print('\n'+k); print(out[k].to_string(index=False))
# ---- M1 data quality log
con.execute("CREATE INDEX IF NOT EXISTS i2 ON orders_clean(parent_order_id)")
dq=q("""SELECT 'Raw rows' issue,(SELECT count(*) FROM orders_raw) rows UNION ALL
SELECT 'Rows stamped in UTC (legacy_pos, ends with Z) -> +5:30',(SELECT count(*) FROM orders_raw WHERE created_at LIKE '%Z') UNION ALL
SELECT 'Rows with non-standard city spelling',(SELECT count(*) FROM orders_raw WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')) UNION ALL
SELECT 'Duplicate rows (same order_id) removed',(SELECT count(*) FROM orders_std)-(SELECT count(*) FROM orders_dedup) UNION ALL
SELECT '  of which exact copies',(SELECT count(*) FROM (SELECT DISTINCT * FROM orders_raw)) * -1 + (SELECT count(*) FROM orders_raw) UNION ALL
SELECT '  of which refund rows',(SELECT count(*) FROM orders_raw WHERE status='REFUNDED')-(SELECT count(*) FROM orders_dedup WHERE status='REFUNDED') UNION ALL
SELECT 'Test orders removed (is_test / C_TEST_QA, gmv=1)',(SELECT count(*) FROM orders_dedup WHERE is_test='True') UNION ALL
SELECT 'Rows after dedup + test removal',(SELECT count(*) FROM orders_clean) UNION ALL
SELECT '  refund rows (negative GMV, kept as refunds)',(SELECT count(*) FROM orders_clean WHERE status='REFUNDED') UNION ALL
SELECT '  cancelled rows (excluded)',(SELECT count(*) FROM orders_clean WHERE status='CANCELLED') UNION ALL
SELECT 'Clean delivered orders',(SELECT count(*) FROM delivered) UNION ALL
SELECT 'Orders whose night/day flag changes after UTC fix',(SELECT count(*) FROM orders_dedup WHERE created_at LIKE '%Z' AND (CAST(substr(created_at,12,2) AS INT)<4) <> (CAST(strftime('%H',ts_ist) AS INT)<4))""")
out['DQ']=dq; print(dq.to_string(index=False))
# ---- M2 unit economics
cm="(net_revenue-rider_cost-packaging_cost-store_cost_alloc_city)"
ue_band=q(f"""SELECT hour_band,count(*) orders,round(avg(gmv),1) aov,round(avg(gmv-discount),1) gmv_after_disc,round(avg(net_revenue),1) net_rev,
 round(avg(rider_cost),1) rider,round(avg(packaging_cost),1) pack,round(avg(store_cost_alloc_city),1) store,round(avg({cm}),2) cm_per_order,round(sum({cm})) total_cm
 FROM order_margin WHERE since_launch=1 GROUP BY hour_band""")
ue_city=q(f"""SELECT city,day_night,count(*) orders,round(avg(gmv),1) aov,round(avg(net_revenue),1) net_rev,round(avg(rider_cost),1) rider,
 round(avg(store_cost_alloc_city),1) store,round(avg({cm}),2) cm_per_order,round(sum({cm})) total_cm FROM order_margin WHERE since_launch=1 GROUP BY city,day_night""")
out['UE_band']=ue_band; out['UE_city']=ue_city; print(ue_band.to_string(index=False)); print(ue_city.to_string(index=False))
# ---- order-level extract for dashboard
om=q(f"""SELECT m.order_id,m.customer_id,m.city,m.store_id,m.order_date,m.week_no,m.hour_ist,m.hour_band,m.day_night,m.since_launch,
 m.gmv,m.discount,m.delivery_fee,m.refund_amt,m.net_revenue,m.rider_cost,m.packaging_cost,m.store_cost_alloc_city AS store_cost,
 {cm} AS contribution_margin, (m.delivered_minutes<=m.promised_minutes) AS on_time, COALESCE(e.experiment_group,'not_assigned') experiment_group
 FROM order_margin m LEFT JOIN experiment e USING(customer_id)""")
om.to_csv('outputs/orders_clean_with_margin.csv.gz',index=False,compression='gzip')
# ---- M4 experiment
exp=q("SELECT e.customer_id,e.experiment_group,c.city FROM experiment e LEFT JOIN customers c USING(customer_id)")
post=om[om.since_launch==1]; pre=om[om.since_launch==0]
n=post[post.day_night=='night'].groupby('customer_id').agg(n_night=('order_id','size'),gmv_night=('gmv','sum'),cm_night=('contribution_margin','sum'))
dd=post[post.day_night=='day'].groupby('customer_id').size().rename('n_day')
p0=pre.groupby('customer_id').size().rename('n_pre')
u=exp.set_index('customer_id').join([n,dd,p0]).fillna(0); u['conv']=(u.n_night>0).astype(int)
g=u.groupby('experiment_group')
def ci(a,b):  # diff of means b-a, Welch
    d=b.mean()-a.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); p=stats.ttest_ind(b,a,equal_var=False).pvalue
    return d,d-1.96*se,d+1.96*se,p
C,T=u[u.experiment_group=='control'],u[u.experiment_group=='free_delivery']
rows=[]
for m,lab in [('conv','Night conversion (share of users with >=1 night order)'),('n_night','Night orders per assigned user'),
              ('cm_night','Night contribution margin per assigned user (Rs)'),('n_day','Day orders per user (spill-over)'),('n_pre','Pre-launch orders per user (A/A check)')]:
    d,lo,hi,p=ci(C[m],T[m]); rows.append([lab,C[m].mean(),T[m].mean(),d,lo,hi,100*d/C[m].mean(),p])
no=post[post.day_night=='night']
for m,lab in [('gmv','Night AOV (Rs, per order)'),('contribution_margin','Night margin per order (Rs)')]:
    a=no[no.experiment_group=='control'][m]; b=no[no.experiment_group=='free_delivery'][m]
    d,lo,hi,p=ci(a,b); rows.append([lab,a.mean(),b.mean(),d,lo,hi,100*d/a.mean(),p])
er=pd.DataFrame(rows,columns=['metric','control','free_delivery','diff','ci95_low','ci95_high','lift_pct','p_value']).round(4)
out['EXP']=er; print(er.to_string(index=False))
srm=stats.chisquare([len(C),len(T)]).pvalue
bal=pd.crosstab(exp.city,exp.experiment_group); bal_p=stats.chi2_contingency(bal)[1]
print('SRM p',srm,'city balance p',bal_p)
wk=no.groupby(['week_no','experiment_group']).size().unstack()
wk=wk.div([len(C),len(T)]); wk['lift_pct']=100*(wk.free_delivery/wk.control-1)
# bootstrap CI for weekly lift
rng=np.random.default_rng(7); wl=[]
for w in wk.index:
    cnt=no[no.week_no==w].groupby('customer_id').size(); x=u.index.to_series().map(cnt).fillna(0)
    xc=x[u.experiment_group=='control'].values; xt=x[u.experiment_group=='free_delivery'].values
    bs=[xt[rng.integers(0,len(xt),len(xt))].mean()/xc[rng.integers(0,len(xc),len(xc))].mean()-1 for _ in range(300)]
    wl.append(np.percentile(bs,[2.5,97.5])*100)
wk[['lift_ci_low','lift_ci_high']]=np.array(wl); wk=wk.round(4); out['WEEK']=wk; print(wk)
# fee seen by groups at night (does treatment really get free delivery?)
fee=no.groupby('experiment_group').delivery_fee.mean(); print(fee)
# ---- bonus: do night users order more in the day?
nu=set(no.customer_id)
b1=post[post.day_night=='day'].groupby('customer_id').size().reindex(u.index).fillna(0)
pre_cnt=u.n_pre
bonus=pd.DataFrame({'group':['night users','non-night users'],
  'day_orders_per_user_post':[b1[b1.index.isin(nu)].mean(),b1[~b1.index.isin(nu)].mean()],
  'orders_per_user_pre_launch':[pre_cnt[pre_cnt.index.isin(nu)].mean(),pre_cnt[~pre_cnt.index.isin(nu)].mean()]})
bonus['change']=bonus.day_orders_per_user_post*8/8-bonus.orders_per_user_pre_launch  # both windows are 8 weeks
out['BONUS']=bonus.round(3); print(bonus)
# 4-week night forecast: linear trend on weekly night orders (weeks 9-16), drop week-9 if partial
wn=no.groupby('week_no').size(); X=wn.index.values; Y=wn.values
s,i,r,pv,se=stats.linregress(X,Y); fut=np.arange(17,21); fc=i+s*fut
resid=np.std(Y-(i+s*X),ddof=2)
fcdf=pd.DataFrame({'week_no':fut,'forecast_night_orders':fc.round(0),'low_95':(fc-1.96*resid).round(0),'high_95':(fc+1.96*resid).round(0)})
out['FC']=fcdf; out['WN']=wn; print(wn, fcdf)
for k,v in out.items(): v.to_csv(f'outputs/{k}.csv')
json.dump({'srm_p':srm,'city_balance_p':bal_p,'night_fee_by_group':fee.to_dict(),
           'nights':int(q("select count(distinct night_date) n from store_nights").n[0]),
           'store_nights':int(q("select count(*) n from store_nights").n[0]),
           'zero_order_store_nights':int(q("select count(*) n from store_nights where night_orders=0").n[0])},open('outputs/meta.json','w'),indent=1,default=float)
print(open('outputs/meta.json').read())
