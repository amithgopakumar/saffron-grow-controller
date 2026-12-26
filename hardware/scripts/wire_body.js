// A2 sheets, net-named wire stubs on every used pin, ERC, then import into the PCB and read its geometry.
const wait = ms => new Promise(r => setTimeout(r, ms));
const info = await eda.dmt_Project.getCurrentProjectInfo();
if (info.friendlyName !== 'Saffron_Grow_Controller_v1') throw new Error('wrong project open: ' + info.friendlyName);
const L = 20;
out.fail = []; out.wires = 0; out.title = [];
const v = x => ({value: x, showTitle: false, showValue: false});
for (const [page, uuid] of Object.entries(PAGES)) {
  await eda.dmt_EditorControl.openDocument(uuid);
  await wait(2500);
  try { await eda.dmt_Schematic.modifySchematicPageTitleBlock(true, {'Page Size': v('A2'), Width: v('2340'), Height: v('1654')}); out.title.push(page); }
  catch (e) { out.title.push(page + ' ' + String(e.message || e)); }
  for (const [ref, part] of Object.entries(PLACED)) {
    if (part.page !== page) continue;
    const map = NETS[ref] || {};
    for (const p of part.pins) {
      const net = map[p.n]; if (!net) continue;
      const a = p.r * Math.PI / 180;
      const x2 = p.x + Math.round(Math.cos(a)) * L, y2 = p.y + Math.round(Math.sin(a)) * L;
      try { await eda.sch_PrimitiveWire.create([p.x, p.y, x2, y2], net); out.wires++; }
      catch (e) { out.fail.push([ref, p.n, String(e)]); }
    }
  }
  await eda.sch_Document.save();
}
out.erc = {};
await eda.dmt_EditorControl.openDocument(PAGES['1_Power']); await wait(2500);
try { out.erc = await eda.sch_Drc.check(true, false, true); } catch (e) { out.erc = String(e); }
try { out.netlist = await eda.sch_Netlist.getNetlist(); } catch (e) { out.netlist = 'ERR ' + e; }
await eda.dmt_EditorControl.openDocument(PCB); await wait(4000);
out.import = await eda.pcb_Document.importChanges(SCH);
await wait(10000);
await eda.pcb_Document.save(PCB);
out.geom = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const id = c.getState_PrimitiveId();
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  let bb = null; try { bb = await eda.pcb_Primitive.getPrimitivesBBox([id]); } catch (e) { bb = String(e); }
  out.geom[c.getState_Designator()] = {id, x: c.getState_X(), y: c.getState_Y(), r: c.getState_Rotation(), layer: c.getState_Layer(), bb,
    pads: pads.map(p => ({n: p.getState_PadNumber(), x: p.getState_X(), y: p.getState_Y(), net: p.getState_Net()}))};
}
