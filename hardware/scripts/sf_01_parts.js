// Look up the candidate parts and probe the API. Changes nothing.
const names = o => Object.getOwnPropertyNames(Object.getPrototypeOf(o)).filter(k => k !== 'constructor');
out.api = {};
for (const k of ['sch_ManufactureData', 'pcb_ManufactureData', 'sys_FileSystem', 'dmt_EditorControl', 'pcb_Document', 'sch_Document', 'dmt_Project', 'pcb_PrimitiveRegion', 'dmt_Schematic'])
  if (eda[k]) out.api[k] = names(eda[k]);
out.current = await eda.dmt_Project.getCurrentProjectInfo().catch(e => String(e));
const ids = ['C2913202','C165948','C2827654','C8598','C6186','C191884','C15850','C45783','C1525','C52923','C1691','C19702','C38117','C25798','C25744','C25900','C25905','C11702','C25741','C25076','C17168','C8678','C20917','C8545','C220436','C209727','C160404','C91145','C318884','C12624','C2286','C84376','C2337','C492401','C474881','C8465'];
out.byId = {};
for (const id of ids) { try { let r = await eda.lib_Device.getByLcscIds(id); r = Array.isArray(r) ? r[0] : r; out.byId[id] = r ? {name: r.name, fp: r.footprintName, mfr: r.manufacturerId, desc: (r.description || '').slice(0, 90)} : null; } catch (e) { out.byId[id] = String(e); } }
out.search = {};
for (const q of ['ESP32-S3-WROOM-1-N16R8','TYPE-C-31-M-12','SMAJ15A','SMD2920P500TF','1206L500','0466005.NR','KF128-5.08-2P','DB128V-5.0-2P','PZ254V-11-03P','PZ254V-11-04P','PZ254V-11-05P','PZ254V-11-06P','TF-01A','TPS54202DDCR','AMS1117-3.3','KF301-5.0-2P','B5819W','CL31A226KAHNNNE','CL21A106KAYNNNE','CL10A106KP8NNNC'])
  try { out.search[q] = ((await eda.lib_Device.search(q)) || []).slice(0, 5).map(d => ({lcsc: d.supplierId, name: d.name, fp: d.footprintName, desc: (d.description || '').slice(0, 80)})); } catch (e) { out.search[q] = String(e); }
