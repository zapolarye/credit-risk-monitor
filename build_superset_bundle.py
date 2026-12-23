"""Build a portable Superset 5.x dashboard import bundle from aggregate data."""
import argparse, json, sqlite3, uuid, zipfile
from datetime import datetime,timezone
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parent
VERSION='1.0.0'
def uid(name): return str(uuid.uuid5(uuid.NAMESPACE_URL,'https://github.com/zapolarye/credit-risk-monitor/'+name))
def ratio(n,d):return f'1.0 * SUM({n}) / NULLIF(SUM({d}), 0)'
def m(name,expression,fmt=',.0f',desc=None):
    return dict(metric_name=name,verbose_name=name,metric_type='sum',expression=expression,description=desc,d3format=fmt,extra={},warning_text=None)
def sm(col,label=None,fmt=',.0f'): return m(label or col,'SUM('+col+')',fmt)
METRICS={
 'portfolio_summary':[sm('clients','Clients'),sm('next_month_defaults','Observed defaults'),m('Default share',ratio('next_month_defaults','clients'),'.2%'),m('September 1+ share',ratio('september_late_1plus','clients'),'.2%'),m('September 2+ share',ratio('september_late_2plus','clients'),'.2%'),sm('positive_bill_ntd','Positive bill, NT$','~s'),m('Positive bill in 2+ share',ratio('late_2plus_bill_ntd','positive_bill_ntd'),'.2%')],
 'monthly_monitor':[m('1+ months late',ratio('late_1plus','clients'),'.1%'),m('2+ months late',ratio('late_2plus','clients'),'.1%'),m('3+ months late',ratio('late_3plus','clients'),'.1%'),m('Utilization proxy',ratio('positive_bill_ntd','credit_limit_ntd'),'.1%'),sm('positive_bill_ntd','Positive bill, NT$','~s')],
 'risk_by_stage':[m('Default share',ratio('defaults','clients'),'.1%'),sm('clients','Clients'),sm('defaults','Observed defaults'),sm('positive_bill_ntd','Positive bill, NT$','~s')],
 'risk_by_limit':[m('Default share',ratio('defaults','clients'),'.1%'),sm('clients','Clients'),sm('defaults','Observed defaults'),sm('positive_bill_ntd','Positive bill, NT$','~s')],
 'risk_matrix':[m('Default share',ratio('defaults','clients'),'.1%'),sm('clients','Clients'),sm('defaults','Observed defaults')],
 'roll_matrix':[m('Transition share',ratio('transitions','from_clients'),'.1%'),sm('transitions','Transitions')],
 'migration_trend':[sm('transitions','Transitions')],
}
def chart(name,table,viz,params,desc):
    i=len(CHARTS)+1
    config=dict(slice_name=name,description=desc,viz_type=viz,params=dict(viz_type=viz,datasource='1__table',adhoc_filters=[],extra_form_data={},time_range='No filter',row_limit=10000,**params),cache_timeout=None,uuid=uid('chart/'+name),version=VERSION,dataset_uuid=uid('dataset/'+table))
    CHARTS.append((i,config))
    return i
CHARTS=[]
def big(name,metric,fmt,subtitle):
    return chart(name,'portfolio_summary','big_number_total',dict(metric=metric,header_font_size=0.36,subheader=subtitle,subheader_font_size=0.13,y_axis_format=fmt),subtitle)
def series(name,table,x,metrics,fmt,viz='echarts_timeseries_line',groupby=None,desc='',**kwargs):
    return chart(name,table,viz,dict(x_axis=x,metrics=metrics,groupby=groupby or [],color_scheme='supersetColors',show_legend=len(metrics)>1 or bool(groupby),x_axis_format='smart_date' if x=='month' else '',x_ticks_layout='auto',y_axis_format=fmt, rich_tooltip=True,show_markers=True,show_value=viz.endswith('bar'),truncateXAxis=False,truncateYAxis=False,sort_series_type='name',sort_series_ascending=True,order_desc=False,**kwargs),desc)
def heat(name,table,x,y,metric,desc):
    return chart(name,table,'heatmap_v2',dict(x_axis=x,groupby=y,metric=metric,linear_color_scheme='schemeRdPu',show_values=True,show_legend=True,show_percentage=False,sort_x_axis='alpha_asc',sort_y_axis='alpha_asc',y_axis_format='.1%',value_bounds=[0,1],normalize_across='heatmap_v2',queryFields={'metric':'metrics'}),desc)
