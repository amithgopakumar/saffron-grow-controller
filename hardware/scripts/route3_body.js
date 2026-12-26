// (runs after apply_body.js) USB-C keep-out, the hand-drawn power tracks and ground vias, autoroute the rest,
// ground pour on both layers, DRC, and read back every track and via.
await T('usb front', async () => { for (const layer of [1, 2]) await eda.pcb_PrimitiveRegion.create(layer, poly(['R', 590, M.H, 420, M.H - 2502, 0, 0]), [5], 'USB_SHELL'); });
out.pre = 0;
for (const l of PRE.lines) { const r = await T('pre line ' + l[0], () => eda.pcb_PrimitiveLine.create(...l)); if (r) out.pre++; }
for (const v of PRE.vias) await T('pre via ' + v[0], () => eda.pcb_PrimitiveVia.create(...v));
const t0 = Date.now();
const {jobId} = await eda.pcb_Document.startUltraFastAutoRouting({engineConfig: {}});
for (let i = 0; i < 150; i++) { await wait(4000); const s = await eda.pcb_Document.getAutoJobStatus(jobId); out.route = s; if (/complet|fail|cancel/i.test(JSON.stringify(s))) break; }
out.routeSeconds = Math.round((Date.now() - t0) / 1000);
await T('log', async () => { out.log = JSON.stringify(await eda.pcb_Document.getAutoJobLog(jobId)).slice(-800); });
out.drcRouted = await T('drc routed', async () => flat(await eda.pcb_Drc.check(true, false, true)).length);
for (const layer of [1, 2]) await T('gnd pour ' + layer, () => eda.pcb_PrimitivePour.create('GND', layer, poly(['R', 20, M.H - 20, M.W - 40, M.H - 40, 0, 60])));
await T('rebuild', () => eda.pcb_PrimitivePour.rebuildAllCopperRegions()); await wait(9000);
await T('save', () => eda.pcb_Document.save(PCB));
out.drc = flat(await eda.pcb_Drc.check(true, false, true));
out.lines = (await eda.pcb_PrimitiveLine.getAll()).map(l => [l.getState_Net(), l.getState_Layer(), l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY(), l.getState_LineWidth(), l.getState_PrimitiveId()]);
out.vias = (await eda.pcb_PrimitiveVia.getAll()).map(v => [v.getState_Net(), v.getState_X(), v.getState_Y(), v.getState_HoleDiameter(), v.getState_Diameter()]);
out.pads = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll())
  out.pads[c.getState_Designator()] = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).map(p => [p.getState_PadNumber(), p.getState_X(), p.getState_Y()]);
await T('zoom', () => eda.pcb_Document.zoomToBoardOutline());
