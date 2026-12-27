#!/usr/bin/env python3
"""Send the layout to EasyEDA Pro and read the result back.

    EDA_SESSION=<id> python3 easyeda.py apply | route | pour | read | export

apply   board outline, 4 layers, design rules, part positions, printed text, keep-outs, hand-drawn copper
route   autoroute what is left
pour    apply finish.json (run finish.py after read), fill the ground, 3.3 V and 12 V areas, then the design rule check
read    every pad, track, via and area as EasyEDA stores it -> board.json (checked by check_board.py)
export  (all, or the names that follow: gerber cpl ipc pdf step schematic enet epro2) Gerber, pick-and-place, test netlist, PDF, 3D model, and the schematic PDF, netlist and project file
"""
import base64, io, json, os, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); E = '/Applications/EasyEDA-Pro.app/Contents/MacOS/EasyEDA-Pro'
PROJECT, PCB = '59549e4b54d2405989d686cbb5deb903', 'ae8b2154a56a004a'
mil = lambda v: round(v / .0254, 3)
HEAD = '''if((await eda.dmt_Project.getCurrentProjectInfo()).uuid!=='%s') throw new Error('wrong project'); const PCB='%s';
const wait=ms=>new Promise(r=>setTimeout(r,ms)); const out={err:[]}; const T=async(k,f)=>{try{return await f()}catch(e){out.err.push([k,String(e&&e.message||e).slice(0,200)])}};
await eda.dmt_EditorControl.openDocument(PCB); await wait(1500); const poly=s=>eda.pcb_MathPolygon.createPolygon(s);
const many=async(l,f)=>{for(let i=0;i<l.length;i+=20) await Promise.all(l.slice(i,i+20).map(f))};
const flat=x=>{const e=[];(function w(v){if(Array.isArray(v))v.forEach(w);else if(v&&typeof v==='object'){if(v.list)w(v.list);else e.push(v)}})(x);return e};
''' % (PROJECT, PCB)


def run(name, body, data=None, timeout=110000, quiet=False):
    f = os.path.join(os.environ.get('EDA_TMP', '/tmp'), f'eda_{name}.js'); open(f, 'w').write(HEAD + f'const M={json.dumps(data)};\n' + body + '\nreturn out;')
    r = subprocess.run([E, 'invoke', '--session', os.environ['EDA_SESSION'], '--code-file', f, '--timeout', str(timeout)], capture_output=True, text=True)
    d = json.loads(r.stdout); assert d['ok'], d.get('error'); v = d['value']; quiet or print(name, f"{d.get('durationMs', 0) / 1000:.1f} s, errors", len(v['err']), v['err'][:8]); return v


def pts(p): q = [mil(c) for xy in p for c in xy]; return [q[0], q[1], 'L', *q[2:], q[0], q[1]]


