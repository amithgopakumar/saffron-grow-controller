// Place every part on its schematic page and return the pins. Only runs in the Saffron project.
const wait = ms => new Promise(r => setTimeout(r, ms));
const info = await eda.dmt_Project.getCurrentProjectInfo();
if (info.friendlyName !== 'Saffron_Grow_Controller_v1') throw new Error('wrong project open: ' + info.friendlyName);
out.uuid = info.uuid;
const sch = (await eda.dmt_Schematic.getAllSchematicsInfo())[0];
out.sch = sch.uuid;
try { out.pcbs = (await eda.dmt_Pcb.getAllPcbsInfo()).map(p => p.uuid); } catch (e) { out.pcbs = String(e); }
out.data = info.data;
out.pages = {}; out.parts = {}; out.fail = [];
const cache = {};
async function device(id) {
  if (!(id in cache)) {
    let r = await eda.lib_Device.getByLcscIds(id); r = Array.isArray(r) ? r[0] : r;
    if (!r) r = ((await eda.lib_Device.search(id)) || []).find(d => d.supplierId === id);
    cache[id] = r || null;
  }
  return cache[id];
}
let i = 0;
for (const pg of PAGES) {
  const pages = (await eda.dmt_Schematic.getAllSchematicsInfo()).find(s => s.uuid === sch.uuid).page;
  const uuid = i < pages.length ? pages[i].uuid : await eda.dmt_Schematic.createSchematicPage(sch.uuid);
  i++;
  await eda.dmt_Schematic.modifySchematicPageName(uuid, pg.page);
  await eda.dmt_EditorControl.openDocument(uuid);
  await wait(2500);
  out.pages[pg.page] = uuid;
  const have = new Set((await eda.sch_PrimitiveComponent.getAll()).map(c => c.getState_Designator && c.getState_Designator()));
  for (const p of pg.parts) {
    if (have.has(p.ref)) { out.fail.push([p.ref, 'already placed']); continue; }
    try {
      const d = await device(p.lcsc);
      if (!d) { out.fail.push([p.ref, p.lcsc, 'no device']); continue; }
      const c = await eda.sch_PrimitiveComponent.create(d, p.x, p.y);
      const id = c.getState_PrimitiveId();
      await eda.sch_PrimitiveComponent.modify(id, {designator: p.ref});
      const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);
      out.parts[p.ref] = {id, page: pg.page, name: d.name, fp: d.footprintName, x: p.x, y: p.y,
        pins: pins.map(q => ({n: q.getState_PinNumber(), name: q.getState_PinName(), x: q.getState_X(), y: q.getState_Y(), r: q.getState_Rotation()}))};
    } catch (e) { out.fail.push([p.ref, p.lcsc, String(e)]); }
  }
  await eda.sch_Document.save();
}
