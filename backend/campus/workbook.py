"""Runtime XLSX report for a detached, consistent simulated-campus snapshot."""
import io
import xlsxwriter


def build_workbook(rows, context, scenarios=()):
    out=io.BytesIO()
    with xlsxwriter.Workbook(out, {'in_memory': True, 'strings_to_formulas': False, 'strings_to_urls': False}) as wb:
        title=wb.add_format({'bold':True,'font_size':20,'font_color':'#FFFFFF','bg_color':'#18332C'})
        header=wb.add_format({'bold':True,'font_color':'#FFFFFF','bg_color':'#28604F','text_wrap':True,'valign':'vcenter'})
        integer=wb.add_format({'num_format':'#,##0'})
        decimal=wb.add_format({'num_format':'#,##0.00'})
        currency=wb.add_format({'num_format':'"₹" #,##0.00'})
        pct=wb.add_format({'num_format':'0.0%'})
        editable=wb.add_format({'font_color':'#175DB1','bg_color':'#E8F0FC','num_format':'#,##0.00'})
        caption=wb.add_format({'font_color':'#566861','text_wrap':True,'valign':'top'})
        dash=wb.add_worksheet('Executive Dashboard')
        plan=wb.add_worksheet('Fleet Planning')
        dash.hide_gridlines(2); plan.hide_gridlines(2)
        sheets={};cols={}
        for name,data in rows.items():
            ws=wb.add_worksheet({'Facilities':'Warehouse Operations','Robots':'Robot Analytics','Parcels':'Parcel Analytics','Recovery_Events':'Recovery Events'}.get(name,name));sheets[name]=ws;ws.hide_gridlines(2);ws.freeze_panes(1,1)
            keys=list(data[0]) if data else (['seconds','robot','from_cell','to_cell','cycle_size'] if name=='Recovery_Events' else [])
            cols[name]={k:x for x,k in enumerate(keys)}
            for c,k in enumerate(keys):
                ws.write(0,c,k,header);ws.set_column(c,c,min(35,max(15,len(k)+3)))
            ws.set_row(0,30)
            for r,row in enumerate(data,1):
                for c,k in enumerate(keys):
                    v=row.get(k)
                    if v is not None:ws.write(r,c,v,editable if name=='Assumptions' else decimal if isinstance(v,float) else None)
            if keys:ws.autofilter(0,0,len(data),len(keys)-1)
        parcels=sheets['Parcels']
        if rows['Parcels']:
            from xlsxwriter.utility import xl_col_to_name
            keys=cols['Parcels']
            start=len(keys)
            for c,(left,right,label) in enumerate([
                ('arrival_s','registered_s','Arrival to register (s)'),
                ('registered_s','stored_s','Register to storage (s)'),
                ('stored_s','dispatched_s','Storage to dispatch (s)'),
                ('arrival_s','dispatched_s','Arrival to dispatch (s)'),
            ],start):
                parcels.write(0,c,label,header)
                parcels.set_column(c,c,23)
                for r,item in enumerate(rows['Parcels'],1):
                    l=f'{xl_col_to_name(keys[left])}{r+1}'
                    h=f'{xl_col_to_name(keys[right])}{r+1}'
                    value=item[right]-item[left] if item[right] is not None and item[left] is not None else ''
                    parcels.write_formula(r,c,f'=IF(COUNT({l},{h})=2,{h}-{l},"")',integer,value)
            parcels.autofilter(0,0,len(rows['Parcels']),start+3)
        def ref(name,key):
            from xlsxwriter.utility import xl_col_to_name
            col=xl_col_to_name(cols[name][key]); return f"'{sheets[name].name}'!{col}2:{col}{len(rows[name])+1}"
        def asum(key):return ref('Assumptions',key)
        def driver_formula(key, expression):
            return f'IF(COUNT({asum(key)})=1,{expression},"")'
        def total(key):return 'SUM('+ref('Facilities',key)+')'
        dash.set_column('A:A',34);dash.set_column('B:B',24);dash.set_column('C:C',3);dash.set_column('D:H',15)
        dash.merge_range('A1:H2','SORTIVA  |  Operations',title)
        dash.merge_range('A3:H3',f"Simulation snapshot • {context['terminal'] or ('RUNNING' if context['running'] else 'PAUSED')} • {context['time']} simulated seconds • {context['policy']}",caption)
        dash.write_row('A5',['Campus metric','Value'],header)
        # Excel recalculates formulas after editable cost assumptions are changed.
        metrics=[('Parcels scheduled',total('total'),integer),('Parcels received',total('received'),integer),('Parcels registered',total('registered'),integer),('Parcels dispatched',total('dispatched'),integer),('Outstanding parcels','B6-B9',integer),('Completion rate','IFERROR(B9/B6,0)',pct),('Active fleet',total('robots'),integer),('Campus throughput / h',f"IFERROR(B9*3600/{max(1,context['time'])},0)",decimal),('Battery draw (kWh)',total('robot_wh')+'/1000',decimal),('Charging grid (kWh)',total('charge_grid_wh')+'/1000',decimal),('Process grid (kWh)',total('process_wh')+'/1000',decimal),('Grid electricity incurred',driver_formula("electricity_inr_kwh",f"(B15+B16)*{asum('electricity_inr_kwh')}"),currency),('Fleet CAPEX assumption',driver_formula("robot_cost_inr",f"B12*{asum('robot_cost_inr')}"),currency),('Recovery moves',total('recovery_count'),integer),('Robot wait (hours)',total('wait_s')+'/3600',decimal),('Depleted robots',total('depleted'),integer)]
        # Rows 6–21; correct explicit links to the grid-energy rows.
        sums=lambda k:sum(r[k] for r in rows['Facilities'])
        a=rows['Assumptions'][0];total_parcels=sums('total');done=sums('dispatched');fleet=sums('robots')
        battery=sums('robot_wh')/1000;grid=sums('charge_grid_wh')/1000;process=sums('process_wh')/1000
        values=[total_parcels,sums('received'),sums('registered'),done,total_parcels-done,done/total_parcels if total_parcels else 0,fleet,done*3600/max(1,context['time']),battery,grid,process,(grid+process)*a['electricity_inr_kwh'],fleet*a['robot_cost_inr'],sums('recovery_count'),sums('wait_s')/3600,sums('depleted')]
        for i,((label,formula,fmt),value) in enumerate(zip(metrics,values),5):
            dash.write(i,0,label);dash.write_formula(i,1,'='+formula,fmt,value)
        dash.write('A26','Grid electricity / dispatched parcel');dash.write_formula('B26','=IF(AND(B9>0,ISNUMBER(B17)),B17/B9,"")',currency,values[11]/done if done else '')
        dash.write('A27','Outstanding battery refill (kWh)');dash.write_formula('B27',f'=IF({asum("efficiency")}>0,MAX(0,B14/{asum("efficiency")}-B15),"")',decimal,max(0,battery/a['efficiency']-grid))
        dash.write('A28','Electricity incl. refill estimate');dash.write_formula('B28',f'=IF(AND(COUNT({asum("electricity_inr_kwh")})=1,ISNUMBER(B27)),(B15+B16+B27)*{asum("electricity_inr_kwh")},"")',currency,(grid+process+max(0,battery/a['efficiency']-grid))*a['electricity_inr_kwh'])
        dash.merge_range('A23:H24','All figures are synthetic. Charging and process grid draw are billed separately from stored-battery energy. Costs exclude labor, building, maintenance, depreciation and taxes. Fleet purchase assumptions are editable; no vendor quotations.',caption)
        dash.set_row(22,25);dash.set_row(23,25)
        chart=wb.add_chart({'type':'column'});n=len(rows['Facilities']);fcols=cols['Facilities']
        for key,color in [('received','#7D9B94'),('dispatched','#28604F')]:chart.add_series({'name':key.title(),'categories':['Warehouse Operations',1,fcols['id'],n,fcols['id']],'values':['Warehouse Operations',1,fcols[key],n,fcols[key]],'fill':{'color':color},'border':{'none':True}})
        chart.set_title({'name':'Warehouse flow'});chart.set_legend({'position':'bottom'});chart.set_y_axis({'name':'Parcels','min':0});dash.insert_chart('D5',chart,{'x_scale':1.05,'y_scale':1.05})
        plan.merge_range('A1:F2','Fleet capacity and investment assumptions',title);plan.set_column('A:F',22);plan.set_row(3,36)
        plan.write_row('A4',['Robots / warehouse','Campus robots','Purchase estimate (₹)','Increment vs current (₹)','Robot count change','Basis'],header)
        for i,n in enumerate((6,10,15,20,25,30),4):
            row=i+1;plan.write(i,0,n,integer);plan.write_formula(i,1,f'=A{row}*{len(rows["Facilities"])}',integer,n*len(rows['Facilities']));plan.write_formula(i,2,f'=B{row}*{asum("robot_cost_inr")}',currency,n*len(rows['Facilities'])*a['robot_cost_inr']);plan.write_formula(i,3,f"=C{row}-'Executive Dashboard'!B18",currency,(n*len(rows['Facilities'])-fleet)*a['robot_cost_inr']);plan.write_formula(i,4,f"=B{row}-'Executive Dashboard'!B12",integer,n*len(rows['Facilities'])-fleet);plan.write(i,5,'CAPEX only')
        plan.merge_range('A12:F14','This is a sensitivity calculation, not a throughput prediction. Run each fleet size under identical workload before choosing a capacity.',caption)
        def analytics(name, note, labels, widths):
            ws=wb.add_worksheet(name)
            ws.hide_gridlines(2)
            ws.merge_range(0,0,1,len(labels)-1,'SORTIVA | '+name,title)
            ws.merge_range(2,0,2,len(labels)-1,note,caption)
            ws.set_row(2,32)
            ws.write_row(4,0,labels,header)
            ws.set_row(4,32)
            ws.freeze_panes(5,1)
            for col,width in enumerate(widths):
                ws.set_column(col,col,width)
            return ws

        d="'Executive Dashboard'!"
        energy=analytics('Energy Intelligence','Battery draw is stored energy used; it is not additional billed grid energy.',
                         ['Metric','Value','Basis'],[40,19,44])
        for i,(label,formula,fmt,value,basis) in enumerate([
            ('Battery draw (kWh)',d+'B14',decimal,battery,'Simulator battery output'),
            ('Charging grid draw (kWh)',d+'B15',decimal,grid,'Grid energy already drawn'),
            ('Process grid draw (kWh)',d+'B16',decimal,process,'Simulated conveyors and equipment'),
            ('Total metered-equivalent grid (kWh)','SUM(B7:B8)',decimal,grid+process,'Charging plus processes only'),
            ('Grid kWh per dispatch',f'IF({d}B9>0,B9/{d}B9,"")',decimal,(grid+process)/done if done else '', 'Blank until a parcel is dispatched'),
            ('Estimated battery refill (kWh)',d+'B27',decimal,max(0,battery/a['efficiency']-grid),'Supplementary estimate, not billed energy'),
        ],5):
            energy.write(i,0,label)
            energy.write_formula(i,1,'='+formula,fmt,value)
            energy.write(i,2,basis)

        fin=analytics('Financial Analysis','Editable drivers are on Assumptions. All INR figures are estimates, not quotations.',
                      ['Metric','Value (INR)','Basis'],[39,24,51])
        for i,(label,formula,value,basis) in enumerate([
            ('Robot purchase only',d+'B18',values[12],'Current fleet × assumed unit cost'),
            ('Incurred grid electricity estimate',d+'B17',values[11],'Simulated grid kWh × tariff'),
            ('Electricity including recharge',d+'B28',(grid+process+max(0,battery/a['efficiency']-grid))*a['electricity_inr_kwh'],'Includes estimated refill of drawn battery energy'),
            ('Electricity per dispatched parcel',f'IF(AND({d}B9>0,ISNUMBER(B7)),B7/{d}B9,"")',values[11]/done if done else '', 'Excludes labor, maintenance and capital'),
            ('Payback','"Not calculated"','Not calculated','Revenue, cash savings and cost baseline unavailable'),
        ],5):
            fin.write(i,0,label)
            fin.write_formula(i,1,'='+formula,currency,value)
            fin.write(i,2,basis)

        raw=analytics('Raw Data','Unmodified facility records; robot and parcel observations are preserved in their respective tables.',
                      list(rows['Facilities'][0]),[17]*len(rows['Facilities'][0]))
        for i,record in enumerate(rows['Facilities'],5):
            raw.write_row(i,0,list(record.values()))
        raw.autofilter(4,0,4+len(rows['Facilities']),len(rows['Facilities'][0])-1)

        compare=analytics('Scenario Comparison','Benchmark observations are separate from the active campus snapshot; partial cases are retained.',
                          ['Robots','Policy','Scheduled','Dispatched','Elapsed (s)','Throughput / h','Wait (robot-s)','Battery draw (Wh)','Process grid (Wh)','Charging grid (Wh)','Status','Completion','Grid INR / parcel'],[11,14,14,14,16,17,17,19,19,19,24,16,19])
        for i,record in enumerate(scenarios,5):
            n=i+1
            cols_cmp=('robots','policy','parcels','dispatched','simulated_s','throughput_h','waiting_robot_s','robot_wh','process_wh','charge_grid_wh','status')
            compare.write_row(i,0,[record.get(k) for k in cols_cmp])
            completed=record['dispatched']
            compare.write_formula(i,11,f'=IF(C{n}>0,D{n}/C{n},"")',pct,completed/record['parcels'] if record['parcels'] else '')
            cost=(record['process_wh']+record['charge_grid_wh'])*a['electricity_inr_kwh']/1000
            compare.write_formula(i,12,f'=IF(D{n}>0,(I{n}+J{n})/1000*{asum("electricity_inr_kwh")}/D{n},"")',currency,cost/completed if completed else '')
        if scenarios:
            compare.autofilter(4,0,4+len(scenarios),12)
            compare.conditional_format(5,11,4+len(scenarios),11,{'type':'data_bar','bar_color':'#348D78'})
            performance=wb.add_chart({'type':'column'})
            performance.add_series({
                'name':'Observed dispatches / active hour',
                'categories':['Scenario Comparison',5,0,4+len(scenarios),1],
                'values':['Scenario Comparison',5,5,4+len(scenarios),5],
                'fill':{'color':'#28604F'},'border':{'none':True},
            })
            performance.set_title({'name':'Observed throughput by robots and dispatch policy'})
            performance.set_y_axis({'name':'Parcels / active simulated hour','min':0})
            performance.set_legend({'none':True})
            compare.insert_chart(7+len(scenarios),0,performance,{'x_scale':1.65})
        else:
            compare.write('A6','No benchmark series attached to this live export.',caption)

        dictionary=analytics('Data Dictionary','All quantities are simulated unless specifically labelled as editable assumptions.',
                             ['Field or group','Unit','Interpretation'],[39,17,76])
        for i,item in enumerate([
            ('scheduled / received / registered / dispatched','parcels','Scheduled arrivals, physical entry, scan, and final exit respectively.'),
            ('seconds / *_s','s','Simulated elapsed time; wait_s and hold_s aggregate robot-seconds.'),
            ('*_wh','Wh','Battery and grid measures are separate; electricity bill uses grid measures only.'),
            ('throughput_h','parcels/h','Dispatched parcels divided by elapsed simulated hours.'),
            ('picks / transfers','events','Counts work legs; not equivalent to unique parcel dispatches.'),
            ('soc','fraction','Stored battery state relative to modeled capacity.'),
            ('mass_kg / *_kg','kg','Synthetic parcel mass and robot cumulative handled mass.'),
            ('electricity_inr_kwh / robot_cost_inr','INR/kWh; INR','Editable assumptions, not current market quotations.'),
            ('efficiency','fraction','Editable charge conversion for refill estimate; does not rerun simulation.'),
            ('Recovery Events','events','Latest 500 event records per warehouse; empty where none were retained.'),
            ('blank parcel timestamps','s','The parcel has not yet reached that stage.'),
            ('Scenario Comparison','observations','Reproduced benchmark rows when attached, never inferred from the live run.'),
        ],5):
            dictionary.write_row(i,0,item)

        for target in (dash,energy,fin):
            target.set_tab_color('#28604F')
        a_columns=cols['Assumptions']
        for key,lo,hi in [('electricity_inr_kwh',0,1000),('robot_cost_inr',0,1e9),('efficiency',0.000001,1)]:
            col=a_columns[key]
            sheets['Assumptions'].data_validation(1,col,1,col,{'validate':'decimal','criteria':'between','minimum':lo,'maximum':hi})
        ws=sheets['Facilities']
        ws.conditional_format(1,cols['Facilities']['dispatched'],len(rows['Facilities']),cols['Facilities']['dispatched'],{'type':'data_bar','bar_color':'#348D78'})
    return out.getvalue()