APPLY = r'''
await T('layers',()=>eda.pcb_Layer.setTheNumberOfCopperLayers(4));
for(const a of ['pcb_PrimitiveLine','pcb_PrimitiveVia','pcb_PrimitivePour','pcb_PrimitiveFill','pcb_PrimitivePolyline','pcb_PrimitiveString','pcb_PrimitiveRegion']) await T('clear '+a,async()=>{const l=await eda[a].getAllPrimitiveId(); if(l.length) await eda[a].delete(l);});
const cs=await eda.pcb_PrimitiveComponent.getAll(), by={}, own=new Set(); for(const c of cs) by[c.getState_Designator()]=c.getState_PrimitiveId();
await many(Object.values(by),async id=>{for(const q of (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id))||[]) own.add(q.getState_PrimitiveId())});
await T('loose pads',async()=>{const l=(await eda.pcb_PrimitivePad.getAll()).map(p=>p.getState_PrimitiveId()).filter(i=>!own.has(i)); out.loose=l.length; if(l.length&&l.length<=20) await eda.pcb_PrimitivePad.delete(l);});
await T('rules',async()=>{const c=await eda.pcb_Drc.getCurrentRuleConfiguration(); const k=c.config, s=k.Spacing['Safe Spacing'].copperThickness1oz.tables['1'].content;
  s.forEach((row,i)=>row.forEach((v,j)=>{if(v<M.clear) row[j]=M.clear;})); s[s.length-1].forEach((v,j,a)=>{if(v<.25) a[j]=.25});
  const t=k.Physics.Track.copperThickness1oz.form.data['1']; t.minValue=M.clear; t.defaultValue=.2; t.maxValue=25; const v=k.Physics['Via Size'].viaSize.form; v.viaOuterdiameterDefault=.6; v.viaInnerdiameterDefault=.3; v.viaOuterdiameterMin=.5; v.viaInnerdiameterMin=.3;
  const z=k.Plane['Copper Zone'].copperRegion.form; z.singleLayerPadModel.data['1'].lineWidth=.3; z.multiLayerPadModel.data['1'].lineWidth=.6;
  out.rules=await eda.pcb_Drc.overwriteCurrentRuleConfiguration(k); });
await many(Object.entries(M.parts),([r,p])=>T(r,()=>eda.pcb_PrimitiveComponent.modify(by[r],{x:p[0],y:p[1],rotation:p[2]})));
await T('outline',()=>eda.pcb_PrimitivePolyline.create('',11,poly(['R',0,M.H,M.W,M.H,0,M.radius]),10));
for(const l of [1,2,15,16]) await T('antenna '+l,()=>eda.pcb_PrimitiveRegion.create(l,poly(M.keep),[5,6,7],'ANTENNA'));
for(const t of M.labels) await T(t[0],()=>eda.pcb_PrimitiveString.create(3,t[1],t[2],t[0],'default',t[3],t[4],5,t[5],false,0,false,false));
for(const p of M.tps) await T(p[0],()=>eda.pcb_PrimitivePad.create(1,p[0],p[2],p[3],0,['ELLIPSE',p[4],p[4]],p[1],null,0,0,0,true,1));
await many(M.fills,f=>T('fill '+f[0],()=>eda.pcb_PrimitiveFill.create(f[1],poly(f[2]),f[0],0,1,false)));
await many(M.tracks,t=>T('track '+t[0],()=>eda.pcb_PrimitiveLine.create(...t)));
await many(M.vias,v=>T('via '+v[0],()=>eda.pcb_PrimitiveVia.create(...v)));
const id2={}; for(const [r,i] of Object.entries(by)) id2[i]=r; out.refs=0;
for(const a of await eda.pcb_PrimitiveAttribute.getAll()){ if(a.getState_Key()!=='Designator') continue; const r=id2[a.getState_ParentPrimitiveId()]; if(!r) continue; const q=M.refs[r]; out.refs++;
  await T('ref '+r,()=>eda.pcb_PrimitiveAttribute.modify(a,q?{x:q[0],y:q[1],rotation:q[2],fontSize:q[3],lineWidth:5,alignMode:5,keyVisible:false,valueVisible:true}:{valueVisible:false,keyVisible:false})); }
out.counts={parts:cs.length}; for(const a of ['Line','Via','Fill','Region','String','Pad']) out.counts[a]=(await eda['pcb_Primitive'+a].getAllPrimitiveId()).length;
{const n=await eda.pcb_Drc.getCurrentRuleConfiguration(); out.now=[n.name,n.config.Spacing['Safe Spacing'].copperThickness1oz.tables['1'].content[0],n.config.Physics.Track.copperThickness1oz.form.data['1'],n.config.Plane['Copper Zone'].copperRegion.form.multiLayerPadModel.data['1']];}
out.saved=await T('save',()=>eda.pcb_Document.save(PCB)); out.drc=flat(await eda.pcb_Drc.check(true,false,true));'''

ROUTE = r'''
const {jobId}=await eda.pcb_Document.startAutoRouting({optimization:2,existingPrimitiveMode:'keep',engineConfig:M}); let s; const t0=Date.now();
for(let i=0;i<48;i++){await wait(2000); s=await eda.pcb_Document.getAutoJobStatus(jobId); if(/complet|success|finish|fail|cancel|error/i.test(JSON.stringify(s))) break;}
out.status=s; out.seconds=Math.round((Date.now()-t0)/1000); out.log=JSON.stringify(await T('log',()=>eda.pcb_Document.getAutoJobLog(jobId))||'').slice(-3000); out.jobId=jobId;
out.lines=(await eda.pcb_PrimitiveLine.getAllPrimitiveId()).length; out.vias=(await eda.pcb_PrimitiveVia.getAllPrimitiveId()).length; out.saved=await T('save',()=>eda.pcb_Document.save(PCB));
out.drc=flat(await eda.pcb_Drc.check(true,false,true));'''

