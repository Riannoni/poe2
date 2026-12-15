from prepare import *
cases.clear()
for k in (P,C,I):
    for kind in ('focus','crownpair','pair'):
        t=profile(k,kind,rings='fire')
        am=slot(t,'Amulet')
        am.text=am.text.replace('Allocates Lightning Rod','Allocates Jack of all Trades')
        save(t,k+'-jack-'+kind,kind,'jack')
        cases[-1].update(rage=True,export=True)
for k in (P,C,I):
    for kind in ('focus','crownpair'):
        t=profile(k,kind,rings='fire')
        equip(t,S,'Helmet')
        save(t,k+'-bare-'+kind,kind,'bare')
        cases[-1].update(rage=False,export=False)
json.dump(cases,open('additional.json','w'))
