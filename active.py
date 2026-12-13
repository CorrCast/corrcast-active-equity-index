"""CorrCast Active Equity Index. Python 3.10+."""
import sys
from math import floor, ceil
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

FIELDS = ['Gap','Early','Entry','Close','VXMove']


def inputs(path):
    if not path:
        rng = np.random.default_rng(345)
        dates = pd.bdate_range('2009-09-28',periods=1877)
        changes = rng.normal(0, [0.007,5,10,.6],(len(dates),4))
        gap,pre,day,vx = changes.T
        close = 1500+np.cumsum(day+pre)
        return pd.DataFrame(dict(Gap=gap,Early=close-day-pre,Entry=close-day,
                                 Close=close,VXMove=vx),index=dates),None
    if path.lower().endswith('.csv'):
        return pd.read_csv(path,parse_dates=['Date'],index_col='Date')[FIELDS],None
    with pd.ExcelFile(path,engine='openpyxl') as f:
        cache = f.parse('Analysis',index_col=0,usecols='A:AD')
        spy = f.parse('SPY ETF Overnight Price Changes',index_col=0,usecols='A:E')
        vx = f.parse('VX Futures',index_col=0,usecols='A:E')
    d = cache.iloc[:,[0,1,2,4]].copy()
    d.columns = FIELDS[:4]
    gap = spy.Open/spy.Close.shift()-1
    np.testing.assert_allclose(gap.reindex(d.index).fillna(0),d.Gap,rtol=0,atol=1e-9)
    d['VXMove'] = (vx.Close-vx.Open).reindex(d.index)
    print('Unmatched SPY and VX dates', (~d.index.isin(spy.index)).sum(),d.VXMove.isna().sum())
    return d,cache


def replay(d):
    if len(d)<12 or d.index.has_duplicates or not d.index.is_monotonic_increasing:
        raise ValueError('Use at least 12 distinct dates in order')
    if not np.isfinite(d[FIELDS[:4]].values).all() or np.isinf(d.VXMove).any():
        raise ValueError('Invalid input')
    o = pd.DataFrame(index=d.index)
    o.index.name = 'Date'
    move = (d.Close-d.Entry)*50
    flags = [(d.Gap>0)&(d.Entry<d.Early),d.Entry>d.Early]
    for name,flag in zip(['A','B'],flags):
        o[name] = (move-1.70).where(flag & (move!=0),0.)
    a,b = o.A.tolist(),o.B.tolist()
    avg_a,avg_b,chosen = [],[],[0.]
    modes = ['Flat']*len(o)
    for i in range(8,len(o)):
        if i>8:
            if sum(chosen[-2:]) > sum(chosen[-6:])/len(chosen[-6:]):
                modes[i] = 'A'
            elif sum(avg_b[-6:]) <= sum(avg_a[-6:]):
                modes[i] = 'A' if avg_a[-1]<avg_b[-1] else 'B'
            chosen.append({'A':a[i],'B':b[i],'Flat':0.}[modes[i]])
        avg_a.append(sum(a[i-4:i+1])/5)
        avg_b.append(sum(b[i-4:i+1])/5)
    o['Mode'] = modes
    o['Eligible'] = ((o.Mode=='A')&flags[0])|((o.Mode=='B')&flags[1])
    o['ES pnl'] = [0.]*8+chosen
    o['VX available'] = d.VXMove.notna()
    o['VX pnl'] = (-1000*d.VXMove.fillna(0)).where(o['ES pnl']!=0,0.)
    o['Fixed'] = 10000+o['ES pnl'].cumsum()
    o['Paired'] = o.Fixed+o['VX pnl'].cumsum()
    # Preserve signal history, but count flat-price entries and charge their fee.
    o['Entry test'] = 10000+((move-1.70)-1000*d.VXMove.fillna(0)).where(o.Eligible,0.).cumsum()
    capital,counts = [10000.],[0]
    for pnl in chosen[1:]:
        x = capital[-1]/10000
        count = floor(x+.5) if x>=0 else ceil(x-.5)
        counts.append(count)
        capital.append(capital[-1]+count*pnl)
    o['Contracts'] = [0]*8+counts
    o['Scaled'] = [10000.]*8+capital
    o['Reference'] = 10000*d.Close/d.Close.iloc[0]
    for name in ['Fixed','Paired','Scaled','Reference','Entry test']:
        o[name+' DD'] = o[name]/o[name].cummax()-1
    return o


