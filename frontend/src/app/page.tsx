"use client";

import { DragEvent, useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "";

type Doc = { id:string; filename:string; kind:string; status:string };
type Source = { document_id:string; filename:string; page_number:number };
type JobEvent = { status:"queued"|"running"|"complete"|"error"; stage:string; message:string; progress:number };
type Message = { role:"user"|"assistant"; content:string; sources?:Source[] };

function cleanAnswer(text:string) {
  return text
    .replace(/\[\s*\d+(?:\s*,\s*\d+)*\s*\]/g, "")
    .replace(/(^|\n)\s*\d+\.\s+(?=\S)/g, "$1")
    .replace(/\s{2,}/g, " ")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

export default function Home() {
  const [docs,setDocs]=useState<Doc[]>([]);
  const [busy,setBusy]=useState(false);
  const [dragging,setDragging]=useState(false);
  const [visual,setVisual]=useState(true);
  const [url,setUrl]=useState("");
  const [question,setQuestion]=useState("");
  const [messages,setMessages]=useState<Message[]>([
    {role:"assistant",content:"Ask me anything across the documents in your knowledge base."}
  ]);
  const [job,setJob]=useState<JobEvent|null>(null);
  const [events,setEvents]=useState<JobEvent[]>([]);
  const [notice,setNotice]=useState("");
  const [chatBusy,setChatBusy]=useState(false);
  const [sidebarOpen,setSidebarOpen]=useState(true);
  const chatEnd=useRef<HTMLDivElement>(null);

  async function refresh() {
    try {
      const r=await fetch(`${API}/api/documents`);
      setDocs((await r.json()).documents||[]);
    } catch {
      setNotice("Backend is unavailable");
    }
  }

  useEffect(()=>{void refresh()},[]);
  useEffect(()=>{chatEnd.current?.scrollIntoView({behavior:"smooth"})},[messages,chatBusy]);

  async function upload(file:File) {
    setBusy(true);setJob(null);setEvents([]);setNotice(`Preparing ${file.name}`);
    try {
      const fd=new FormData();fd.append("file",file);
      const r=await fetch(`${API}/api/documents/upload?visual=${visual}`,{method:"POST",body:fd});
      const data=await r.json();
      if(!r.ok)throw Error(JSON.stringify(data.detail));
      const stream=new EventSource(`${API}/api/jobs/${data.job_id}/events`);
      stream.onmessage=(message)=>{
        const event=JSON.parse(message.data) as JobEvent;
        setJob(event);setEvents(old=>[...old,event]);
        if(event.stage==="complete"||event.stage==="error") {
          stream.close();setBusy(false);
          if(event.stage==="complete") {
            setNotice(`${file.name} is ready for chat`);
            void refresh();
          } else setNotice(event.message);
        }
      };
      stream.onerror=()=>{stream.close();setBusy(false);setNotice("Progress connection closed unexpectedly")};
    } catch(e) {
      setBusy(false);setNotice(String(e));
    }
  }

  async function ingestUrl() {
    if(!url.trim())return;
    setBusy(true);setNotice("Indexing webpage...");
    try {
      const normalizedUrl=url.trim().includes("://")?url.trim():`https://${url.trim()}`;
      const r=await fetch(`${API}/api/documents/web`,{
        method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({url:normalizedUrl})
      });
      const data=await r.json();
      if(!r.ok){
        const detail=typeof data.detail==="string"?data.detail:JSON.stringify(data.detail);
        throw Error(detail);
      }
      setUrl("");setNotice("Webpage added to your knowledge base");await refresh();
    } catch(e){setNotice(String(e))}
    finally{setBusy(false)}
  }

  async function removeDocument(id:string) {
    if(!confirm("Remove this document from your knowledge base?"))return;
    await fetch(`${API}/api/documents/${id}`,{method:"DELETE"});
    await refresh();
  }

  async function ask() {
    const text=question.trim();
    if(!text||chatBusy)return;
    setQuestion("");
    setMessages(old=>[...old,{role:"user",content:text},{role:"assistant",content:""}]);
    setChatBusy(true);
    try {
      const r=await fetch(`${API}/api/chat/stream`,{
        method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:text})
      });
      if(!r.ok||!r.body)throw Error(await r.text());
      const reader=r.body.getReader(),decoder=new TextDecoder();
      let buffer="",sources:Source[]=[];
      while(true) {
        const {done,value}=await reader.read();
        if(done)break;
        buffer+=decoder.decode(value,{stream:true});
        const parts=buffer.split("\n\n");buffer=parts.pop()||"";
        for(const part of parts) {
          if(!part.startsWith("data: "))continue;
          const payload=JSON.parse(part.slice(6));
          if(payload.type==="sources")sources=payload.sources||[];
          if(payload.type==="answer")setMessages(old=>{
            const copy=[...old];copy[copy.length-1]={role:"assistant",content:cleanAnswer(payload.content),sources};return copy;
          });
          if(payload.type==="token")setMessages(old=>{
            const copy=[...old],last=copy[copy.length-1];
            copy[copy.length-1]={...last,content:cleanAnswer(last.content+payload.content),sources};return copy;
          });
          if(payload.type==="error")throw Error(payload.content);
        }
      }
    } catch(e) {
      setMessages(old=>{
        const copy=[...old];copy[copy.length-1]={role:"assistant",content:`I couldn't complete that answer: ${String(e)}`};return copy;
      });
    } finally{setChatBusy(false)}
  }

  function drop(event:DragEvent<HTMLDivElement>) {
    event.preventDefault();setDragging(false);
    const file=event.dataTransfer.files?.[0];
    if(file)void upload(file);
  }

  const progress=job?.progress||0;

  return (
    <main>
      <aside className={sidebarOpen?"sidebar":"sidebar collapsed"}>
        <button className="collapse" onClick={()=>setSidebarOpen(v=>!v)} aria-label="Toggle sidebar">‹</button>
        <div className="brand"><div>D</div><span><strong>DocuMind</strong><small>AI Knowledge</small></span></div>
        <button className="newChat" onClick={()=>setMessages([{role:"assistant",content:"Ask me anything across the documents in your knowledge base."}])}><span>＋</span> New chat</button>
        <section className="sourceBlock">
          <div className="sectionTitle"><span>Knowledge sources</span><b>{docs.length}</b></div>
          <div
            className={`dropZone ${dragging?"dragging":""}`}
            onDragOver={e=>{e.preventDefault();setDragging(true)}}
            onDragLeave={()=>setDragging(false)}
            onDrop={drop}
          >
            <input id="fileInput" type="file" accept=".pdf,.docx,.xlsx,.txt,.md,.csv,.json,.html,.htm,.png,.jpg,.jpeg,.webp" disabled={busy}
              onChange={e=>{const file=e.target.files?.[0];if(file)void upload(file);e.target.value=""}} />
            <label htmlFor="fileInput"><span>＋</span>{busy?"Processing...":"Add document"}</label>
          </div>
          <label className="visionToggle"><input type="checkbox" checked={visual} onChange={e=>setVisual(e.target.checked)} /><span /> Visual understanding</label>
          <div className="documentList">
            {docs.map(doc=>(
              <article key={doc.id}>
                <div className="fileIcon">{doc.kind.replace(".","").slice(0,3).toUpperCase()}</div>
                <div><strong title={doc.filename}>{doc.filename}</strong><small>Ready for questions</small></div>
                <button onClick={()=>removeDocument(doc.id)} aria-label={`Remove ${doc.filename}`}>×</button>
              </article>
            ))}
          </div>
        </section>
        <div className="webSource">
          <input value={url} onChange={e=>setUrl(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")void ingestUrl()}} placeholder="Paste a webpage URL" />
          <button disabled={busy||!url.trim()} onClick={ingestUrl}>Add</button>
        </div>
      </aside>

      <section className="chatShell">
        <header>
          <button className="mobileMenu" onClick={()=>setSidebarOpen(v=>!v)}>☰</button>
          <div><span className="statusDot" />RAG workspace</div>
          <span className="modelLabel">Gemma 3 · local</span>
        </header>

        {job&&busy&&(
          <section className="processing">
            <div className="character">
              <div className="head"><i/><i/><b/></div>
              <div className="body"><span/></div>
              <div className="arm left"/><div className="arm right"/>
              <div className="document"><span/><span/><span/><b/></div>
              <div className="database"><i/><i/><i/></div>
              <div className="particles"><i/><i/><i/><i/><i/></div>
            </div>
            <div className="processingInfo">
              <div className="processingTop"><div><small>Knowledge processing</small><h2>{job.message}</h2></div><strong>{progress}%</strong></div>
              <div className="progress"><span style={{width:`${progress}%`}}/></div>
              <div className="stageStrip">
                {[["opening","Opening"],["reading","Reading"],["vision","Understanding"],["rag","Embedding"],["database","Storing"]].map(([key,label])=>{
                  const active=job.stage===key||job.stage==="ocr"&&key==="reading"||job.stage==="pdf"&&key==="reading";
                  return <div className={active?"active":""} key={key}><i/><span>{label}</span></div>
                })}
              </div>
            </div>
          </section>
        )}

        {notice&&<div className="notice">{notice}<button onClick={()=>setNotice("")}>×</button></div>}

        <section className="conversation">
          {messages.map((message,index)=>(
            <article className={`message ${message.role}`} key={index}>
              {message.role==="assistant"&&<div className="avatar">D</div>}
              <div className="bubble">
                {message.content||<div className="typing"><i/><i/><i/></div>}
                {message.sources&&message.sources.length>0&&(
                  <div className="sources">
                    {message.sources.slice(0,4).map((source,i)=>(
                      <span key={i}><b>{i+1}</b><em>{source.filename}</em><small>Page {source.page_number}</small></span>
                    ))}
                  </div>
                )}
              </div>
            </article>
          ))}
          <div ref={chatEnd}/>
        </section>

        <form className="composer" onSubmit={e=>{e.preventDefault();void ask()}}>
          <div className="composerInner">
            <input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask about your documents..." disabled={chatBusy} />
            <button disabled={chatBusy||!question.trim()} aria-label="Send question">↑</button>
          </div>
          <small>Answers are generated from your indexed documents</small>
        </form>
      </section>

      <style jsx>{`
        :global(*) { box-sizing: border-box; }
        :global(body) { margin: 0; background: #090d16; color: #edf3ff; font-family: Inter, system-ui, sans-serif; }
        :global(button), :global(input) { font: inherit; }

        main {
          height: 100vh;
          display: grid;
          grid-template-columns: 270px minmax(0, 1fr);
          overflow: hidden;
        }
        .sidebar {
          position: relative;
          z-index: 20;
          min-width: 270px;
          border-right: 1px solid #19243a;
          background: #0d1423;
          padding: 20px 16px;
          display: flex;
          flex-direction: column;
          transition: margin-left .25s ease;
        }
        .sidebar.collapsed { margin-left: -270px; }
        .collapse {
          position: absolute;
          right: -12px;
          top: 82px;
          width: 24px;
          height: 24px;
          border: 1px solid #263650;
          border-radius: 50%;
          background: #10192a;
          color: #91a2bf;
        }
        .brand { display: flex; align-items: center; gap: 10px; height: 44px; }
        .brand > div {
          width: 38px; height: 38px; border-radius: 11px;
          background: linear-gradient(145deg, #76a5ff, #5570d4);
          display: grid; place-items: center; font-weight: 800;
        }
        .brand span { display: flex; flex-direction: column; }
        .brand strong { font-size: 14px; }
        .brand small { font-size: 9px; color: #7d8aa2; margin-top: 2px; }
        .newChat {
          height: 42px; margin: 20px 0 14px; padding: 0 13px;
          border: 1px solid #263650; border-radius: 10px;
          background: #151f32; color: #dce7f8; text-align: left;
        }
        .newChat span { color: #82aaff; margin-right: 8px; }

        .sourceBlock { min-height: 0; display: flex; flex-direction: column; }
        .sectionTitle {
          display: flex; justify-content: space-between; align-items: center;
          color: #8796af; font-size: 10px; text-transform: uppercase;
          letter-spacing: .08em; margin: 4px 4px 8px;
        }
        .sectionTitle b {
          width: 22px; height: 22px; border-radius: 7px;
          background: #19253a; display: grid; place-items: center;
          font-size: 10px; color: #9fb2d2;
        }
        .dropZone {
          height: 54px; border: 1px dashed #31415e; border-radius: 10px;
          display: grid; place-items: center;
        }
        .dropZone.dragging { border-color: #78a8ff; background: #18294a; }
        .dropZone input { display: none; }
        .dropZone label { font-size: 11px; color: #a7b8d3; cursor: pointer; }
        .dropZone label span {
          display: inline-grid; place-items: center; width: 20px; height: 20px;
          border-radius: 6px; background: #263855; margin-right: 7px;
        }
        .visionToggle {
          display: flex; align-items: center; gap: 7px;
          color: #7f8da5; font-size: 9px; margin: 9px 4px;
        }
        .visionToggle input { display: none; }
        .visionToggle > span {
          width: 26px; height: 15px; border-radius: 20px;
          background: #26344b; padding: 2px;
        }
        .visionToggle > span:after {
          content: ""; display: block; width: 11px; height: 11px;
          border-radius: 50%; background: #7d8ba4;
        }
        .visionToggle input:checked + span { background: #557bc2; }
        .visionToggle input:checked + span:after { transform: translateX(11px); background: white; }

        .documentList { overflow-y: auto; flex: 1; min-height: 0; }
        .documentList article {
          height: 54px; margin-top: 7px; border: 1px solid #1a263c;
          border-radius: 9px; background: #0f1828; display: flex;
          align-items: center; padding: 7px; gap: 8px;
        }
        .fileIcon {
          width: 34px; height: 34px; flex: none; border-radius: 8px;
          background: #1b2a43; color: #91b1ee; display: grid;
          place-items: center; font-size: 8px; font-weight: 800;
        }
        .documentList article > div:nth-child(2) { min-width: 0; flex: 1; }
        .documentList strong, .documentList small { display: block; }
        .documentList strong {
          max-width: 150px; font-size: 10px; white-space: nowrap;
          overflow: hidden; text-overflow: ellipsis;
        }
        .documentList small { font-size: 8px; color: #71829d; margin-top: 3px; }
        .documentList article button { border: 0; background: none; color: #6f7e99; cursor: pointer; }

        .webSource { display: flex; gap: 6px; margin-top: 12px; }
        .webSource input {
          min-width: 0; width: 0; flex: 1; border: 1px solid #26344e;
          border-radius: 8px; background: #090e1b; color: white; padding: 9px; font-size: 10px;
        }
        .webSource button {
          border: 0; border-radius: 8px; background: #263b60;
          color: #c3d2ec; font-size: 10px; padding: 0 10px;
        }

        .chatShell {
          min-width: 0; height: 100vh; display: grid;
          grid-template-rows: 62px auto minmax(0, 1fr) 82px;
          overflow: hidden;
          background: radial-gradient(circle at 50% 20%, rgba(55,86,150,.08), transparent 32%), #090d16;
        }
        header {
          border-bottom: 1px solid #19243a; display: flex; align-items: center;
          justify-content: space-between; padding: 0 28px;
          color: #91a0b8; font-size: 11px;
        }
        .statusDot {
          display: inline-block; width: 7px; height: 7px; border-radius: 50%;
          background: #69dba3; margin-right: 8px; box-shadow: 0 0 10px #69dba3;
        }
        .modelLabel {
          border: 1px solid #25334a; border-radius: 20px;
          padding: 7px 10px; font-size: 9px;
        }
        .mobileMenu { display: none; }
        .notice {
          position: absolute; top: 72px; right: 24px; z-index: 30;
          border: 1px solid #2b405f; border-radius: 9px; background: #101827;
          color: #9fb0c8; padding: 9px 10px; font-size: 10px;
        }
        .notice button { border: 0; background: none; color: #8393aa; margin-left: 8px; }

        .processing {
          height: 172px; margin: 12px 28px 0; border: 1px solid #263852;
          border-radius: 16px; background: linear-gradient(135deg, #111a2b, #0b1120);
          display: grid; grid-template-columns: 210px minmax(0, 1fr); overflow: hidden;
        }
        .character { position: relative; perspective: 600px; }
        .character .head {
          position: absolute; width: 58px; height: 50px; left: 78px; top: 20px;
          border-radius: 18px; background: linear-gradient(145deg, #91b1ff, #536fa9);
          z-index: 3; box-shadow: 0 10px 20px #0005;
        }
        .character .head i {
          position: absolute; width: 7px; height: 9px; border-radius: 50%;
          top: 20px; background: #91d7ff; box-shadow: 0 0 10px #91d7ff;
        }
        .character .head i:first-child { left: 15px; }
        .character .head i:nth-child(2) { right: 15px; }
        .character .head b {
          position: absolute; width: 14px; height: 2px; border-radius: 2px;
          background: #78aaf0; left: 22px; bottom: 9px;
        }
        .character .body {
          position: absolute; width: 54px; height: 58px; left: 80px; top: 66px;
          border-radius: 18px 18px 12px 12px; background: #5c73ab;
        }
        .character .body span {
          position: absolute; width: 14px; height: 14px;
          border: 2px solid #9ec1ff; border-radius: 50%; left: 18px; top: 15px;
          box-shadow: 0 0 15px #78aaff;
        }
        .character .arm {
          position: absolute; width: 14px; height: 48px; top: 70px;
          border-radius: 10px; background: #4d6196;
        }
        .character .arm.left { left: 67px; transform: rotate(18deg); }
        .character .arm.right { right: 76px; transform: rotate(-18deg); }
        .document {
          position: absolute; width: 48px; height: 62px; right: 18px; top: 50px;
          border-radius: 5px; background: #d9e6ff;
          transform: rotateY(-18deg) rotateZ(-5deg); padding: 10px;
        }
        .document span { display: block; height: 3px; border-radius: 3px; margin: 5px 0; background: #7d91b2; }
        .document b {
          position: absolute; left: 0; right: 0; height: 5px; top: 12px;
          background: linear-gradient(90deg, transparent, #63a5ff, transparent);
          animation: scan 1.8s ease-in-out infinite;
        }
        .database { position: absolute; width: 42px; height: 48px; left: 18px; bottom: 18px; }
        .database i {
          position: absolute; left: 0; width: 42px; height: 18px;
          border-radius: 50%; border: 2px solid #74cfae; background: #287c70;
        }
        .database i:nth-child(2) { top: 14px; }
        .database i:nth-child(3) { top: 28px; }
        .particles i {
          position: absolute; width: 5px; height: 5px; border-radius: 2px;
          background: #83b1ff; left: 82px; bottom: 70px;
          animation: particle 1.8s ease-in infinite;
        }
        .particles i:nth-child(2) { animation-delay: -.35s; }
        .particles i:nth-child(3) { animation-delay: -.7s; }
        .particles i:nth-child(4) { animation-delay: -1.05s; }
        .particles i:nth-child(5) { animation-delay: -1.4s; }
        .processingInfo { min-width: 0; padding: 20px 22px 14px; }
        .processingTop { display: flex; justify-content: space-between; }
        .processingTop small {
          color: #71829e; text-transform: uppercase;
          font-size: 8px; letter-spacing: .12em;
        }
        .processingTop h2 { font-size: 13px; margin: 5px 0; }
        .processingTop strong { color: #94b3ef; font-size: 12px; }
        .progress { height: 6px; border-radius: 10px; background: #19243a; overflow: hidden; }
        .progress span {
          display: block; height: 100%;
          background: linear-gradient(90deg, #557fe0, #78abff, #72d6b2);
          box-shadow: 0 0 12px #78abff; transition: width .5s;
        }
        .stageStrip { display: grid; grid-template-columns: repeat(5, 1fr); margin-top: 14px; }
        .stageStrip div { display: flex; align-items: center; gap: 6px; color: #667791; font-size: 8px; }
        .stageStrip i { width: 7px; height: 7px; border-radius: 50%; background: #263650; }
        .stageStrip div.active { color: #b6c9e8; }
        .stageStrip div.active i { background: #78aaff; box-shadow: 0 0 10px #78aaff; }

        .conversation {
          min-height: 0; overflow-y: auto; padding: 24px 28px 12px;
        }
        .message { display: flex; gap: 10px; margin: 0 0 18px; animation: messageIn .25s ease-out; }
        .message.user { justify-content: flex-end; }
        .avatar {
          width: 30px; height: 30px; flex: none; border-radius: 9px;
          background: linear-gradient(145deg, #7da7ff, #536bc1);
          display: grid; place-items: center; font-size: 11px; font-weight: 800;
        }
        .bubble {
          max-width: min(680px, 75%); border: 1px solid #1b2940;
          border-radius: 14px; background: #101827; padding: 12px 14px;
          font-size: 13px; line-height: 1.65; color: #ccd7e8;
        }
        .message.user .bubble { background: #1a2943; border-color: #2b4164; color: #edf3ff; }
        .typing { display: flex; gap: 4px; height: 16px; align-items: center; }
        .typing i {
          width: 5px; height: 5px; border-radius: 50%;
          background: #8094b7; animation: dotPulse 1s infinite;
        }
        .typing i:nth-child(2) { animation-delay: .15s; }
        .typing i:nth-child(3) { animation-delay: .3s; }

        .sources { display: flex; gap: 6px; margin-top: 10px; flex-wrap: wrap; }
        .sources span {
          min-width: 150px; border: 1px solid #27374f; border-radius: 8px;
          padding: 6px 8px; display: grid; grid-template-columns: 20px 1fr; column-gap: 6px;
        }
        .sources b {
          grid-row: 1 / 3; width: 20px; height: 20px; border-radius: 6px;
          background: #263e64; display: grid; place-items: center; font-size: 8px;
        }
        .sources em {
          font-style: normal; font-size: 9px; white-space: nowrap;
          overflow: hidden; text-overflow: ellipsis;
        }
        .sources small { font-size: 8px; color: #71839d; }

        .composer {
          border-top: 1px solid #19243a; padding: 10px 28px 8px; background: #090d16;
        }
        .composerInner {
          height: 46px; display: flex; gap: 8px; border: 1px solid #263650;
          border-radius: 12px; background: #101727; padding: 5px;
        }
        .composerInner:focus-within { border-color: #557dc4; }
        .composerInner input {
          min-width: 0; flex: 1; border: 0; outline: 0;
          background: transparent; color: white; padding: 0 10px;
        }
        .composerInner input::placeholder { color: #687996; }
        .composerInner button {
          width: 36px; height: 36px; border: 0; border-radius: 9px;
          background: #557bd1; color: white; font-size: 17px;
        }
        .composerInner button:disabled { opacity: .35; }
        .composer > small {
          display: block; text-align: center;
          color: #5f6d84; font-size: 8px; margin-top: 5px;
        }

        @keyframes scan { 0%,100% { top: 8px; } 50% { top: 48px; } }
        @keyframes particle {
          0% { transform: translate(-20px,15px); opacity: 0; }
          30% { opacity: 1; }
          100% { transform: translate(65px,-25px); opacity: 0; }
        }
        @keyframes dotPulse { 50% { opacity: .25; transform: translateY(-2px); } }
        @keyframes messageIn { from { opacity: 0; transform: translateY(5px); } }

        @media (max-width: 900px) {
          main { grid-template-columns: 230px minmax(0,1fr); }
          .sidebar { min-width: 230px; }
          .sidebar.collapsed { margin-left: -230px; }
          .processing { grid-template-columns: 170px minmax(0,1fr); }
          .collapse { display: none; }
        }
        @media (max-width: 680px) {
          main { display: block; }
          .sidebar {
            position: absolute; left: 0; top: 0; bottom: 0;
            width: 230px; min-width: 230px;
          }
          .sidebar.collapsed { margin-left: -230px; }
          .chatShell { width: 100vw; }
          header { padding: 0 14px; }
          .mobileMenu {
            display: block; border: 0; background: none; color: white;
          }
          .modelLabel { display: none; }
          .processing {
            margin: 10px 12px 0; height: 180px;
            grid-template-columns: 130px minmax(0,1fr);
          }
          .character { transform: scale(.82); transform-origin: center; }
          .processingInfo { padding: 14px; }
          .stageStrip { grid-template-columns: repeat(3,1fr); }
          .conversation { padding: 16px 12px; }
          .composer { padding: 10px 12px; }
          .bubble { max-width: 88%; }
        }
        @media (prefers-reduced-motion: reduce) {
          * { animation-duration: .001ms !important; animation-iteration-count: 1 !important; }
        }
      `}</style>
    </main>
  );
}