POUR = r'''
if(M.fin.lines.length) await T('remove lines',()=>eda.pcb_PrimitiveLine.delete(M.fin.lines)); if(M.fin.vias.length) await T('remove vias',()=>eda.pcb_PrimitiveVia.delete(M.fin.vias));
await many(M.add,t=>T('track',()=>eda.pcb_PrimitiveLine.create(...t)));
await many(M.stitch,v=>T('stitch',()=>eda.pcb_PrimitiveVia.create(...v)));
await T('clear',async()=>{const l=await eda.pcb_PrimitivePour.getAllPrimitiveId(); if(l.length) await eda.pcb_PrimitivePour.delete(l);});
for(const p of M.pours) await T('pour '+p[0]+' '+p[1],()=>eda.pcb_PrimitivePour.create(p[0],p[1],poly(p[2]),'solid',false,p[3],p[4],8));
await T('rebuild',()=>eda.pcb_PrimitivePour.rebuildAllCopperRegions()); await wait(6000); out.saved=await T('save',()=>eda.pcb_Document.save(PCB));
out.pours=[]; for(const p of await eda.pcb_PrimitivePour.getAll()) out.pours.push([p.getState_Net(),p.getState_Layer(),p.getState_PourName(),p.getState_PourPriority()]); out.drc=flat(await eda.pcb_Drc.check(true,false,true));'''

READ = r'''
out.lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>[l.getState_Net(),l.getState_Layer(),l.getState_StartX(),l.getState_StartY(),l.getState_EndX(),l.getState_EndY(),l.getState_LineWidth(),l.getState_PrimitiveId()]);
out.vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>[v.getState_Net(),v.getState_X(),v.getState_Y(),v.getState_HoleDiameter(),v.getState_Diameter(),v.getState_PrimitiveId()]);
out.fills=(await eda.pcb_PrimitiveFill.getAll()).map(f=>[f.getState_Net(),f.getState_Layer(),f.getState_ComplexPolygon().getSource()]); out.pads={};
for(const c of await eda.pcb_PrimitiveComponent.getAll()) out.pads[c.getState_Designator()]=(await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).map(p=>[p.getState_PadNumber(),p.getState_Net(),p.getState_X(),p.getState_Y()]);
out.poured=await T('poured',async()=>(await eda.pcb_PrimitivePoured.getAll()).map(p=>{const r={}; for(const k of ['Net','Layer','PourFills','ParentPourId','PourPrimitiveId']) try{r[k]=p['getState_'+k]()}catch(e){} return r;}));'''


EXPORT = r'''
globalThis.__f={}; let key; const b64=async f=>{if(!f) return null; const u=new Uint8Array(await f.arrayBuffer()); globalThis.__f[f.name]=u; return {name:f.name,size:u.length};};
out.drc=flat(await eda.pcb_Drc.check(true,false,true)); out.files={}; const N='Saffron_Grow_Controller_v2_', X=eda.pcb_ManufactureData;
const want=k=>!M||M.includes(k); for(const [k,f] of [['gerber',()=>X.getGerberFile(N+'gerber')],['cpl',()=>X.getPickAndPlaceFile(N+'pick_and_place','csv')],['ipc',()=>X.getIpcD356AFile(N+'ipc356')],['pdf',()=>X.getPdfFile(N+'pcb')],['step',()=>X.get3DFile(N+'3d','step')]]) if(want(k)) out.files[k]=await T(k,async()=>b64(await f()));
if(want('schematic')||want('enet')||want('epro2')) for(const p of await eda.dmt_Schematic.getAllSchematicPagesInfo()){await eda.dmt_EditorControl.openDocument(p.uuid); await wait(700);}
if(want('schematic')) out.files.schematic=await T('schematic',async()=>b64(await eda.sch_ManufactureData.getExportDocumentFile(N+'schematic','PDF',undefined,'All Schematic',{outputMethod:'Merged sheet'})));
if(want('enet')) out.files.enet=await T('enet',async()=>b64(await eda.sch_ManufactureData.getNetlistFile(N.slice(0,-1)))); if(want('epro2')) out.files.epro2=await T('epro2',async()=>b64(await eda.sys_FileManager.getProjectFile(N.slice(0,-1),undefined,'epro2')));
if(want('epro2')) out.erc=(await T('erc',()=>eda.sch_Drc.check(true,false,true))||[]).length;'''

SLICE = r'''const u=globalThis.__f[M[0]].subarray(M[1],M[1]+3000000); let s=''; for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode.apply(null,u.subarray(i,i+32768)); out.part=btoa(s);'''


