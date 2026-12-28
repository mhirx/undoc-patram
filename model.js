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
    hideProgress();
    status('New PDFs · Optional',message,!!message);
  }
  async function request(session,path,body,task) {
    if(active!==session) throw Error();
    if(task?.signal.aborted)throw Error();
    const c=new AbortController(),stop=()=>c.abort();
    session.abort.signal.addEventListener('abort',stop,{once:true});
    task?.signal.addEventListener('abort',stop,{once:true});
    const timeout=setTimeout(stop,body instanceof Blob?300000:20000);
    try {
      const r=await fetch(session.base+path,{method:body!=null?'POST':'GET',body,
        headers:{'X-Undoc-Key':session.key,...(body?{'Content-Type':'application/octet-stream'}:{})},
        referrerPolicy:'no-referrer',credentials:'omit',redirect:'error',cache:'no-store',signal:c.signal});
      if(r.status===403) throw new ModelError('Kaggle rejected the key. Copy the newest private link from step 2.');
      if(r.status===400 || r.status===413) throw new ModelError('Patram could not open this PDF. Check the file and its size.');
      if(!r.ok) throw Error();
      return await r.json();
    } finally {
      task?.signal.removeEventListener('abort',stop);
      session.abort.signal.removeEventListener('abort',stop);clearTimeout(timeout);
    }
  }
  const bar=$('progress'), track=$('qtrack'), action=$('qaction'), resultLink=$('qresult');
  const cancelPDF=$('qcancel');
  let clock;
  if (window.ResizeObserver) new ResizeObserver(() => {
    document.documentElement.style.setProperty('--queue-height',queue.offsetHeight+'px');
  }).observe(queue);
  function hideProgress() {
    clearInterval(clock);
    queue.hidden=true;
    resultLink.removeAttribute('href');
    document.documentElement.style.removeProperty('--queue-height');
  }
  function duration(seconds) {
    const n=Math.max(0,Math.round(seconds));
    return n<60?n+'s':Math.floor(n/60)+'m '+String(n%60).padStart(2,'0')+'s';
  }
  function elapsed(session) {
    const now=Date.now();
    const estimate=session.estimate;
    const remaining=estimate ? Math.ceil((estimate-now)/1000) : 0;
    $('qtime').textContent=duration((now-session.started)/1000)+' elapsed'+
      (remaining>0?' · ~'+duration(remaining)+' left in this pass':'');
  }
  function counts(session) {
    const queued=session.jobs.length, finished=session.done+session.errors;
    const parts=finished+queued?[session.done+' of '+(finished+queued)+' checked']:[];
    if(session.skipped)parts.push(session.skipped+' cancelled');
    if(session.errors)parts.push(session.errors+' failed');
    if(queued>1)parts.push((queued-1)+' queued');
    $('qcount').textContent=parts.join(' · ');
    cancelPDF.hidden=!queued || !!session.current?.checking;
    cancelPDF.disabled=!!session.current?.signal.aborted;
    action.hidden=queued===1;
    action.textContent=!queued?'Dismiss':session.running?'Stop after this one':'Clear queue';
  }
  // Only consecutive passes report a meaningful page count. Copies can skip or repeat pages.
  function progress(session,step,state='busy') {
    if(active!==session)return;
    const file=session.jobs[0];
    queue.hidden=false;
    queue.dataset.state=state;
    const name=file?.name || session.lastFile || '';
    if($('qfile').textContent!==name)$('qfile').textContent=name;
    const label=step.charAt(0).toUpperCase()+step.slice(1);
    if($('doing').textContent!==label)$('doing').textContent=label;
    counts(session);
    resultLink.hidden=state==='busy'||!session.lastId;
    if(!resultLink.hidden)resultLink.href='#/circulars/'+encodeURIComponent(session.lastId);
    const match=step.match(/^(reading |looking for the start date, |listing the changes, |five more answers, |looking for the Act, )page (\d+) of (\d+)$/i);
    const page=Number(match?.[2]), total=Number(match?.[3]);
    if(state!=='busy') {
      clearInterval(clock);
      session.estimate=null;
      bar.max=1;bar.value=state==='done'?1:0;
    } else if(match && page>=1 && page<=total) {
      const key=match[1]+total;
      if(session.pass?.key!==key)session.pass={key,first:page,at:Date.now()};
      const pass=session.pass;
      if(pass.page!==page) {
        const samples=page-pass.first, ms=Date.now()-pass.at;
        session.estimate=samples>0 && ms>=2000 ? Date.now()+ms/samples*(total-page+1) : null;
        pass.page=page;
      }
      bar.max=total;bar.value=page-1;
      track.style.setProperty('--done',100*(page-1)/total+'%');
      track.style.setProperty('--part',100/total+'%');
    } else {
      session.pass=null;session.estimate=null;
      bar.removeAttribute('value');
      track.style.removeProperty('--done');track.style.removeProperty('--part');
    }
    bar.setAttribute('aria-valuetext',label);
    elapsed(session);
  }
  function cancelRemote(session,task) {
    if(!task.sent)return;
    const warn=message=>{if(active===session)linknote.textContent=message;};
    if(!task.uploadId) {
      warn('Cancelled in this tab. The older Kaggle notebook may continue reading. Download the latest notebook to stop future jobs on Kaggle.');
      return;
    }
    request(session,'docs/'+task.uploadId+'/cancel','').then(reply=>{
      if(!['cancelled','done','failed'].includes(reply.status))throw Error();
    }).catch(()=>warn('Cancelled in this tab. Kaggle did not confirm the stop and may continue reading.'));
  }
  cancelPDF.onclick=()=>{
    const session=active;
    if(!session?.jobs.length)return;
    const task=session.current;
    if(task) {
      if(task.checking||task.signal.aborted)return;
      cancelPDF.disabled=true;
      task.controller.abort();
      cancelRemote(session,task);
      progress(session,'Cancelling PDF…');
    } else {
      session.lastFile=session.jobs.shift().name;
      session.skipped++;
      if(session.jobs.length)progress(session,'Waiting for Patram to load…');
      else progress(session,'PDF cancelled.','cancelled');
    }
  };
  action.onclick=()=>{
    if(!active||!active.jobs.length){hideProgress();return;}
    if(active.running) {
      active.jobs.splice(1);
      counts(active);
    } else {
      active.jobs.length=0;
      hideProgress();
    }
  };
  function fileName(file) {
    const base=file.name.replace(/\.pdf$/i,'').replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,96).toLowerCase()||'circular';
    let name=base, i=1;
    while(docs.has('clean/'+name)) name=base+'-upload-'+i++;
    return name+'.pdf';
  }
  async function read(session,file,task) {
    const name=fileName(file), id='clean/'+name.slice(0,-4);
    if(file.size>60000000 || !/\.pdf$/i.test(file.name) || !(await file.slice(0,1024).text()).trimStart().startsWith('%PDF'))
      throw new ModelError('Choose a PDF up to 60 MB.');
    if(session!==active||task.signal.aborted)return;
    progress(session,'Uploading PDF to Patram…');
    let path='docs?variant=clean&browser=true&name='+encodeURIComponent(name.slice(0,-4));
    if(session.canCancel) {
      // Know which request to stop even before the upload response arrives.
      const bytes=crypto.getRandomValues(new Uint8Array(12));
      task.uploadId=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
      path+='&upload_id='+task.uploadId;
    }
    task.sent=true;
    const job=await request(session,path,file,task);
    if(!/^[a-f0-9]{24}$/.test(job.id)) throw new ModelError('Unexpected reply from the notebook.');
    while(session===active && !task.signal.aborted) {
      const result=await request(session,'docs/'+job.id,undefined,task);
      if(session!==active||task.signal.aborted)return;
      if(result.status==='cancelled'){task.controller.abort();return;}
      if(result.status==='failed'||result.status==='unknown') throw new ModelError('Patram could not finish this file. Check the notebook and try again.');
      if(result.status==='done'){
        task.checking=true;
        progress(session,'Undoc is checking the answers…');
        const response=await call({action:'ingest',file:name,raw:result.raw});
        const url=URL.createObjectURL(new Blob([file],{type:'application/pdf'}));
        uploadUrls.set(id,url);
        update(response);
        if(session!==active)return;
        session.lastId=id;
        if(!session.opened) {
          session.opened=true;
          find='';$('search').value='';show='uploads';group='all';go(id);
        }
        return;
      }
      if(!['reading','waiting'].includes(result.status)) throw new ModelError('Unexpected job status.');
      progress(session,result.status==='waiting'?'Waiting for Patram…':result.step||'Reading the circular…');
      await new Promise(resolve=>{
        const finish=()=>{clearTimeout(timer);task.signal.removeEventListener('abort',finish);resolve();};
        const timer=setTimeout(finish,2000);
        task.signal.addEventListener('abort',finish,{once:true});
      });
    }
  }
  async function run(session) {
    if(session.running||!session.ready)return;
    session.running=true;
    try{
      while(session===active && session.jobs.length && session.ready) {
        const file=session.jobs[0];
        const controller=new AbortController();
        const task=session.current={controller,signal:controller.signal};
        session.lastFile=file.name;
        progress(session,'Opening PDF…');
        try {
          await read(session,file,task);
          if(active!==session)return;
          if(!task.signal.aborted)session.done++;
        } catch(err) {
          if(session!==active)return;
          if(!task.signal.aborted) {
            session.errors++;
            const note=err instanceof ModelError?err.message:'Check the notebook connection and try again.';
            session.error=file.name+' · '+note;
            linknote.textContent=session.error;
            linknote.classList.add('error');
          }
        }
        if(task.signal.aborted)session.skipped++;
        session.lastCancelled=task.signal.aborted;
        session.current=null;
        session.jobs.shift();
      }
      if(session!==active)return;
      if(session.jobs.length)progress(session,'Waiting for Patram…');
      else if(session.errors)progress(session,session.error,'error');
      else if(session.lastCancelled)progress(session,'PDF cancelled.','cancelled');
      else progress(session,'Undoc finished checking.','done');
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
        session.canCancel=hello.cancel_upload===true;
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
          cancel('Could not reach Patram. Check that step 2 is running and copy its latest link. If you used an older notebook, see the recovery option below. The saved demo still works.');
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
    if(!active.jobs.length) {
      clearInterval(clock);
      Object.assign(active,{opened:false,done:0,errors:0,skipped:0,lastCancelled:false,lastId:null,started:Date.now(),estimate:null,pass:null});
      const session=active;
      clock=setInterval(()=>elapsed(session),1000);
      if(linknote.classList.contains('error')){linknote.textContent='';linknote.classList.remove('error');}
    }
    active.jobs.push(...files);
    if(active.running)counts(active);
    else if(!active.ready)progress(active,'Waiting for Patram to load…');
    run(active);
  }
  $('picker').onchange=e=>{enqueue([...e.target.files]);e.target.value='';};
  addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files')) e.preventDefault();});
  addEventListener('drop',e=>{if(e.dataTransfer.files.length){e.preventDefault();enqueue([...e.dataTransfer.files]);}});
  addEventListener('pagehide',()=>cancel());
  window.onDeskReady=()=>{choose.disabled=!active?.verified;};
})();

