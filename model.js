/* Patram is a remote reader. The PDF and the private key go only to the selected notebook. */
(() => {
  "use strict";
  const expected = {"prompts.py": "0e46daa1bb4dfee1efb818bd6a81b00c8160c18e7ac3316dc01d2fc04399c39d", "read_circular.py": "40a08ee47944666bb55b563dab0fd102981cd9d1e5f6f95263a2238284b632fc", "damage.py": "214e28ba15b8bb1b51f801ad83e1bc2a8cf2e7a919afe447c0d3e6368fb098be", "undoc_check.py": "bce42d16ba26e85246238bc9c9a62c35490f89a36b3fb5448205c69b271058be"};
  const address=$('address'), linknote=$('linknote'), choose=$('choose'), queue=$('queue');
  let active=null;
  const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  class ModelError extends Error {}
  function parseLink(text) {
    // Some messaging apps escape the colon or add invisible direction marks.
    const clean=text.trim().replace(/[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]/g,'')
      .replace(/^https\\:/i,'https:').replace(/\\([_?=-])/g,'$1');
    const u=new URL(clean);
    const key=u.searchParams.get('key');
    const cloud=/^[a-z0-9-]+\.trycloudflare\.com$/.test(u.hostname) && u.pathname==='/';
    const gradio=/^[a-z0-9-]+\.gradio\.live$/.test(u.hostname) && /^\/undoc\/?$/.test(u.pathname);
    if(!cloud&&!gradio || u.protocol!=='https:' || u.port || u.username || u.password || u.hash ||
       !key || !/^[A-Za-z0-9_-]{16,128}$/.test(key)) throw Error();
    return {base:u.origin+(cloud?'/':'/undoc/'),key,abort:new AbortController(),jobs:[],verified:false,ready:false};
  }
  function status(title,message='',bad=false) {
    $('patram').textContent=title;
    $('patram').className=bad?'error':active?.ready?'ready':'';
    linknote.classList.toggle('error',bad);
    linknote.textContent=message;
    const connected=!!active;
    $('connect').hidden=address.hidden=connected;
    $('disconnect').hidden=!connected;
    address.required=!connected;
    choose.disabled=!(active?.verified && S);
    $('linker').classList.toggle('said',!!active?.ready);
  }
  function cancel(message='') {
    const old=active;
    active=null;
    if(old){old.abort.abort();old.jobs.length=0;old.key='';}
    address.value='';
    queue.hidden=true;
    status('New PDFs · Optional',message,!!message);
  }
  async function request(session,path,body) {
    if(active!==session) throw Error();
    const c=new AbortController(),stop=()=>c.abort();
    session.abort.signal.addEventListener('abort',stop,{once:true});
    const timeout=setTimeout(stop,body?300000:20000);
    try {
      const r=await fetch(session.base+path,{method:body?'POST':'GET',body,
        headers:{'X-Undoc-Key':session.key,...(body?{'Content-Type':'application/octet-stream'}:{})},
        referrerPolicy:'no-referrer',credentials:'omit',redirect:'error',cache:'no-store',signal:c.signal});
      if(r.status===403) throw new ModelError('Kaggle rejected the key. Copy the newest private link from step 2.');
      if(r.status===400 || r.status===413) throw new ModelError('Patram could not open this PDF. Check the file and its size.');
      if(!r.ok) throw Error();
      return await r.json();
    } finally {
      session.abort.signal.removeEventListener('abort',stop);clearTimeout(timeout);
    }
  }
  function progress(session,text,id) {
    queue.hidden=false;
    queue.replaceChildren(document.createTextNode(text));
    if(id) queue.append(' ',h('a',{href:'#/circulars/'+encodeURIComponent(id)},'See answers →'));
    if(session.jobs.length>1) queue.append(' · '+(session.jobs.length-1)+' queued');
  }
  function fileName(file) {
    const base=file.name.replace(/\.pdf$/i,'').replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,96).toLowerCase()||'circular';
    let name=base, i=1;
    while(docs.has('clean/'+name)) name=base+'-upload-'+i++;
    return name+'.pdf';
  }
  async function read(session,file) {
    const name=fileName(file), id='clean/'+name.slice(0,-4);
    if(file.size>60000000 || !/\.pdf$/i.test(file.name) || !(await file.slice(0,1024).text()).trimStart().startsWith('%PDF'))
      throw new ModelError('Choose a PDF up to 60 MB.');
    progress(session,'Sending '+file.name+' to Patram…');
    const job=await request(session,'docs?variant=clean&browser=true&name='+encodeURIComponent(name.slice(0,-4)),file);
    if(!/^[a-f0-9]{24}$/.test(job.id)) throw new ModelError('Unexpected reply from the notebook.');
    while(session===active) {
      const result=await request(session,'docs/'+job.id);
      if(session!==active) return;
      if(result.status==='failed'||result.status==='unknown') throw new ModelError('Patram could not finish this file. Check the notebook and try again.');
      if(result.status==='done'){
        progress(session,'Checking the answers for '+file.name+'…');
        const response=await call({action:'ingest',file:name,raw:result.raw});
        const url=URL.createObjectURL(new Blob([file],{type:'application/pdf'}));
        uploadUrls.set(id,url);
        update(response);
        if(session!==active)return;
        progress(session,file.name+' · Undoc finished checking.',id);
        if(!session.opened) {
          session.opened=true;
          find='';$('search').value='';show='uploads';group='all';go(id);
        }
        return;
      }
      if(!['reading','waiting'].includes(result.status)) throw new ModelError('Unexpected job status.');
      progress(session,file.name+' · '+(result.step||result.status));
      await pause(2000);
    }
  }
  async function run(session) {
    if(session.running||!session.ready)return;
    session.running=true;
    try{
      while(session===active && session.jobs.length && session.ready) {
        const file=session.jobs[0];
        try {await read(session,file);}
        catch(err) {
          if(session!==active)return;
          const note=err instanceof ModelError?err.message:'Check the notebook connection and try again.';
          linknote.textContent=file.name+' · '+note;
          queue.hidden=true;
        }
        session.jobs.shift();
      }
    } finally {session.running=false;}
  }
  async function watch(session){
    let misses=0;
    while(session===active) {
      try {
        const hello=await request(session,'hello');
        if(session!==active)return;
        if(!Object.entries(expected).every(([k,v])=>hello.prints?.[k]===v))
          throw new ModelError('Different reading rules. Import the model notebook from this page and run it again.');
        if(!['ready','loading'].includes(hello.patram)) throw new ModelError('Patram failed to load. Check the Kaggle cell and restart the notebook.');
        const ready=hello.patram==='ready';
        if(!session.verified || session.ready!==ready || misses) {
          session.verified=true;session.ready=ready;
          status(ready?'Patram is ready on Kaggle':'Patram is loading on Kaggle',
            ready?'PDFs you add go to your model. Undoc checks the answers here.':'You can add PDFs now. Reading starts when Patram is ready.');
          if(ready)run(session);
        }
        misses=0;
      }catch(e){
        if(session!==active)return;
        if(e instanceof ModelError) {cancel(e.message);return;}
        if(!session.verified) {
          if(++misses<3) {
            status('Retrying connection…','Keep the Kaggle cell running.');
            await pause(1500);
            continue;
          }
          cancel('Could not reach Patram. Check that step 2 is running and copy its latest link. If you used the desktop notebook, see the recovery option below. The saved demo still works.');
          $('setup').open=true;return;
        }
        session.ready=false;
        if(++misses>=4){cancel('Kaggle stopped responding. Reconnect and add any unfinished PDFs again.');return;}
        status('Reconnecting to Patram…','Keep step 2 running on Kaggle.');
      }
      await pause(session.ready?12000:4000);
    }
  }
  $('linker').onsubmit=e=>{
    e.preventDefault();
    if(active)return;
    try {active=parseLink(address.value);}
    catch {cancel('Paste the entire private model link from step 2, including ?key=.');address.focus();return;}
    address.value='';
    $('setup').open=false;
    status('Connecting to Patram…');
    watch(active);
  };
  $('disconnect').onclick=()=>{
    cancel();
    linknote.textContent='Disconnected. Stop the session in Kaggle to end GPU usage.';
  };
  $('copyPatch').onclick=async()=>{
    try {
      await navigator.clipboard.writeText($('patchCode').textContent);
      $('copyNote').textContent='Copied. Run in a new Kaggle cell.';
    } catch {
      $('copyNote').textContent='Select and copy the code above.';
    }
  };
  $('setupLink').onclick=e=>{e.preventDefault();$('setup').open=true;address.focus();};
  choose.onclick=()=>$('picker').click();
  function enqueue(files){
    if(!active?.verified||!S){linknote.textContent='Connect your model before adding PDFs.';return;}
    if(!files.length)return;
    if(!active.jobs.length)active.opened=false;
    active.jobs.push(...files);
    if(!active.ready)progress(active,'Waiting for Patram to load…');
    run(active);
  }
  $('picker').onchange=e=>{enqueue([...e.target.files]);e.target.value='';};
  addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files')) e.preventDefault();});
  addEventListener('drop',e=>{if(e.dataTransfer.files.length){e.preventDefault();enqueue([...e.dataTransfer.files]);}});
  addEventListener('pagehide',()=>cancel());
  window.onDeskReady=()=>{choose.disabled=!active?.verified;};
})();

