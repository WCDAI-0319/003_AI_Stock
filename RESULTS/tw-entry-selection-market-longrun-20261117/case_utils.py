def basename(row):
 opts=row['extras'];tag=''
 def val(flag,default=None):return opts[opts.index(flag)+1] if flag in opts else default
 if '--name-risk' in opts:tag=f"_nr{float(val('--name-risk'))}_tr{float(val('--total-risk')) if val('--total-risk') is not None else None}_g{float(val('--buy-gate',.02))}"
 if val('--score-kind')=='simple':tag+='_simple'
 if '--exit-new' in opts:tag+='_exitnew'
 if '--immediate' in opts:tag+='_immediate'
 if '--market-switch' in opts:tag+='_switch'+val('--market-switch')
 if '--extra-us' in opts:
  i=opts.index('--extra-us');tag+=f'_US{opts[i+1]}q{opts[i+2]}'
 return row['family']+'_'+str(float(row['args'][0]))+'_'+str(int(row['args'][1]))+tag