def refs(L):
    """designators next to their part where there is room, hidden elsewhere; names of test pads are always shown"""
    clear = lambda b, others, g: all(b[2] + g <= o[0] or o[2] + g <= b[0] or b[3] + g <= o[1] or o[3] + g <= b[1] for o in others)
    B = [(o, b) for o, *b in L['boxes'] if o not in ('fan-out', 'antenna')]; used = []; res = {}; tps = []; h = .8
    hx = [(p[0], p[1]) for p in L['holes'].values()]
    for want_tp in (True, False):
        for o, b in B:
            tp = o.startswith('TP')
            if tp != want_tp or o == 'text' or o[0] == 'H': continue
            t = L['testpads'][o][0] if tp else o; w, k = len(t) * h * .72 + .1, h + .1; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; done = False
            for x, y, r in ((cx, b[3] + .1 + k / 2, 0), (cx, b[1] - .1 - k / 2, 0), (b[0] - .1 - w / 2, cy, 0), (b[2] + .1 + w / 2, cy, 0), (b[0] - .1 - k / 2, cy, 90), (b[2] + .1 + k / 2, cy, 90), *[(cx + dx, yy, 0) for dx in (-2, -1, 1, 2) for yy in (b[3] + .1 + k / 2, b[1] - .1 - k / 2)], *[(xx, cy + dy, 90) for dy in (-2, -1, 1, 2) for xx in (b[0] - .1 - k / 2, b[2] + .1 + k / 2)]):
                q = (x - w / 2, y - k / 2, x + w / 2, y + k / 2) if r == 0 else (x - k / 2, y - w / 2, x + k / 2, y + w / 2)
                if q[0] > .5 and q[1] > .5 and q[2] < L['W'] - .5 and q[3] < L['H'] - .5 and clear(q, [c for p, c in B if c is not b] + used, .02):
                    used.append(q); done = True; (tps.append((t, x, y, h, r)) if tp else res.__setitem__(o, [mil(x), mil(y), r, mil(h)])); break
            if tp and not done: print('no room for the name of', o, t)
    return res, tps