a=big('01 · Client portfolio','Clients',',.0f','September 2005 · clients')
b=big('02 · Observed default rate','Default share','.2%','Next month · outcome, not model PD')
c=big('03 · September 1+ delinquency','September 1+ share','.2%','Positive delay codes')
d=big('04 · September 2+ delinquency','September 2+ share','.2%','At least 2 months delay')
e=series('05 · Delinquency trend','monthly_monitor','month',['1+ months late','2+ months late','3+ months late'],'.1%',desc='Share of the fixed 30,000 clients with positive delay, 2+ and 3+ months.')
f=series('06 · Default rate by September status','risk_by_stage','stage',['Default share'],'.1%',viz='echarts_timeseries_bar',desc='Actual October default share by preceding September repayment state.')
g=heat('07 · Roll-rate matrix · Apr–Sep','roll_matrix','to_stage','from_stage','Transition share','Pooled transition share from the source stage over five observed month transitions; 1-month source cohort only 34 observations.')
h=series('08 · Default rate by credit-limit band','risk_by_limit','limit_band',['Default share'],'.1%',viz='echarts_timeseries_bar',desc='Descriptive outcome rate, not a credit policy or causal effect.')
i=series('09 · Observed defaults by credit-limit band','risk_by_limit','limit_band',['Observed defaults'],',.0f',viz='echarts_timeseries_bar',desc='Absolute default volume for prioritization.')
j=series('10 · Month-to-month migration volume','migration_trend','month',['Transitions'],',.0f',viz='echarts_timeseries_bar',groupby=['migration'],desc='Client-month transitions classified by movement of ordinal delay bucket.',stack='Stack')
k=big('11 · Positive billed balance','Positive bill, NT$','~s','NT$ · September statement-based proxy')
l=big('12 · 2+ share of positive billed balance','Positive bill in 2+ share','.1%','NT$ · exposure proxy, not EAD')

