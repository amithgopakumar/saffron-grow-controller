const SCH = "64b0974a6708067b", PCB = "17d6fbfa01a783ae";
const PAGES = {"1_Power": "fa7099658f2b53ae", "2_MCU_USB": "81ef753c2a2af83c", "3_Sensors_Display": "3703d9e1a012efb0", "4_Outputs": "439bd8141873bc72"};
const FIX = [{"ref": "U1", "page": "1_Power", "x": 150, "y": 1510, "r": 180, "net": "GND"}, {"ref": "U3", "page": "2_MCU_USB", "x": 115, "y": 1545, "r": 180, "net": "GND"}, {"ref": "J7", "page": "3_Sensors_Display", "x": 180, "y": 1520, "r": 180, "net": "3V3"}, {"ref": "J15", "page": "4_Outputs", "x": 180, "y": 1515, "r": 180, "net": "5V"}];

// Redraw the four stubs that did not connect, import into the PCB again, then read the PCB geometry.
const wait = ms => new Promise(r => setTimeout(r, ms));
const info = await eda.dmt_Project.getCurrentProjectInfo();
if (info.friendlyName !== 'Saffron_Grow_Controller_v1') throw new Error('wrong project open: ' + info.friendlyName);
out.fix = [];
for (const f of FIX) {
  await eda.dmt_EditorControl.openDocument(PAGES[f.page]); await wait(2500);
  const a = f.r * Math.PI / 180;
  const x2 = f.x + Math.round(Math.cos(a)) * 20, y2 = f.y + Math.round(Math.sin(a)) * 20;
  try { await eda.sch_PrimitiveWire.create([f.x, f.y, x2, y2], f.net); out.fix.push(f.ref); } catch (e) { out.fix.push(f.ref + ' ' + e); }
  await eda.sch_Document.save();
}
await wait(1500);
try { out.netlist = await eda.sch_Netlist.getNetlist(); } catch (e) { out.netlist = 'ERR ' + e; }
await eda.dmt_EditorControl.openDocument(PCB); await wait(4000);
out.import = await eda.pcb_Document.importChanges(SCH);
// wait for the import to be applied in the dialog
const u1 = async () => { const c = (await eda.pcb_PrimitiveComponent.getAll()).find(c => c.getState_Designator() === 'U1');
  if (!c) return null; const p = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).find(p => p.getState_PadNumber() === '1'); return p && p.getState_Net(); };
out.wait = 0;
for (let i = 0; i < 60; i++) { if ((await u1()) === 'GND') break; await wait(2000); out.wait = i; }
out.u1net = await u1();
await eda.pcb_Document.save(PCB);
out.geom = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const id = c.getState_PrimitiveId();
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  let bb = null; try { bb = await eda.pcb_Primitive.getPrimitivesBBox([id]); } catch (e) { bb = String(e); }
  out.geom[c.getState_Designator()] = {id, x: c.getState_X(), y: c.getState_Y(), r: c.getState_Rotation(), layer: c.getState_Layer(), bb,
    pads: pads.map(p => ({n: p.getState_PadNumber(), x: p.getState_X(), y: p.getState_Y(), net: p.getState_Net()}))};
}
