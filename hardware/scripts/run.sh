#!/bin/sh
# usage: scripts/run.sh body.js name
# Wraps a script body and puts it in ~/Downloads for EasyEDA Pro: Advanced > Run Script > Import.
# The script saves its result as name.json in the folder you pick (Downloads).
{ printf "(async () => {\n  const out = {};\n  try {\n"; cat "$1"; printf "\n  } catch (e) { out.error = String(e && e.stack || e); }\n  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out)], {type: 'application/json'}), '%s.json');\n  eda.sys_Message.showToastMessage('%s done');\n})();\n" "$2" "$2"; } > "$HOME/Downloads/$2.js"
