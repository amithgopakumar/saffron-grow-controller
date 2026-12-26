// Create the new project (the user's other projects are not touched) and open it.
const wait = ms => new Promise(r => setTimeout(r, ms));
const NAME = 'Saffron_Grow_Controller_v1';
out.teams = (await eda.dmt_Team.getAllTeamsInfo()).map(t => ({uuid: t.uuid, name: t.name}));
let found = null;
for (const t of out.teams) {
  const l = (await eda.dmt_Project.getAllProjectsUuid(t.uuid)) || [];
  out['n_' + t.name] = l.length;
  for (const u of l) { const i = await eda.dmt_Project.getProjectInfo(u); if (i && i.friendlyName === NAME) found = u; }
}
out.found = found;
let uuid = found;
if (!uuid) {
  const team = out.teams[0].uuid;
  for (const slug of ['saffron-grow-controller-v1', 'saffron-grow-ctrl-v1', 'saffrongrowv1']) {
    try { uuid = await eda.dmt_Project.createProject(NAME, slug, team); } catch (e) { out['err_' + slug] = String(e); }
    out['try_' + slug] = uuid || null;
    if (uuid) break;
  }
}
out.uuid = uuid;
if (!uuid) throw new Error('project not created');
await eda.dmt_Project.openProject(uuid); await wait(6000);
out.info = await eda.dmt_Project.getCurrentProjectInfo();
if (out.info.uuid !== uuid) throw new Error('wrong project open');
