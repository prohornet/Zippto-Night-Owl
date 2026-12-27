import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    o = pd.read_csv('data/orders_clean.csv.gz', parse_dates=['d'])
    s = pd.read_csv('data/store_nights.csv', parse_dates=['d'])
    o['week'] = (o.d - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    o['hour_band'] = pd.cut(o.hr, [-1, 3, 9, 15, 21, 23], labels=['00-04 Night', '04-10', '10-16', '16-22', '22-24']).astype(str)
    # share the night store cost over that store-night's orders (since launch only)
    s['share'] = s.cost / s.orders
    o = o.merge(s[['store_id', 'd', 'share']], on=['store_id', 'd'], how='left')
    o['store_cost'] = o.share.where(o.hr < 4, 0).fillna(0)
    o['margin'] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    return o

o = load()
st.title('Zippto Night Owl: are night orders making money?')
st.sidebar.header('Filters')
city = st.sidebar.multiselect('City', sorted(o.city.unique()), sorted(o.city.unique()))
band = st.sidebar.multiselect('Hour band', ['00-04 Night', '04-10', '10-16', '16-22', '22-24'], ['00-04 Night'])
weeks = st.sidebar.slider('Week (night launch = week 9)', 1, 16, (9, 16))
grp = st.sidebar.multiselect('Experiment group', ['control', 'free_delivery'], ['control', 'free_delivery'])
f = o[o.city.isin(city) & o.hour_band.isin(band) & o.week.between(*weeks) & o.experiment_group.isin(grp)]
if f.empty:
    st.warning('No orders match these filters.')
    st.stop()

c = st.columns(6)
c[0].metric('Orders', f'{len(f):,}')
c[1].metric('GMV (Rs)', f'{f.gmv.sum()/1e6:.2f} M')
c[2].metric('AOV (Rs)', f'{f.gmv.mean():.2f}')
c[3].metric('Margin/order (Rs)', f'{f.margin.mean():.2f}')
c[4].metric('Repeat rate', f'{(f.customer_id.value_counts() >= 2).mean()*100:.2f}%')
c[5].metric('On-time', f'{f.on_time.mean()*100:.2f}%')
st.caption('Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store share. '
           'Repeat rate = customers with 2+ orders within the selection.')

def summary(by):
    g = f.groupby(by)
    return pd.DataFrame({'orders': g.size(), 'gmv': g.gmv.sum(), 'aov': g.gmv.mean(),
                         'margin_per_order': g.margin.mean(), 'on_time_pct': g.on_time.mean() * 100}).round(2)

a, b = st.columns(2)
a.subheader('Margin per order by week'); a.line_chart(summary('week').margin_per_order)
b.subheader('Orders by week and group'); b.line_chart(f.groupby(['week', 'experiment_group']).size().unstack())
st.subheader('By city'); st.dataframe(summary('city'), use_container_width=True)
st.subheader('By hour band'); st.dataframe(summary('hour_band'), use_container_width=True)

st.subheader('Drill down: city, store, orders')
dc = st.selectbox('City to drill into', sorted(f.city.unique()))
st.dataframe(summary('store_id').loc[sorted(f[f.city == dc].store_id.unique())], use_container_width=True)
ds = st.selectbox('Store', sorted(f[f.city == dc].store_id.unique()))
st.dataframe(f[f.store_id == ds][['order_id', 'd', 'hr', 'gmv', 'discount', 'delivery_fee', 'refund', 'margin']].head(500),
             use_container_width=True)
