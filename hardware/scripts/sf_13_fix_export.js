(async () => {
  const out = {};
  try {
const PCB = "17d6fbfa01a783ae";
const KEEPOUT = [1476, 2530, 2524, 2800];
// Remove the routing-only USB keep-out (all regions, then the antenna ones again), re-pour, DRC, export.
const wait = ms => new Promise(r => setTimeout(r, ms));
const info = await eda.dmt_Project.getCurrentProjectInfo();
if (info.friendlyName !== 'Saffron_Grow_Controller_v1') throw new Error('wrong project open: ' + info.friendlyName);
out.fail = [];
const T = async (k, f) => { try { return await f(); } catch (e) { out.fail.push([k, String(e.message || e).slice(0, 300)]); } };
const flat = x => { const e = []; (function walk(v) { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') { if (v.list) walk(v.list); else e.push(v); } })(x); return e; };
const b64 = async f => { if (!f) return null; const u = new Uint8Array(await f.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return {name: f.name, type: f.type, data: btoa(s)}; };
await eda.dmt_EditorControl.openDocument(PCB); await wait(2500);
const poly = src => eda.pcb_MathPolygon.createPolygon(src);
const ids = await eda.pcb_PrimitiveRegion.getAllPrimitiveId();
out.regionsBefore = ids.length;
if (ids.length) await T('delete regions', () => eda.pcb_PrimitiveRegion.delete(ids));
const k = KEEPOUT;
for (const layer of [1, 2]) await T('antenna ' + layer, () => eda.pcb_PrimitiveRegion.create(layer, poly(['R', k[0], k[3], k[2] - k[0], k[3] - k[1], 0, 0]), [5, 6, 7], 'ANTENNA_KEEPOUT'));
out.regionsAfter = (await eda.pcb_PrimitiveRegion.getAllPrimitiveId()).length;
await T('rebuild', () => eda.pcb_PrimitivePour.rebuildAllCopperRegions()); await wait(9000);
await T('save', () => eda.pcb_Document.save(PCB));
out.drc = flat(await eda.pcb_Drc.check(true, false, true));
out.files = {};
for (const [k2, fn] of [['gerber', 'getGerberFile'], ['bom', 'getBomFile'], ['cpl', 'getPickAndPlaceFile'], ['pcb_pdf', 'getPdfFile'], ['ibom', 'getInteractiveBomFile'], ['netlist', 'getNetlistFile']])
  out.files[k2] = await T(k2, async () => b64(await eda.pcb_ManufactureData[fn]('Saffron_Grow_Controller_v1_' + k2)));
await T('zoom', () => eda.pcb_Document.zoomToBoardOutline());
// the EasyEDA Pro project itself (.epro), if this build offers it through the API
const methods = o => { const s = new Set(); for (let p = o; p && p !== Object.prototype; p = Object.getPrototypeOf(p)) Object.getOwnPropertyNames(p).forEach(n => s.add(n)); return [...s].filter(n => n !== 'constructor'); };
out.exportish = {};
for (const key of Object.keys(eda)) { const m = methods(eda[key]).filter(n => /export|epro|projectfile/i.test(n)); if (m.length) out.exportish[key] = m; }
if (eda.sys_FileManager && eda.sys_FileManager.getProjectFile) out.files.epro = await T('epro', async () => b64(await eda.sys_FileManager.getProjectFile('Saffron_Grow_Controller_v1')));

  } catch (e) { out.error = String(e && e.stack || e); }
  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out)], {type: 'application/json'}), 'sf_13.json');
  eda.sys_Message.showToastMessage('sf_13 done');
})();