def build(db_path,out):
    db_uuid=uid('database')
    files={}
    def save(path,body):files['credit_risk_monitor/'+path]=yaml.safe_dump(body,sort_keys=False,allow_unicode=True)
    save('metadata.yaml',dict(version=VERSION,type='Dashboard',timestamp=datetime.now(timezone.utc).isoformat()))
    save('databases/Credit_Risk_Warehouse.yaml',dict(database_name='Credit Risk Warehouse',sqlalchemy_uri='sqlite:///'+str(db_path),cache_timeout=None,expose_in_sqllab=True,allow_run_async=False,allow_ctas=False,allow_cvas=False,allow_dml=False,allow_csv_upload=False,extra=dict(metadata_params={},engine_params={},metadata_cache_timeout={},schemas_allowed_for_csv_upload=[],disable_drill_to_detail=True),uuid=db_uuid,version=VERSION))
    with sqlite3.connect(ROOT/'outputs/risk_warehouse.sqlite') as con:
        for table,metrics in METRICS.items():
            cols=[dict(column_name=row[1],verbose_name=None,is_dttm=False,is_active=True,type='VARCHAR' if row[2]=='TEXT' else 'BIGINT',groupby=True,filterable=True,description=None,expression=None,python_date_format=None) for row in con.execute('PRAGMA table_info('+table+')')]
            save('datasets/Credit_Risk_Warehouse/'+table+'.yaml',dict(table_name=table,main_dttm_col=None,description='Aggregated UCI credit-card risk monitoring, no client-level identifiers.',offset=0,cache_timeout=None,schema=None,sql=None,filter_select_enabled=True,uuid=uid('dataset/'+table),version=VERSION,database_uuid=db_uuid,columns=cols,metrics=metrics))
    for idx,cfg in CHARTS:save('charts/chart_'+str(idx).zfill(2)+'.yaml',cfg)
    position={'DASHBOARD_VERSION_KEY':'v2','ROOT_ID':{'id':'ROOT_ID','type':'ROOT','children':['GRID_ID']},'GRID_ID':{'id':'GRID_ID','type':'GRID','children':[],'parents':['ROOT_ID']},'HEADER_ID':{'id':'HEADER_ID','type':'HEADER','meta':{'text':'Credit Risk Monitor | Portfolio BI'}}}
    rows=[([a,b,c,d], [3,3,3,3],22),([k,l],[6,6],22),([e,f],[6,6],50),([g,j],[6,6],52),([h,i],[6,6],48)]
    for r,(indices,widths,height) in enumerate(rows):
        rid=f'ROW-{r+1:02}';position['GRID_ID']['children'].append(rid)
        position[rid]=dict(type='ROW',id=rid,children=[],parents=['ROOT_ID','GRID_ID'],meta={'background':'BACKGROUND_TRANSPARENT'})
        for idx,w in zip(indices,widths):
            chartcfg=CHARTS[idx-1][1];cid=f'CHART-{idx:02}'
            position[rid]['children'].append(cid)
            position[cid]=dict(type='CHART',id=cid,children=[],parents=['ROOT_ID','GRID_ID',rid],meta=dict(chartId=idx,width=w,height=height,sliceName=chartcfg['slice_name'],uuid=chartcfg['uuid']))
    rid='ROW-NOTES';position['GRID_ID']['children'].append(rid)
    position[rid]=dict(type='ROW',id=rid,children=['MARKDOWN-NOTES'],parents=['ROOT_ID','GRID_ID'],meta={'background':'BACKGROUND_TRANSPARENT'})
    position['MARKDOWN-NOTES']=dict(type='MARKDOWN',id='MARKDOWN-NOTES',children=[],parents=['ROOT_ID','GRID_ID',rid],meta={'width':12,'height':26,'code':'''### Executive takeaways · historical cohort
- **22.12%** of 30,000 clients defaulted on the next-month payment. This is one observed outcome, not modelled PD or loss.
- September positive-delay share reached **22.73%**, versus **10.26%** in April. The 1-month code appears rarely before September, so interpret the break with caution.
- The 2+ September stage contains **3,130 clients**, of whom **2,177 (69.55%)** defaulted next month. Prioritize root-cause review, not automatic credit rejection.
- Among credit-limit bands, <50k NT$ has the highest default share; 50–149k NT$ has the largest count. These are associations, not causal evidence.
- No personal identifiers are in this analytical warehouse. Bills are statement balance proxies, not EAD; negative bill values are clipped at zero. Source: [UCI Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), CC BY 4.0. Apr–Sep 2005; outcome following September.'''} )
    notes_css='.dashboard-content { background: #fcf0f5; } .dashboard-component-chart-holder { border-radius: 12px; }'
    label_colors={'Clients':'#BD3473','Observed defaults':'#C6326F','Default share':'#BD3473','1+ months late':'#C43478','2+ months late':'#8252A9','3+ months late':'#4A355C','Positive bill, NT$':'#BD3473','Transitions':'#D54D8C','Worsened':'#C43478','Improved':'#469B87','Unchanged':'#C2A5BA'}
    metadata=dict(color_scheme='supersetColors',label_colors=label_colors,refresh_frequency=0,default_filters='{}',expanded_slices={},native_filter_configuration=[dict(id='NATIVE_FILTER-month',controlValues=dict(enableEmptyFilter=False,defaultToFirstItem=False,multiSelect=True,searchAllOptions=False,inverseSelection=False),name='Month · trend & transitions only',filterType='filter_select',targets=[dict(column={'name':'month'},datasetUuid=uid('dataset/monthly_monitor'))],defaultDataMask=dict(extraFormData={},filterState={},ownState={}),cascadeParentIds=[],scope={'rootPath':['ROOT_ID'],'excluded':[a,b,c,d,k,l,f,h,i]},type='NATIVE_FILTER',description='The September KPIs and default-outcome charts remain fixed; this filter affects only trend and transition charts.',chartsInScope=[e,g,j],tabsInScope=[])])
    save('dashboards/Credit_Risk_Monitor.yaml',dict(dashboard_title='Credit Risk Monitor | Portfolio BI',description='Historical credit-card risk monitoring: 30,000 clients, six months, thirteen SQL quality checks.',css=notes_css,slug='credit-risk-monitor',uuid=uid('dashboard'),position=position,metadata=metadata,version=VERSION,published=True))
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,body in files.items():z.writestr(name,body)
    print(f'Built {out}: {len(files)} YAML files, {len(CHARTS)} charts.')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--database-path',default=str(ROOT/'outputs/risk_warehouse.sqlite'));ap.add_argument('--output',type=Path,default=ROOT/'outputs/credit_risk_dashboard.zip');args=ap.parse_args();build(args.database_path,args.output)
