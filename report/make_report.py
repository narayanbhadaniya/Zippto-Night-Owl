import pandas as pd, json, re, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4; from reportlab.lib import colors; from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
O='outputs/'; r=lambda n: pd.read_csv(O+n+'.csv',index_col=0)
meta=json.load(open(O+'meta.json')); ub=r('UE_band'); uc=r('UE_city'); ex=r('EXP').set_index('metric'); wk=pd.read_csv(O+'WEEK.csv'); dq=r('DQ'); bo=r('BONUS'); fc=r('FC'); wn=pd.read_csv(O+'WN.csv')
# charts
fig,ax=plt.subplots(figsize=(7,2.8)); col=['#c0392b' if v<0 else '#27ae60' for v in ub.cm_per_order]
ax.bar(ub.hour_band,ub.cm_per_order,color=col); ax.axhline(0,color='k',lw=.8); ax.set_title('Contribution margin per order by hour band (since launch, Rs)')
for i,v in enumerate(ub.cm_per_order): ax.text(i,v+(3 if v>0 else -9),f'{v:.0f}',ha='center')
plt.tight_layout(); plt.savefig('report/img/cm_band.png',dpi=160); plt.close()
fig,ax=plt.subplots(figsize=(7,2.8)); ax.plot(wk.week_no,wk.lift_pct,'o-',color='#2c3e50')
ax.fill_between(wk.week_no,wk.lift_ci_low,wk.lift_ci_high,alpha=.2); ax.axhline(0,color='k',lw=.8)
ax.set_title('Free delivery lift in night orders per user, by week (95% bootstrap CI)'); ax.set_xlabel('week'); ax.set_ylabel('lift %')
plt.tight_layout(); plt.savefig('report/img/novelty.png',dpi=160); plt.close()
ss=getSampleStyleSheet(); B=ss['BodyText']; B.fontSize=9.5; B.leading=12.5
H1=ss['Heading1']; H2=ss['Heading2']; S=ParagraphStyle('s',parent=B,fontSize=8,leading=10)
code=ParagraphStyle('c',fontName='Courier',fontSize=6.6,leading=8)
def T(data,w=None,fs=8):
    t=Table(data,colWidths=w,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#2c3e50')),('TEXTCOLOR',(0,0),(-1,0),colors.white),
      ('FONTSIZE',(0,0),(-1,-1),fs),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f4f6')])])); return t
P=lambda x,s=B: Paragraph(x,s)
st=[]
# ---------- CFO memo (page 1)

st+= [P('CFO memo - Zippto Night Owl (00:00-04:00 IST delivery)',H1),
 P('<b>To:</b> CFO &nbsp; <b>From:</b> Narayan Bhadaniya, Data Analyst &nbsp; <b>Data:</b> 316,981 clean delivered orders, 3 Aug - 22 Nov 2026 (launch 28 Sep)'),
 P('<b>Decision: Do not scale night delivery as it runs today, and stop the free night-delivery offer.</b> Keep nights open only in Bengaluru and Mumbai (near break-even) for 4 more weeks with a fix plan (fewer night stores, night fee kept at Rs 25, minimum basket). Pause nights in Hyderabad and Gurugram unless store-night cost can be cut by roughly half.'),
 P('Evidence',H2),
 P(f'<b>1. Night orders lose money.</b> Since launch a night order earns Rs -21.5 contribution margin against Rs +97.2 for a day order. Nights lost about Rs 6.3 lakh in 8 weeks. The causes are structural: AOV is lower (Rs 475 vs Rs 575), rider cost is higher (Rs 58 vs Rs 34), and the fixed store cost of Rs 2,300 per store-night (16 stores x 56 nights = Rs 20.6 lakh) adds Rs 70 per night order.'),
 P(f'<b>2. The loss depends on volume per store.</b> Bengaluru (Rs -1.8) and Mumbai (Rs -9.4) are close to break-even because each store-night carries about 45 and 40 orders. Hyderabad (Rs -52.1) and Gurugram (Rs -50.7) carry only about 23, so the store cost per order doubles. Night is margin-positive before store cost (about Rs +48.7 per order). The night store model is the problem, not demand.'),
 P(f'<b>3. Free delivery buys orders that do not last and makes the loss bigger.</b> The free-delivery group placed 0.747 night orders per user against 0.650 for control, a +14.9% lift (95% CI +10.3% to +19.4%, p&lt;0.001). The lift decays from +37% in week 9 to 0% in week 16, which looks like a novelty effect. Conversion did not move significantly (+1.7%, p=0.38), and night margin per order falls by Rs 24.6 because the Rs 25 fee is lost. There is no halo effect: night users did not increase their day ordering.'),
 P('Risks and caveats',H2),
 P('- Only 8 weeks of night data, and the habit story could still show up later. The week-16 lift is a single point with a wide CI (-7% to +7%).<br/>'
   '- Store cost is allocated on average. If night stores share fixed costs with day operations, the true incremental cost is lower and Bengaluru and Mumbai become positive.<br/>'
   '- Refunds are not netted out of margin (the cost sheet does not define this). Night refunds are higher (2.7% vs 1.8% of GMV), so the real night margin is slightly worse.<br/>'
   '- Customers outside the experiment and the 0.3% of orders with no customer record were left out of the experiment readout.'),
 PageBreak()]
# ---------- answer table
q=open('sql/03_twelve_questions.sql').read(); parts=re.split(r'^-- (Q\d+)\s*$',q,flags=re.M); qs=dict(zip(parts[1::2],[p.strip() for p in parts[2::2]]))
ans={'Q1':'316,981 delivered orders','Q2':'1 Bengaluru Rs 3,21,23,772; 2 Mumbai Rs 2,91,64,027; 3 Gurugram Rs 1,70,17,373; 4 Hyderabad Rs 1,68,15,853',
'Q3':'16.89%','Q4':'Night Rs 475.08; Day Rs 575.30','Q5':'Night 80.31%; Day 66.58%','Q6':'Night Rs -21.52; Day Rs +97.17',
'Q7':'Hyderabad (Rs -52.14 per night order); Gurugram -50.65; Mumbai -9.41; Bengaluru -1.77','Q8':'85.72% (7,687 of 8,968 night customers)',
'Q9':'Night 2.72%; Day 1.81%','Q10':'3,702 rows (incl. 1,133 exact copies and 123 duplicate refund rows)','Q11':'102,224 rows (all legacy_pos)',
'Q12':'Free delivery 0.7467 vs control 0.6501 night orders per assigned user, a lift of +14.86%'}
text=['How many delivered orders after cleaning (16 wks)?','Net GMV by city since launch, ranked','Share of orders that are night (%)','AOV night vs day','On-time % night vs day',
'Contribution margin per order night vs day','City with most negative CM per night order','Night repeat rate','Refund rate night vs day','Duplicate rows removed','Raw rows in UTC','Experiment: night orders per assigned user, lift']
st+=[P('Answer table - the 12 business questions',H1),P('All on cleaned, delivered orders, with IST timestamps. Night means 00:00-03:59 IST and since launch means on or after 2026-09-28 00:00 IST. The full SQL is in sql/03_twelve_questions.sql.',S)]
st.append(T([['#','Question','Answer']]+[[k,P(text[i],S),P('<b>'+ans[k]+'</b>',S)] for i,k in enumerate(ans)],[1*cm,6.5*cm,10.5*cm]))
st+=[Spacer(1,8),P('Queries',H2)]
for k in ans: st+=[P(f'<b>{k}</b>',S),Preformatted(qs[k],code)]
st.append(PageBreak())
# ---------- M1
st+=[P('M1 - Data quality',H1),P('The cleaning steps are in sql/01_load_and_clean.sql, applied in this order: convert UTC to IST, standardise city names, de-duplicate, remove test orders, then keep delivered orders and link refunds.')]
st.append(T([['Issue / step','Rows']]+[[P(a,S),f'{int(b):,}'] for a,b in dq.values],[13*cm,3*cm]))
st+=[Spacer(1,6),P('<b>Fixes and why they matter.</b> (1) <b>UTC/IST mix:</b> every legacy_pos row (102,224) is stamped in UTC with a "Z" suffix, so I added 5h30m. Without this fix, 17,377 orders would fall in the wrong day/night bucket, because a 22:00 IST order looks like 16:30 and a 02:00 IST order looks like 20:30 the previous day. (2) <b>City spellings:</b> I mapped 13 variants (Bombay, mumbai, BLR, Bangalore, bengaluru with a trailing space, Gurgaon, Hyd and others) to 4 cities, which affected 102,359 rows. (3) <b>Duplicates:</b> 3,702 order_ids appear twice. 1,133 are exact copies, and the rest are the same order logged by both the app (IST) and legacy_pos (UTC), with only the timestamp format and city spelling different. These only show up as duplicates after the timestamps are converted. I kept the app row. (4) <b>Test orders:</b> I removed 900 rows (is_test=True, customer C_TEST_QA, order ids starting with T, GMV Rs 1). (5) <b>Refunds:</b> 10,005 negative rows with status REFUNDED and order_id "&lt;id&gt;-R". I kept them out of the order count and linked them to their parent delivered order to calculate net GMV and refund rate. (6) <b>Cancelled</b> orders (8,661) are excluded.'),
 P('Before cleaning there were 340,249 raw rows. After cleaning there are 316,981 delivered orders (plus 10,005 refunds and 8,661 cancellations in the clean table, 335,647 rows in total).'),PageBreak()]
# ---------- M2
st+=[P('M2 - Unit economics',H1),P('Build-up per order: GMV, then minus discount, then 22% goods margin on (GMV - discount), plus the delivery fee, gives <b>net revenue</b>. From that I subtract the rider cost (by IST hour: Rs 58 at 00-04, Rs 42 at 04-06 and 22-24, otherwise Rs 34), packaging (Rs 7) and the night store cost. The night store cost is Rs 2,300 x 16 night-enabled stores x 56 nights = Rs 20,60,800, charged for every store-night (including any with zero orders, of which there were none) and spread over the night orders. For Q6 I spread it across all night orders, and for Q7 and the city table I spread each city\'s cost over that city\'s night orders.'),
 Image('report/img/cm_band.png',17*cm,6.8*cm)]
st.append(T([list(ub.columns)]+ub.astype(str).values.tolist(),fs=7))
st+=[Spacer(1,6),T([list(uc.columns)]+uc.astype(str).values.tolist(),fs=7),Spacer(1,6),
 P('<b>Are night orders margin-positive?</b> No. They are Rs -21.5 per order overall and negative in every city. Before the store cost they would be about Rs +48.7, so the result depends entirely on store-night utilisation. At the current night AOV and costs, a store-night needs about 47 orders to break even (2,300 / 48.7), and Bengaluru and Mumbai are already close to that.'),PageBreak()]
# ---------- M4
st+=[P('M4 - Experiment readout: free night delivery vs control',H1),
 P(f'<b>Randomisation check.</b> 21,098 free-delivery users vs 20,902 control users. The sample-ratio-mismatch test gives p={meta["srm_p"]:.2f}, the city balance chi-square gives p={meta["city_balance_p"]:.2f}, and an A/A check on pre-launch orders per user gives 3.408 vs 3.414 (p=0.83). Randomisation looks sound. <b>Treatment delivered?</b> Yes: the average night delivery fee was Rs 0 for treatment and Rs 25 for control. The analysis is intention-to-treat over all assigned users, with Welch t-tests and 95% CIs.')]
st.append(T([['Metric','Control','Free del.','Diff','95% CI','Lift %','p']]+[[P(m,S),f'{a:.3f}',f'{b:.3f}',f'{d:+.3f}',f'[{l:.3f}, {h:.3f}]',f'{x:+.1f}',f'{p:.3f}'] for m,(a,b,d,l,h,x,p) in ex.iterrows()],[6*cm,1.6*cm,1.6*cm,1.6*cm,3.2*cm,1.4*cm,1.2*cm],fs=7))
st+=[Spacer(1,6),Image('report/img/novelty.png',17*cm,6.8*cm),
 P('<b>Read-out.</b> Free delivery raises <i>frequency</i> (+14.9% night orders per user, with a CI on the lift of about +10% to +19%), but not <i>conversion</i> (more users trying nights: +1.7%, not significant) or <i>AOV</i> (+0.2%, not significant). Night <i>margin</i> per order falls by Rs 24.6, and night margin per assigned user goes from Rs -5.4 to Rs -24.6. <b>Novelty effect:</b> the lift falls from +37% in week 9 to +7% in week 15 and 0% in week 16, so the long-run effect may be close to zero.'),
 P('<b>Could the result be wrong?</b> (a) Per-user order counts are skewed, so the t-test CI is approximate. Weekly bootstrap CIs agree with it. (b) The 8-week average hides the decay, so the headline +14.9% overstates the steady state. (c) Spill-over: day orders did not change (+1.0%, p=0.28), so there is no cannibalisation and no halo. (d) The analysis covers assigned users only, and the effect on non-assigned or new users is unknown. (e) Making many comparisons raises the false-positive risk, but the main frequency and margin effects have p&lt;0.001.'),PageBreak()]
# ---------- M5/M7/bonus
b=bo.set_index('group')
st+=[P('M5 - Dashboard',H1),P('The dashboard is a Streamlit app (app.py in the repo). It shows KPI cards for orders, GMV, net GMV, AOV, margin per order, on-time % and night repeat %. Filters cover period, city, hour band, week range and experiment group. The tabs are Overview, Unit economics, Experiment (weekly novelty curve) and Drill-down (city, then store, then hour, then date). It reads the same cleaned table the SQL produces, so its numbers tie back to the answer table.'),
 P('M7 - AI judgment',H1),
P('<b>Where AI helped:</b> I used AI to speed up the routine parts: writing the first draft of the SQLite cleaning queries and window functions, building the city-name mapping, laying out the Streamlit dashboard and drafting the memo wording.<b>How I checked it:</b> I did not trust any output until I had checked it against the data. I profiled the raw file myself (value counts on city, source_system and status, plus a duplicate check on order_id) and tracked the row count from raw to clean at every step. I recalculated Q1-Q12 separately in pandas and matched them to the SQL results. I also filtered the dashboard to match Q3, Q4 and Q6 and confirmed it showed the same numbers.<b>Where it was wrong:</b> (1) For de-duplication, AI first suggested <i>SELECT DISTINCT</i> on whole rows. That caught only the 1,133 exact copies. The other 2,569 duplicates were the same order logged twice, once in UTC and once in IST, often with a different city spelling, so they did not look identical. I found them only by de-duplicating on order_id after converting all timestamps to IST, which gave the correct 3,702. (2) Its first store-cost query used a correlated subquery that re-ran for every one of the 317k rows. It never finished, so I rewrote it to pre-aggregate the store-nights once and join the result. (3) It first spread the night store cost over all orders, including day orders. That made night orders look less loss-making than they really are. The cost sheet says this cost belongs only to night orders, so I fixed the allocation and the night margin dropped to Rs -21.5 per order.'),
 P('Bonus analysis',H1),
 P(f'<b>Do night users order more during the day too?</b> No. Night users placed {b.loc["night users","orders_per_user_pre_launch"]:.2f} orders per user in the 8 weeks before launch and {b.loc["night users","day_orders_per_user_post"]:.2f} day orders in the 8 weeks after, which is flat. Non-night users went from {b.loc["non-night users","orders_per_user_pre_launch"]:.2f} to {b.loc["non-night users","day_orders_per_user_post"]:.2f}. Night orders add to day demand but do not grow it, so the "habit" argument has no support in day behaviour.'),
 P('<b>4-week night demand forecast</b> (linear trend on weekly night orders, weeks 9-16; ±1.96 x residual SD):')]
st.append(T([['Week','Forecast','Low 95','High 95']]+fc.astype(int).astype(str).values.tolist(),fs=8))
st+=[P('Night volume is drifting down by about 52 orders a week (3,946 in week 9 to 3,538 in week 16) as the free-delivery novelty fades. Store cost is fixed, so the margin per night order will get worse unless costs are cut.',S),
 P('<b>Ask-the-data chat:</b> not built. It is the next step: a small LLM-to-SQL layer over zippto.db that answers only from the cleaned tables and shows the SQL it ran.',S)]
SimpleDocTemplate('report/Zippto_Night_Owl_Report.pdf',pagesize=A4,leftMargin=1.6*cm,rightMargin=1.6*cm,topMargin=1.4*cm,bottomMargin=1.4*cm,title='Zippto Night Owl Report').build(st)