def check(d,o,cache):
    if cache is not None:
        for j,key in [(14,'A'),(15,'B'),(18,'ES pnl'),(23,'Scaled'),(24,'Reference'),
                      (27,'VX pnl'),(29,'Paired'),(30,'Fixed')]:
            np.testing.assert_allclose(o[key],cache.iloc[:,j-2].fillna(0),rtol=0,atol=1e-6,err_msg=key)
    shock = d.copy()
    shock.iloc[-1,3] += 20
    assert o.Eligible.equals(replay(shock).Eligible)
    assert not (o.loc[~o.Eligible,'ES pnl']!=0).any()


def report(o,label):
    names = ['Fixed','Paired','Scaled','Reference','Entry test']
    stats = pd.DataFrame(index=names)
    stats['End'] = o[names].iloc[-1]
    stats['Return'] = stats.End/10000-1
    stats['CAGR'] = (stats.End/10000)**(365.25/(o.index[-1]-o.index[0]).days)-1
    stats['Max DD'] = [o[n+' DD'].min() for n in names]
    annual = o[names].groupby(o.index.year).last()
    annual = annual/annual.shift().fillna(10000)-1
    print(stats,annual,sep='\n')
    teal,navy,orange = '#007D76','#173650','#BB5225'
    fig,axes=plt.subplots(2,2,figsize=(14,8))
    fig.subplots_adjust(top=.80,bottom=.13,left=.08,right=.96,wspace=.23,hspace=.53)
    fig.text(.06,.925,'CorrCast   /   Active Equity Index',fontsize=25,color=navy,weight='bold')
    fig.text(.06,.86,f'{label}    •    {o.index[0]:%d %b %Y} – {o.index[-1]:%d %b %Y}    •    INITIAL BALANCE $10,000',color=teal,weight='bold')
    a,b,c,e=axes.flat
    for ax,title in zip(axes.flat,['Fixed contracts  /  balance ($ thousands)','Drawdown from peak (%)','Equity sizing  /  balance ($ thousands)','Annual profit by leg ($ thousands)']):
        ax.set_title(title,loc='left',weight='bold',color=navy,pad=10)
        ax.spines[:].set_visible(False)
        ax.grid(axis='y',alpha=.2)
        ax.tick_params(length=0,labelsize=9)
    for n,color in [('Fixed',navy),('Paired',teal),('Scaled',orange)]:
        if n!='Scaled':
            a.plot(o.index,o[n]/1000,label=n,color=color)
        b.plot(o.index,o[n+' DD']*100,color=color,lw=1.2,label=n)
        if n!='Paired':
            c.plot(o.index,o[n]/1000,color=color,label=n)
    for n,color,offset in [('ES pnl',navy,-.2),('VX pnl',teal,.2)]:
        e.bar(annual.index+offset,o[n].groupby(o.index.year).sum()/1000,width=.38,color=color,label=n)
    for ax in axes.flat:
        ax.legend(frameon=False,ncol=3,fontsize=8)
    fig.text(.06,.035,'Simulated results. Paired includes short VX. Scaled changes ES size only. First and last years are partial. VX execution is unverified.',color=navy)
    fig.savefig('equity.png',dpi=150)
    plt.close(fig)
    with pd.ExcelWriter('Active_Equity_Review.xlsx',engine='xlsxwriter',datetime_format='yyyy-mm-dd') as writer:
        for name,frame in [('Summary',stats),('Annual',annual),('Daily',o)]:
            frame.to_excel(writer,sheet_name=name)
            ws=writer.sheets[name]
            ws.freeze_panes(1,1)
            ws.set_column(0,0,18)
            for j,col in enumerate(frame.columns,1):
                fmt='0.00%' if name=='Annual' or col.endswith('DD') or col in ['Return','CAGR'] else '#,##0.00'
                ws.set_column(j,j,18,writer.book.add_format({'num_format':fmt}))
            if name=='Summary':
                ws.write('A8',label)
                ws.write('A9','Entry test includes zero-move ES entries. Reference tracks normalized ES closes. VX costs and timing are unverified.')
                ws.insert_image('A11','equity.png',{'x_scale':.5,'y_scale':.5})
    o.to_csv('daily.csv')


if __name__=='__main__':
    path=sys.argv[1] if len(sys.argv)>1 else None
    data,cache=inputs(path)
    out=replay(data)
    check(data,out,cache)
    report(out,'WORKBOOK REPLAY' if path else 'SYNTHETIC DEMO')