def main(cmd):
    L = json.load(open(HERE + '/layout.json')); C = json.load(open(HERE + '/copper.json')); H, W = L['H'], L['W']
    if cmd == 'apply':
        rf, tn = refs(L); k = L['keepout']
        d = dict(W=mil(W), H=mil(H), radius=mil(2), clear=.178, parts={r: [mil(p['x']), mil(p['y']), p['r']] for r, p in L['parts'].items()}, keep=['R', mil(k[0]), mil(k[3]), mil(k[2] - k[0]), mil(k[3] - k[1]), 0, 0],
                 labels=[[t, mil(x), mil(y), mil(h), 6 if h >= 1 else 5.5, r] for t, x, y, h, r in L['labels'] + tn], tps=[[n, net, mil(x), mil(y), mil(1.5)] for n, (net, x, y) in L['testpads'].items()], refs=rf,
                 fills=[[n, l, pts(p)] for n, l, p in C['fills']], tracks=[[n, l, mil(a[0]), mil(a[1]), mil(b[0]), mil(b[1]), mil(w)] for n, l, a, b, w in C['tracks']], vias=[[n, mil(x), mil(y), mil(h), mil(dd)] for n, x, y, h, dd in C['vias']])
        v = run('apply', APPLY, d); print(v.get('now')); print(v['counts'], 'wanted', len(d['fills']), 'fills', len(d['tracks']), 'tracks', len(d['vias']), 'vias; rules', v.get('rules'), 'saved', v.get('saved'), 'designators shown', len(rf)); report(v['drc'])
    elif cmd == 'route':
        w = lambda *a: [mil(x) for x in a]
        cfg = dict(rules=dict(clearance=7.5, padClearance=7.5, edge=16, holeToHole=20, width=8, via=dict(d=mil(.6), h=mil(.3))),
                   layers=[dict(id=1, use='signal'), dict(id=15, use='plane', net='GND'), dict(id=16, use='signal', cost=8), dict(id=2, use='signal')], skipNets=['3V3'], keepExisting=True,
                   classes=[dict(name='charger', nets=['$8N177', '$8N178', '$8N179', 'BQ_*', 'BP_*'], width=8, neck=7.5, priority=30), dict(name='supply', nets=['5V_IN', '5V_DISP', 'VBUS', 'BAT_N'], widths=w(.8, .5, .3), neck=mil(.25), priority=20),
                            dict(name='rail', nets=['3V3', '3V3_EXT', 'V12', 'VSYS', '5V_BUCK', 'VBAT', 'GND'], widths=w(.5, .3), neck=mil(.2), priority=10), dict(name='signal', nets=['*'], width=8, neck=7.5)])
        v = run('route', ROUTE, cfg); json.dump(v, open(HERE + '/route.json', 'w')); print(v['status'], v['seconds'], 's; tracks', v['lines'], 'vias', v['vias'], 'saved', v['saved']); print(v['log'][-1200:]); report(v['drc'])
    elif cmd == 'pour':
        e = .4; full = ['R', mil(e), mil(H - e), mil(W - 2 * e), mil(H - 2 * e), 0, mil(1.8)]
        v12 = pts([(21.3, 30.7), (80.0, 30.7), (80.0, 38.2), (56.0, 38.2), (56.0, 41.0), (51.0, 41.0), (51.0, 43.0), (24.4, 43.0), (24.4, 41.05), (21.3, 41.05)])
        top = pts([(e, 49.0), (W - e, 49.0), (W - e, H - e - 1.8), (W - e - 1.8, H - e), (e + 1.8, H - e), (e, H - e - 1.8)])
        fin = json.load(open(HERE + '/finish.json')); v = run('pour', POUR, dict(fin=fin, add=[[n, l, mil(a[0]), mil(a[1]), mil(b[0]), mil(b[1]), mil(w)] for n, l, a, b, w in fin['add']], stitch=[['GND', mil(x), mil(y), mil(.3), mil(.6)] for x, y in fin['stitch']], pours=[['GND', 1, full, 'GND_TOP', 0], ['GND', 15, full, 'GND_PLANE', 0], ['V12', 16, v12, 'V12_INNER', 0], ['3V3', 16, top, '3V3_PLANE', 1], ['GND', 16, full, 'GND_INNER', 2], ['GND', 2, full, 'GND_BOTTOM', 0]]))
        print(v['pours'], 'saved', v['saved']); report(v['drc'])
    elif cmd == 'export':
        v = run('export', EXPORT, sys.argv[2:] or None); print('design rule messages', len(v['drc']), 'schematic rule messages', v.get('erc', 'not run')); up = HERE + '/..'; os.makedirs(HERE + '/fab', exist_ok=True)
        where = dict(gerber='pcb/fab/Saffron_Grow_Controller_v2_gerber.zip', cpl='pcb/fab/Saffron_Grow_Controller_v2_pick_and_place.csv', ipc='pcb/fab/Saffron_Grow_Controller_v2_ipc356.ipc', pdf='pcb/fab/Saffron_Grow_Controller_v2_pcb.pdf', step='pcb/fab/Saffron_Grow_Controller_v2_3d.step',
                     schematic='schematic/Saffron_Grow_Controller_v2_schematic.pdf', enet='Saffron_Grow_Controller_v2.enet', epro2='Saffron_Grow_Controller_v2.epro2')
        for k, f in where.items():
            d = v['files'].get(k)
            if d:
                raw = b''.join(base64.b64decode(run('slice', SLICE, [d['name'], i], quiet=True)['part']) for i in range(0, d['size'], 3000000))
                assert len(raw) == d['size'], (k, len(raw), d['size'])
                if f.endswith('.pdf') and raw[:2] == b'PK': z = zipfile.ZipFile(io.BytesIO(raw)); raw = z.read(next(n for n in z.namelist() if n.endswith('.pdf')))
                open(f'{up}/{f}', 'wb').write(raw); print(f'{k:10} {len(raw):>9} bytes  {d["name"]} -> {f}')
            elif not sys.argv[2:] or k in sys.argv[2:]: print(k, 'NOT EXPORTED')
    elif cmd == 'read':
        v = run('read', READ); json.dump(v, open(HERE + '/board.json', 'w')); print(len(v['lines']), 'tracks', len(v['vias']), 'vias', len(v['pads']), 'parts', len(v['poured'] or []), 'poured areas')


def report(drc):
    from collections import Counter
    print('design rule check:', len(drc), 'messages', Counter(str(e.get('errorType') or e.get('type') or e.get('name')) + ' / ' + str(e.get('ruleName') or e.get('rule') or '') for e in drc).most_common(12))
    json.dump(drc, open(HERE + '/drc.json', 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__': main(sys.argv[1])
