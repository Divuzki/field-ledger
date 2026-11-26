import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';

const database=new Promise((resolve,reject)=>{
  const open=indexedDB.open('field-ledger',1);
  open.onupgradeneeded=()=>open.result.createObjectStore('records');
  open.onsuccess=()=>resolve(open.result);
  open.onerror=()=>reject(open.error);
});
async function read(key){
  const db=await database;
  return new Promise((resolve,reject)=>{
    const req=db.transaction('records').objectStore('records').get(key);
    req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
  });
}
async function write(key,value){
  const db=await database;
  return new Promise((resolve,reject)=>{
    const tx=db.transaction('records','readwrite');
    tx.objectStore('records').put(value,key);
    tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);
  });
}
function App(){
  const [role,setRole]=useState(sessionStorage.role||'Inspector');
  const [rows,setRows]=useState([]);
  const [message,setMessage]=useState('');
  const [online,setOnline]=useState(navigator.onLine);
  async function refresh(){
    const local=await read(role)||{items:[],pending:{}};
    setRows(local.items.map(item=>({...item,pending:local.pending[item.id]})));
  }
  async function sync(){
    await navigator.locks.request('ledger-'+role,async()=>{
      const local=await read(role)||{items:[],pending:{}};
      try{
        for(const [id,p] of Object.entries(local.pending)){
          if(p.conflict)continue;
          const r=await fetch('/items',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p.op)});
          if(!r.ok)throw Error('Sync rejected ('+r.status+')');
          const result=await r.json();
          if(result.state==='conflict')p.conflict=result.item;
          else {delete local.pending[id];local.items=local.items.map(i=>i.id===id?result.item:i)}
          await write(role,local);
        }
        const response=await fetch('/items',{cache:'no-store'});
        if(!response.ok)throw Error('Cannot load inspection');
        local.items=await response.json();
        await write(role,local);setMessage('');
      }catch(error){setMessage(navigator.onLine?error.message:'Offline · edits saved on this device')}
      await refresh();
    });
  }
  async function save(item,finding,base){
    if(!finding.trim())return;
    await navigator.locks.request('ledger-'+role,async()=>{
      const local=await read(role);
      local.pending[item.id]={op:{id:item.id,role,base,finding,op:crypto.randomUUID()}};
      await write(role,local);
    });
    await refresh();await sync();
  }
  useEffect(()=>{
    refresh();sync();
    const changed=()=>{setOnline(navigator.onLine);if(navigator.onLine)sync()};
    window.addEventListener('online',changed);window.addEventListener('offline',changed);
    return ()=>{window.removeEventListener('online',changed);window.removeEventListener('offline',changed)};
  },[role]);
  return <><small>Building 17 / Inspection</small><h1>Field Ledger</h1>
    <label>Demo role <select value={role} onChange={e=>{sessionStorage.role=e.target.value;setRole(e.target.value)}}><option>Inspector</option><option>Supervisor</option></select></label>
    <button onClick={sync}>Sync now</button><p role="status">{online?'Connected':'Offline'} {message}</p>
    {rows.map(i=><Item key={[role,i.id,i.rev,i.pending?.op.op,i.pending?.conflict?.rev].join('/')} item={i} save={save}/>)}</>;
}
function Item({item,save}){
  const p=item.pending;
  const [draft,setDraft]=useState(p?.op.finding??item.finding);
  return <article aria-label={item.id}><h2>{item.id==='exit'?'Emergency exit':'Alarm panel'}</h2>
    <small>{p?.conflict?'Conflict':p?'Pending':'Synced'} · revision {item.rev}</small>
    {p?.conflict&&<><blockquote>Server: {p.conflict.finding}</blockquote><blockquote>Saved locally: {p.op.finding}</blockquote></>}
    <p><label>Finding <textarea maxLength={4000} value={draft} onChange={e=>setDraft(e.target.value)}/></label></p>
    <button disabled={!draft.trim()||Boolean(p&&!p.conflict)} onClick={()=>save(item,draft,p?.conflict?.rev??item.rev)}>{p?.conflict?'Resolve with this finding':'Save finding'}</button></article>;
}
navigator.serviceWorker.register('/sw.js');
createRoot(document.getElementById('root')).render(<App/>);

