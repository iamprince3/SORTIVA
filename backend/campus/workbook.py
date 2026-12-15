"""Runtime XLSX report for a detached, consistent simulated-campus snapshot."""
import io
import xlsxwriter


def build_workbook(rows, context):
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
        dash=wb.add_worksheet('Operations')
        plan=wb.add_worksheet('Fleet Planning')
        dash.hide_gridlines(2); plan.hide_gridlines(2)
        sheets={};cols={}
        for name,data in rows.items():
            ws=wb.add_worksheet(name);sheets[name]=ws;ws.hide_gridlines(2);ws.freeze_panes(1,1)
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
        def ref(name,key):
            from xlsxwriter.utility import xl_col_to_name
            col=xl_col_to_name(cols[name][key]); return f"'{name}'!{col}2:{col}{len(rows[name])+1}"
        def asum(key):return ref('Assumptions',key)
        def total(key):return 'SUM('+ref('Facilities',key)+')'
        dash.set_column('A:A',34);dash.set_column('B:B',24);dash.set_column('C:C',3);dash.set_column('D:H',15)
        dash.merge_range('A1:H2','SORTIVA  |  Operations',title)
        dash.merge_range('A3:H3',f"Simulation snapshot • {context['terminal'] or ('RUNNING' if context['running'] else 'PAUSED')} • {context['time']} simulated seconds • {context['policy']}",caption)
        dash.write_row('A5',['Campus metric','Value'],header)
        # Excel recalculates formulas after editable cost assumptions are changed.
        metrics=[('Parcels scheduled',total('total'),integer),('Parcels received',total('received'),integer),('Parcels registered',total('registered'),integer),('Parcels dispatched',total('dispatched'),integer),('Outstanding parcels','B6-B9',integer),('Completion rate','IFERROR(B9/B6,0)',pct),('Active fleet',total('robots'),integer),('Campus throughput / h',f"IFERROR(B9*3600/{max(1,context['time'])},0)",decimal),('Battery draw (kWh)',total('robot_wh')+'/1000',decimal),('Charging grid (kWh)',total('charge_grid_wh')+'/1000',decimal),('Process grid (kWh)',total('process_wh')+'/1000',decimal),('Grid electricity incurred',f"(B15+B16)*{asum('electricity_inr_kwh')}",currency),('Fleet CAPEX assumption',f"B12*{asum('robot_cost_inr')}",currency),('Recovery moves',total('recovery_count'),integer),('Robot wait (hours)',total('wait_s')+'/3600',decimal),('Depleted robots',total('depleted'),integer)]
        # Rows 6–21; correct explicit links to the grid-energy rows.
        sums=lambda k:sum(r[k] for r in rows['Facilities'])
        a=rows['Assumptions'][0];total_parcels=sums('total');done=sums('dispatched');fleet=sums('robots')
        battery=sums('robot_wh')/1000;grid=sums('charge_grid_wh')/1000;process=sums('process_wh')/1000
        values=[total_parcels,sums('received'),sums('registered'),done,total_parcels-done,done/total_parcels if total_parcels else 0,fleet,done*3600/max(1,context['time']),battery,grid,process,(grid+process)*a['electricity_inr_kwh'],fleet*a['robot_cost_inr'],sums('recovery_count'),sums('wait_s')/3600,sums('depleted')]
        for i,((label,formula,fmt),value) in enumerate(zip(metrics,values),5):
            dash.write(i,0,label);dash.write_formula(i,1,'='+formula,fmt,value)
        dash.write('A26','Grid electricity / dispatched parcel');dash.write_formula('B26','=IFERROR(B17/B9,0)',currency,values[11]/done if done else 0)
        dash.write('A27','Outstanding battery refill (kWh)');dash.write_formula('B27',f"=MAX(0,B14/{asum('efficiency')}-B15)",decimal,max(0,battery/a['efficiency']-grid))
        dash.write('A28','Electricity incl. refill estimate');dash.write_formula('B28',f"=(B15+B16+B27)*{asum('electricity_inr_kwh')}",currency,(grid+process+max(0,battery/a['efficiency']-grid))*a['electricity_inr_kwh'])
        dash.merge_range('A23:H24','All figures are synthetic. Charging and process grid draw are billed separately from stored-battery energy. Costs exclude labor, building, maintenance, depreciation and taxes. Fleet purchase assumptions are editable; no vendor quotations.',caption)
        dash.set_row(22,25);dash.set_row(23,25)
        chart=wb.add_chart({'type':'column'});n=len(rows['Facilities']);fcols=cols['Facilities']
        for key,color in [('received','#7D9B94'),('dispatched','#28604F')]:chart.add_series({'name':key.title(),'categories':['Facilities',1,fcols['id'],n,fcols['id']],'values':['Facilities',1,fcols[key],n,fcols[key]],'fill':{'color':color},'border':{'none':True}})
        chart.set_title({'name':'Warehouse flow'});chart.set_legend({'position':'bottom'});chart.set_y_axis({'name':'Parcels','min':0});dash.insert_chart('D5',chart,{'x_scale':1.05,'y_scale':1.05})
        plan.merge_range('A1:F2','Fleet capacity and investment assumptions',title);plan.set_column('A:F',22);plan.set_row(3,36)
        plan.write_row('A4',['Robots / warehouse','Campus robots','Purchase estimate (₹)','Increment vs current (₹)','Robot count change','Basis'],header)
        for i,n in enumerate((6,10,15,20,25,30),4):
            row=i+1;plan.write(i,0,n,integer);plan.write_formula(i,1,f'=A{row}*{len(rows["Facilities"])}',integer,n*len(rows['Facilities']));plan.write_formula(i,2,f'=B{row}*{asum("robot_cost_inr")}',currency,n*len(rows['Facilities'])*a['robot_cost_inr']);plan.write_formula(i,3,f'=C{row}-Operations!B18',currency,(n*len(rows['Facilities'])-fleet)*a['robot_cost_inr']);plan.write_formula(i,4,f'=B{row}-Operations!B12',integer,n*len(rows['Facilities'])-fleet);plan.write(i,5,'CAPEX only')
        plan.merge_range('A12:F14','This is a sensitivity calculation, not a throughput prediction. Run each fleet size under identical workload before choosing a capacity.',caption)
    return out.getvalue()
