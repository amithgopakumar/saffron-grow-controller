// Board outline, M3 holes, part positions, printed names, antenna keep-out. Reads back what EasyEDA stored.
const wait = ms => new Promise(r => setTimeout(r, ms));
const info = await eda.dmt_Project.getCurrentProjectInfo();
if (info.friendlyName !== 'Saffron_Grow_Controller_v1') throw new Error('wrong project open: ' + info.friendlyName);
await eda.dmt_EditorControl.openDocument(PCB); await wait(2500);
out.fail = [];
const T = async (k, f) => { try { return await f(); } catch (e) { out.fail.push([k, String(e.message || e).slice(0, 200)]); } };
await T('layers', () => eda.pcb_Layer.setTheNumberOfCopperLayers(2));
for (const a of ['pcb_PrimitiveLine', 'pcb_PrimitiveVia', 'pcb_PrimitivePour', 'pcb_PrimitivePolyline', 'pcb_PrimitiveString', 'pcb_PrimitiveRegion'])
  await T('clear ' + a, async () => { const l = await eda[a].getAllPrimitiveId(); if (l.length) await eda[a].delete(l); });
const byRef = Object.fromEntries((await eda.pcb_PrimitiveComponent.getAll()).map(c => [c.getState_Designator(), c.getState_PrimitiveId()]));
const own = new Set();
for (const id of Object.values(byRef)) for (const q of (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)) || []) own.add(q.getState_PrimitiveId());
await T('clear loose pads', async () => { const l = (await eda.pcb_PrimitivePad.getAll()).map(p => p.getState_PrimitiveId()).filter(id => !own.has(id)); out.loose = l.length; if (l.length && l.length < 20) await eda.pcb_PrimitivePad.delete(l); });
for (const [ref, p] of Object.entries(M.parts)) {
  if (!byRef[ref]) { out.fail.push([ref, 'missing']); continue; }
  await T(ref, () => eda.pcb_PrimitiveComponent.modify(byRef[ref], {x: p.x, y: p.y, rotation: p.r}));
}
const poly = src => eda.pcb_MathPolygon.createPolygon(src);
await T('outline', () => eda.pcb_PrimitivePolyline.create('', 11, poly(['R', 0, M.H, M.W, M.H, 0, 80]), 10));
for (const [x, y, r] of M.holes) await T('hole', () => eda.pcb_PrimitivePad.create(12, '', x, y, 0, ['ELLIPSE', 2 * r, 2 * r], '', ['ROUND', 2 * r], 0, 0, 0, false));
const text = (t, x, y, h, r) => eda.pcb_PrimitiveString.create(3, x, y, t, 'default', h, h >= 40 ? 6 : 5, 5, r, false, 0, false, false);
for (const t of M.labels) await T(t.text, () => text(t.text, t.x, t.y, t.h, t.r));
const k = M.keepout;
for (const layer of [1, 2]) await T('antenna ' + layer, () => eda.pcb_PrimitiveRegion.create(layer, poly(['R', k[0], k[3], k[2] - k[0], k[3] - k[1], 0, 0]), [5, 6, 7], 'ANTENNA_KEEPOUT'));
const id2ref = Object.fromEntries(Object.entries(byRef).map(([r, id]) => [id, r]));
out.refs = 0;
for (const a of await eda.pcb_PrimitiveAttribute.getAll()) {
  if (a.getState_Key() !== 'Designator') continue;
  const ref = id2ref[a.getState_ParentPrimitiveId()]; if (!ref) continue;
  const q = M.refs[ref];
  await T('ref ' + ref, () => eda.pcb_PrimitiveAttribute.modify(a, q ? {x: q[0], y: q[1], rotation: q[2], fontSize: 30, lineWidth: 5, alignMode: 5, keyVisible: false, valueVisible: true} : {valueVisible: false, keyVisible: false}));
  out.refs++;
}
await T('save', () => eda.pcb_Document.save(PCB));
const flat = x => { const e = []; (function walk(v) { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') { if (v.list) walk(v.list); else e.push(v); } })(x); return e; };
out.drc = await T('drc', async () => flat(await eda.pcb_Drc.check(true, false, true)));
out.pads = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll())
  out.pads[c.getState_Designator()] = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).map(p => [p.getState_PadNumber(), p.getState_X(), p.getState_Y()]);
await T('zoom', () => eda.pcb_Document.zoomToBoardOutline());
