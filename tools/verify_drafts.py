# Connectivity check for the D1 / A1 drafts against the interface spec and datasheets. Run from the board root:
#   python3 tools/verify_drafts.py
import sys, subprocess
sys.path.insert(0, '/home/igor/Public/kicad/hw-agent-kit'); import iface
subprocess.run(['flatpak','run','--command=kicad-cli','org.kicad.KiCad','sch','export','netlist','--format','kicadsexpr',
                '-o','/home/igor/Public/kicad/boards/sampler_rev1/.hwcheck/n.net','hardware/sampler_rev1.kicad_sch'],capture_output=True)
tree=iface.parse(open('.hwcheck/n.net').read())
def kids(n,tag): return [c for c in n if isinstance(c,list) and c and c[0]==tag]
net={}; members={}
for sec in kids(tree,'nets'):
    for n in kids(sec,'net'):
        nm=kids(n,'name')[0][1].split('/')[-1]
        for d in kids(n,'node'):
            k=(kids(d,'ref')[0][1],kids(d,'pin')[0][1]); net[k]=nm; members.setdefault(nm,set()).add(k)
bad=[]
def want(ref,pin,name):
    got=net.get((ref,str(pin)),'(unconnected)')
    if got!=name: bad.append(f'{ref}.{pin}: {got} != {name}')
for pin,n in {1:'+3V3_PI',17:'+3V3_PI',3:'PI_SDA',5:'PI_SCL',27:'ID_SD',28:'ID_SC',12:'PI_BCLK',35:'PI_LRCK',38:'PI_DIN0',40:'PI_DOUT0',
              15:'PI_DIN1',16:'PI_DOUT1',18:'PI_DIN2',22:'PI_DOUT2',37:'PI_DIN3',13:'PI_DOUT3'}.items(): want('J201',pin,n)
for pin in (6,9,14,20,25,30,34,39): want('J201',pin,'GND_PI')
for ref,ins,outs,v1,g1,v2,g2 in [('U201',['PI_DOUT0','PI_DOUT1','PI_DOUT2','PI_DOUT3'],['OUT0','OUT1','OUT2','OUT3'],'+3V3_PI','GND_PI','+3V3_ISO','GND'),
                                  ('U202',['BCLK','LRCK','IN0','IN1'],['PI_BCLK','PI_LRCK','PI_DIN0','PI_DIN1'],'+3V3_ISO','GND','+3V3_PI','GND_PI'),
                                  ('U203',['IN2','IN3','GND','GND'],['PI_DIN2','PI_DIN3',None,None],'+3V3_ISO','GND','+3V3_PI','GND_PI')]:
    for p,n in zip((3,4,5,6),ins): want(ref,p,n)
    for p,n in zip((14,13,12,11),outs):
        if n: want(ref,p,n)
    want(ref,1,v1); want(ref,2,g1); want(ref,8,g1); want(ref,16,v2); want(ref,9,g2); want(ref,15,g2); want(ref,10,v2)
for p,n in {1:'+3V3_PI',4:'GND_PI',2:'PI_SDA',3:'PI_SCL',8:'+3V3_ISO',5:'GND',7:'SDA',6:'SCL'}.items(): want('U204',p,n)
for p,n in {1:'GND_PI',2:'GND_PI',3:'GND_PI',4:'GND_PI',5:'ID_SD',6:'ID_SC',7:'ID_WP',8:'+3V3_PI'}.items(): want('U205',p,n)
want('TP201',1,'ID_WP')
for p,n in {16:'+3V3_ISO',8:'GND',1:'GND',2:'GND',3:'GND',15:'SDA',14:'SCL',4:'XO48_EN',5:'XO44_EN',6:'PA_nRESET',7:'PB_nRESET',9:'nMUTE',10:'FR_MODE'}.items(): want('U304',p,n)
for p,n in {6:'+3V3_CLK',4:'GND',1:'MCLK_SRC',2:'CLK_OE'}.items(): want('U303',p,n)
for y,en in (('Y301','XO48_EN'),('Y302','XO44_EN')):
    for p,n in {1:en,2:'GND',4:'+3V3_CLK'}.items(): want(y,p,n)
for u,r in (('U301','+3V3_CLK'),('U302','+3V3_ISO')):
    for p,n in {1:'+5V_D',2:'GND',3:'+5V_D',5:r}.items(): want(u,p,n)
def other(ref,pin): return net.get((ref,'1' if pin=='2' else '2'))
def two(ref): return sorted(net.get((ref,p),'?') for p in ('1','2'))
# every resistor: expected pair of nets (by function)
pairs={('BCLK','GND'),('GND','LRCK'),('GND','IN1'),('GND','IN2'),('GND','IN3'),('+3V3_PI','ID_SD'),('+3V3_PI','ID_SC'),('+3V3_PI','ID_WP'),
       ('+3V3_CLK','XO48_EN'),('GND','XO44_EN'),('+3V3_CLK','CLK_OE'),('+3V3_ISO','SDA'),('+3V3_ISO','SCL'),('GND','PA_nRESET'),('GND','PB_nRESET'),
       ('OUT0','PA_DATA0'),('IN0','PB_DATA0')}
rs=sorted({k[0] for k in net if k[0].startswith('R')})
series=0
for r in rs:
    a=tuple(two(r))
    if a in {tuple(sorted(p)) for p in pairs}: continue
    # series chains: one side an IC output, the other the port net
    series+=1
for outpin,port in (('3','PA_MCLK'),('8','PB_MCLK'),('5','MCLK_FR')):
    rr=[k for k in members[net[('U303',outpin)]] if k[0].startswith('R')]
    if len(rr)!=1 or other(*rr[0])!=port: bad.append(f'U303.{outpin} -> {port}')
for y in ('Y301','Y302'):
    rr=[k for k in members[net[(y,'3')]] if k[0].startswith('R')]
    if len(rr)!=1 or other(*rr[0])!='MCLK_SRC': bad.append(f'{y} OUT chain')
if series!=5: bad.append(f'{series} resistors are neither a known pull nor one of the 5 series resistors')
for pr in pairs:
    if not any(tuple(two(r))==tuple(sorted(pr)) for r in rs): bad.append(f'missing resistor {pr}')
caps=sorted({k[0] for k in net if k[0].startswith('C')})
for c in caps:
    a=two(c)
    if not any('GND' in x for x in a) or a[0]==a[1]: bad.append(f'{c}: {a}')
print(f'{len(rs)} resistors, {len(caps)} caps | problems:', bad or 'none')
