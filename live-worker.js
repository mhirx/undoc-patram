importScripts("runtime/pyodide.js");
async function bytes(path) {
  const r = await fetch(path);
  if (!r.ok) throw Error(path);
  return new Uint8Array(await r.arrayBuffer());
}
async function start() {
  const [py, rules, state, baseline] = await Promise.all([
    loadPyodide({indexURL:new URL("./runtime/",self.location.href).href}),
    bytes("rules-live.zip"), bytes("state.json"), bytes("baseline.zip")
  ]);
  py.FS.writeFile("state.json",state);
  py.FS.writeFile("baseline.zip",baseline);
  py.unpackArchive(rules,"zip");
  py.runPython("import json\nfrom demo import handle");
  return py;
}
const engine = start().catch(error=>{console.error(error);return null;});
onmessage = async ({data:{id,q}}) => {
  try {
    const py = await engine;
    if (!py) throw Error("Could not load the rules");
    py.globals.set("request_text", JSON.stringify(q));
    const result = JSON.parse(py.runPython("json.dumps(handle(json.loads(request_text)))"));
    postMessage({id, result:q.action==="export" ? py.FS.readFile("results.zip") : result});
  } catch(e) {console.error(e); postMessage({id, error:true});}
};
