(() => {
  const page = location.pathname.replace(/^\/+|\/+$/g, "");
  const titles = {chat:"AI Chatbot",documents:"Document Assistant",articles:"AI Article Generator",audio:"Audio Transcription"};
  const root = document.getElementById("workspace");
  const glyph = {chat:"&#10038;",documents:"&#9635;",articles:"&#9998;",audio:"&#9686;"};
  const screens = {
    chat:'<div class="chat-layout"><aside class="conversation-sidebar"><div class="conversation-head"><span class="kicker">YOUR CHATS</span><button id="new-chat" class="button green new-chat">+ New chat</button></div><div id="conversation-history" class="conversation-history" aria-label="Conversation history"></div></aside><section class="panel chat-panel"><div class="panel-head"><div><span class="kicker">LOCAL MODEL</span><h2 id="chat-title">New conversation</h2></div><button id="clear" class="text-button">Clear conversation</button></div><div class="chat-log" id="log" aria-live="polite"><div class="empty"><span>&#10038;</span><h3>What is on your mind?</h3><p>Ask a question to start chatting with your local model.</p><div class="suggestions"><button>Help me brainstorm ideas</button><button>Explain a complex topic simply</button></div></div></div><form id="chat-form" class="composer"><label class="sr-only" for="chat-input">Your message</label><textarea id="chat-input" rows="2" placeholder="Ask OmniAI anything..." required></textarea><div class="compose-bottom"><span>Enter to send - Shift + Enter for a new line</span><button class="button green" type="submit">Send message &#8593;</button></div><div class="feedback" role="alert" hidden></div></form></section></div><span class="hint">Runs locally through LM Studio. Responses can make mistakes.</span>',
    documents:'<div class="documents-layout"><section class="panel document-library-panel"><div class="panel-head"><div><span class="kicker">YOUR DOCUMENTS</span><h2>PDF library</h2></div></div><form id="document-upload-form" class="form"><label class="upload" for="doc-file"><span class="upload-icon">&#8593;</span><strong>Choose a PDF</strong><span>PDF only · Up to 25 MB and 500 pages</span><input id="doc-file" type="file" accept=".pdf,application/pdf" required><span class="filename" id="doc-name">No file selected</span></label><div class="processing-status" id="upload-status" role="status" aria-live="polite" hidden><span class="spinner"></span><span id="upload-status-text"></span></div><div class="feedback" role="alert" hidden></div><div class="actions"><span class="hint">First use downloads the local embedding model.</span><button class="button green" type="submit">Upload and process</button></div></form><div class="document-library"><div class="library-label"><span class="kicker">SAVED LOCALLY</span><span id="document-count" class="library-count">0 PDFs</span></div><div id="document-list" class="document-list" aria-live="polite"><p class="history-empty">Loading saved PDFs...</p></div></div></section><section class="panel document-chat-panel"><div class="panel-head document-chat-head"><div class="selected-document"><span class="kicker">DOCUMENT ASSISTANT</span><h2 id="selected-document-name">Select a PDF to begin</h2><p class="hint" id="selected-document-meta">Your PDFs and embeddings remain on this computer.</p></div><button id="doc-clear" class="text-button" type="button" disabled>Clear conversation</button></div><div class="document-processing" id="document-processing" role="status" aria-live="polite" hidden><span class="spinner"></span><span id="document-processing-text"></span></div><div class="doc-chat-log" id="doc-chat-log" aria-live="polite"><div class="empty"><span>&#9635;</span><h3>Ask your document</h3><p>Select a saved PDF, then ask a question. Answers include source pages.</p></div></div><form id="document-form" class="document-composer"><label class="sr-only" for="question">Question about the selected PDF</label><textarea id="question" rows="2" placeholder="Select a document to ask a question..." required disabled></textarea><div class="compose-bottom"><span>Retrieved passages are cited by document and page.</span><button class="button green" type="submit" disabled>Ask OmniAI &#8593;</button></div><div class="feedback" role="alert" hidden></div></form></section></div>',
    articles:'<section class="panel article-form-panel"><div class="panel-head"><div><span class="kicker">LOCAL WRITING STUDIO</span><h2>Shape your next article</h2></div><span class="local-badge"><i></i> LM Studio · local</span></div><form id="article-form" class="form"><div><label class="label" for="topic">What should the article cover?</label><textarea id="topic" rows="3" maxlength="2000" placeholder="Describe your topic, key points, or angle..." required></textarea></div><div class="fields"><div><label class="label" for="audience">Target audience</label><input id="audience" value="General readers" maxlength="200" placeholder="e.g. new entrepreneurs" required></div><div><label class="label" for="language">Language</label><select id="language"><option value="English">English</option><option value="German">German (Deutsch)</option></select></div></div><div class="fields"><div><label class="label" for="style">Writing style</label><select id="style"><option>Informative</option><option>Conversational</option><option>Professional</option><option>Persuasive</option><option>Academic</option><option>Narrative</option></select></div><div><label class="label" for="length">Article length</label><select id="length"><option value="short">Short · 400–600 words</option><option value="medium" selected>Medium · 700–1,000 words</option><option value="long">Long · 1,200–1,500 words</option></select></div></div><div class="feedback" role="alert" hidden></div><div class="actions article-form-actions"><span class="hint">Your prompt and draft stay on this computer.</span><button class="button green generate-button" type="submit"><span class="generate-label">Generate article</span><span class="generate-icon">&#10022;</span></button></div></form></section><section class="result article-result" id="article-result" hidden><div class="article-result-head"><div><span class="kicker">YOUR FIRST DRAFT</span><h2 id="article-heading">Article draft</h2><p id="article-details" class="hint"></p></div><div class="article-actions"><button id="copy-article" class="button light" type="button">Copy</button><button id="save-article" class="button light" type="button">Save draft</button><button id="download-txt" class="button light" type="button">Download .txt</button><button id="download-md" class="button light" type="button">Download .md</button></div></div><article class="article-editor" id="article-output" aria-label="Generated article"></article></section><section class="panel saved-articles-panel"><div class="panel-head"><div><span class="kicker">KEPT IN THIS BROWSER</span><h2>Saved drafts</h2></div><span class="library-count" id="saved-article-count">0 drafts</span></div><div class="saved-article-list" id="saved-article-list"><p class="history-empty">Saved articles will appear here.</p></div><div class="feedback" id="article-save-feedback" role="alert" hidden></div></section>',
    audio:'<section class="panel audio-panel"><div class="panel-head"><div><span class="kicker">ON-DEVICE SPEECH TO TEXT</span><h2>Transcribe a recording</h2></div><span class="local-badge"><i></i> CPU - private</span></div><form id="audio-form" class="form"><label class="upload" for="audio-file"><span class="upload-icon">&#9686;</span><strong>Choose an audio file</strong><span>WAV, MP3, M4A, FLAC, OGG, WEBM or MP4 - up to 25 MB</span><input id="audio-file" type="file" accept=".wav,.mp3,.m4a,.flac,.ogg,.webm,.mp4,audio/*" required><span class="filename" id="audio-name">No file selected</span></label><div class="fields"><div><label class="label" for="language">Language</label><select id="language"><option value="">Detect automatically</option><option value="en">English</option><option value="de">German</option><option value="es">Spanish</option><option value="fr">French</option><option value="it">Italian</option><option value="pt">Portuguese</option><option value="nl">Dutch</option><option value="pl">Polish</option><option value="ru">Russian</option><option value="ja">Japanese</option><option value="zh">Chinese</option><option value="ar">Arabic</option><option value="hi">Hindi</option><option value="uk">Ukrainian</option><option value="sv">Swedish</option><option value="tr">Turkish</option></select></div><div class="audio-model-note"><span class="label">Local model</span><p>Whisper Tiny - CPU int8</p></div></div><div class="audio-processing" id="audio-processing" role="status" aria-live="polite" hidden><span class="spinner"></span><span id="audio-processing-text">Transcribing on this computer...</span></div><div class="feedback" role="alert" hidden></div><div class="actions"><span class="hint">Long recordings are decoded in short local sections. Audio is removed after transcription.</span><button class="button green" type="submit">Transcribe audio <span>&#8594;</span></button></div></form></section><section class="result audio-result" id="audio-result" hidden><div class="result-head"><span class="result-icon">&#9686;</span><div><span class="kicker">TRANSCRIPTION</span><h2 id="audio-meta">Your transcript</h2></div><div class="audio-result-actions"><button id="copy-transcript" class="button light" type="button">Copy transcript</button><button id="download-transcript" class="button light" type="button">Download .txt</button></div></div><div class="result-text transcript-editor" id="transcript" aria-live="polite"></div></section>'
  };

  function toast(message) {
    let stack = document.getElementById("toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "toast-stack";
      stack.className = "toast-stack";
      stack.setAttribute("role", "status");
      stack.setAttribute("aria-live", "polite");
      document.body.append(stack);
    }
    const item = document.createElement("div");
    item.className = "toast";
    item.textContent = message;
    stack.append(item);
    window.setTimeout(() => item.remove(), 3600);
  }
  function setStatus(text,error) {
    const span=document.querySelector(".api-status span");
    if(span){span.textContent=text;span.parentElement.classList.toggle("status-error",!!error);}
  }
  fetch("/api/health").then(r=>{if(!r.ok)throw Error();setStatus("Local API");}).catch(()=>setStatus("API unavailable",true));
  async function send(url,options) {
    const response=await fetch(url,options);
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw Error(data.error||"The request could not be completed.");
    return data;
  }
  function feedback(form,message,error) {
    const box=form.querySelector(".feedback");
    box.textContent=message;
    box.className="feedback"+(error?" error":"");
    box.hidden=!message;
  }
  function busy(button,value,label) {
    if(!button.dataset.original)button.dataset.original=button.textContent;
    button.disabled=value;
    button.textContent=value?label:button.dataset.original;
  }
  function setupShell(key,description) {
    document.title="OmniAI - "+titles[key];
    document.getElementById("crumb").textContent=titles[key];
    document.querySelectorAll("[data-nav]").forEach(a=>a.classList.toggle("active",a.dataset.nav===key));
    root.innerHTML='<div class="workspace-heading"><div><p class="eyebrow"><i></i>OMNIAI TOOLKIT <span>/</span> '+key.toUpperCase()+'</p><h1>'+titles[key]+'</h1><p>'+description+'</p></div><span class="heading-icon '+key+'">'+glyph[key]+'</span></div>'+screens[key];
  }
  function addMessage(log,role,text) {
    const empty=log.querySelector(".empty");
    if(empty)empty.remove();
    const row=document.createElement("div");
    row.className="message "+role;
    const label=document.createElement("small");
    label.textContent=role==="user"?"YOU":"OMNIAI";
    const bubble=document.createElement("div");
    bubble.className="bubble";
    bubble.textContent=text;
    row.append(label,bubble);
    log.append(row);
    log.scrollTop=log.scrollHeight;
    return bubble;
  }
  async function copyText(id,button) {
    try { await navigator.clipboard.writeText(document.getElementById(id).textContent); button.textContent="Copied"; toast("Copied to clipboard"); }
    catch (_) { toast("Clipboard access is unavailable in this browser"); }
    window.setTimeout(()=>{button.textContent="Copy text";},1800);
  }

  if(root&&titles[page]) {
    const descriptions={chat:"A calm place to ask, explore, and work through ideas with your local model.",documents:"Bring a file and ask a question. OmniAI will use the document as its reference.",articles:"Shape a topic into a thoughtful first draft. Choose the audience and voice to guide the result.",audio:"Turn a recording into readable text with on-device speech recognition."};
    setupShell(page,descriptions[page]);
    if(page==="chat") {
      const form=document.getElementById("chat-form"),input=document.getElementById("chat-input"),log=document.getElementById("log"),button=form.querySelector('[type="submit"]'),historyList=document.getElementById("conversation-history"),title=document.getElementById("chat-title");
      let conversations=[],activeId=null,activeMessages=[],pending=false;
      const emptyChat=()=>'<div class="empty"><span>&#10038;</span><h3>What is on your mind?</h3><p>Ask a question to start chatting with your local model.</p><div class="suggestions"><button>Help me brainstorm ideas</button><button>Explain a complex topic simply</button></div></div>';
      function renderHistory(){
        historyList.replaceChildren();
        if(!conversations.length){const note=document.createElement("p");note.className="history-empty";note.textContent="Your saved conversations will appear here.";historyList.append(note);return;}
        conversations.slice().reverse().forEach(chat=>{
          const item=document.createElement("div");item.className="history-item"+(chat.id===activeId?" active":"");
          const open=document.createElement("button");open.className="history-open";open.type="button";open.textContent=chat.title||"New conversation";open.addEventListener("click",()=>openChat(chat.id));
          const remove=document.createElement("button");remove.className="history-remove";remove.type="button";remove.setAttribute("aria-label","Delete conversation");remove.title="Delete conversation";remove.textContent="×";remove.addEventListener("click",()=>deleteChat(chat.id));
          item.append(open,remove);historyList.append(item);
        });
      }
      async function refreshHistory(){try{const data=await send("/api/chat/conversations");conversations=data.conversations||[];renderHistory();}catch(err){feedback(form,"Could not load saved conversations: "+err.message,true);}}
      async function openChat(id){if(pending)return;feedback(form,"",false);try{const chat=await send("/api/chat/conversations/"+encodeURIComponent(id));activeId=chat.id;activeMessages=chat.messages.map(m=>({role:m.role,content:m.content}));title.textContent=chat.title||"Conversation";log.replaceChildren();activeMessages.forEach(m=>addMessage(log,m.role,m.content));renderHistory();}catch(err){feedback(form,"Could not open this conversation: "+err.message,true);}}
      function startChat(){if(pending)return;activeId=null;activeMessages=[];title.textContent="New conversation";log.innerHTML=emptyChat();input.value="";feedback(form,"",false);renderHistory();input.focus();}
      async function deleteChat(id){if(pending)return;try{await send("/api/chat/conversations/"+encodeURIComponent(id),{method:"DELETE"});if(activeId===id)startChat();await refreshHistory();toast("Conversation deleted");}catch(err){feedback(form,"Could not delete this conversation: "+err.message,true);}}
      document.getElementById("new-chat").addEventListener("click",startChat);
      document.getElementById("new-chat").setAttribute("aria-label","Start a new chat");
      log.addEventListener("click",e=>{const suggestion=e.target.closest(".suggestions button");if(suggestion){input.value=suggestion.textContent;input.focus();}});
      document.getElementById("clear").addEventListener("click",()=>{if(activeId)deleteChat(activeId);else startChat();});
      input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();form.requestSubmit();}});
      form.addEventListener("submit",async e=>{
        e.preventDefault();const text=input.value.trim();if(!text||pending)return;
        activeMessages.push({role:"user",content:text});addMessage(log,"user",text);input.value="";
        pending=true;document.getElementById("new-chat").disabled=true;document.getElementById("clear").disabled=true;busy(button,true,"Thinking...");feedback(form,"",false);
        const reply=addMessage(log,"assistant","Thinking...");
        try {
          const data=await send("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:activeMessages,conversation_id:activeId})});
          activeId=data.conversation_id;reply.textContent=data.reply;activeMessages.push({role:"assistant",content:data.reply});title.textContent=conversations.find(c=>c.id===activeId)?.title||activeMessages.find(m=>m.role==="user")?.content.slice(0,80)||"Conversation";await refreshHistory();toast("Response received and conversation saved");
        } catch(err) { reply.remove();activeMessages.pop();feedback(form,err.message||"Could not reach the local model or save this conversation.",true); }
        finally { pending=false;document.getElementById("new-chat").disabled=false;document.getElementById("clear").disabled=false;busy(button,false); }
      });
      refreshHistory();
    }
    if(page==="documents") {
      {
      const uploadForm=document.getElementById("document-upload-form"),file=document.getElementById("doc-file"),uploadButton=uploadForm.querySelector('[type="submit"]');
      const askForm=document.getElementById("document-form"),question=document.getElementById("question"),askButton=askForm.querySelector('[type="submit"]');
      const library=document.getElementById("document-list"),log=document.getElementById("doc-chat-log"),selectedName=document.getElementById("selected-document-name");
      const selectedMeta=document.getElementById("selected-document-meta"),clearButton=document.getElementById("doc-clear"),processing=document.getElementById("document-processing");
      const uploadStatus=document.getElementById("upload-status"),threads=new Map();let selectedId=null,pending=false;
      file.addEventListener("change",()=>document.getElementById("doc-name").textContent=file.files[0]?.name||"No file selected");
      function emptyThread(){log.innerHTML='<div class="empty"><span>&#9635;</span><h3>Ask your document</h3><p>Select a saved PDF, then ask a question. Answers include source pages.</p></div>';}
      function setProcessing(show,text){processing.hidden=!show;document.getElementById("document-processing-text").textContent=text||"";}
      function appendTurn(turn){const message=addMessage(log,turn.role,turn.text);if(turn.error)message.classList.add("error");if(turn.role!=="assistant"||!turn.sources?.length)return;const refs=document.createElement("div");refs.className="source-citations";refs.setAttribute("aria-label","Answer sources");turn.sources.forEach(source=>{const chip=document.createElement("span");chip.className="source-chip";const pages=(source.pages||[]).join(", ");chip.textContent=source.document_name+(pages?` · p. ${pages}`:"");refs.append(chip);});message.append(refs);}
      function selectDocument(doc){selectedId=doc?.id||null;selectedName.textContent=doc?.filename||"Select a PDF to begin";selectedMeta.textContent=doc?`${doc.page_count} pages · ${doc.chunk_count||0} chunks · ${Math.max(1,Math.ceil((doc.file_size||0)/1024))} KB`:"Your PDFs and embeddings remain on this computer.";question.disabled=!doc||pending;askButton.disabled=!doc||pending;clearButton.disabled=!doc||pending;question.placeholder=doc?"Ask a question about this PDF...":"Select a document to ask a question...";library.querySelectorAll(".document-item").forEach(row=>row.classList.toggle("active",row.dataset.id===selectedId));if(doc){const thread=threads.get(doc.id)||[];log.replaceChildren();if(!thread.length)emptyThread();else thread.forEach(appendTurn);}else emptyThread();}
      function setPending(value){pending=value;question.disabled=value||!selectedId;askButton.disabled=value||!selectedId;clearButton.disabled=value||!selectedId;library.querySelectorAll("button").forEach(button=>button.disabled=value);}
      async function loadDocuments(preferredId){try{const data=await send("/api/documents"),docs=data.documents||[];document.getElementById("document-count").textContent=`${docs.length} ${docs.length===1?"PDF":"PDFs"}`;library.replaceChildren();if(!docs.length){const note=document.createElement("p");note.className="history-empty";note.textContent="Uploaded PDFs will appear here.";library.append(note);selectDocument(null);return;}docs.forEach(doc=>{const row=document.createElement("div");row.className="document-item";row.dataset.id=doc.id;const open=document.createElement("button");open.className="document-open";open.type="button";open.textContent=doc.filename;open.title=doc.filename;open.addEventListener("click",()=>selectDocument(doc));const status=document.createElement("span");status.className="document-ready";status.textContent="Ready";status.title="PDF text and local embeddings are ready";const meta=document.createElement("span");meta.className="document-pages";meta.textContent=`${doc.page_count} pages · ${doc.chunk_count||0} chunks`;const remove=document.createElement("button");remove.className="document-remove";remove.type="button";remove.setAttribute("aria-label","Delete "+doc.filename);remove.title="Delete document and local embeddings";remove.textContent="×";remove.addEventListener("click",()=>deleteDocument(doc));row.append(open,status,meta,remove);library.append(row);});const chosen=docs.find(doc=>doc.id===preferredId)||docs.find(doc=>doc.id===selectedId)||null;selectDocument(chosen);}catch(err){library.replaceChildren();const note=document.createElement("p");note.className="feedback error";note.textContent="Could not load saved PDFs: "+err.message;library.append(note);}}
      async function deleteDocument(doc){if(pending)return;try{await send("/api/documents/"+encodeURIComponent(doc.id),{method:"DELETE"});threads.delete(doc.id);if(selectedId===doc.id)selectDocument(null);await loadDocuments();toast("Document and local embeddings deleted");}catch(err){feedback(uploadForm,"Could not delete the document: "+err.message,true);}}
      uploadForm.addEventListener("submit",async e=>{e.preventDefault();if(!file.files[0]||pending)return;const fd=new FormData();fd.append("file",file.files[0]);busy(uploadButton,true,"Processing PDF...");feedback(uploadForm,"",false);uploadStatus.hidden=false;document.getElementById("upload-status-text").textContent="Uploading PDF, extracting pages and creating local embeddings...";try{const data=await send("/api/documents/upload",{method:"POST",body:fd});await loadDocuments(data.id);file.value="";document.getElementById("doc-name").textContent="No file selected";document.getElementById("upload-status-text").textContent=data.duplicate?"This PDF was already saved and its local embeddings are ready.":`Ready: ${data.page_count} pages split into ${data.chunk_count} searchable sections.`;document.querySelector("#upload-status .spinner").hidden=true;toast(data.duplicate?"Existing PDF selected":"PDF processed and saved locally");window.setTimeout(()=>{uploadStatus.hidden=true;document.querySelector("#upload-status .spinner").hidden=false;},5000);}catch(err){uploadStatus.hidden=true;feedback(uploadForm,err.message||"PDF processing failed.",true);}finally{busy(uploadButton,false);}});
      clearButton.addEventListener("click",()=>{if(!selectedId||pending)return;threads.set(selectedId,[]);emptyThread();toast("This document conversation was cleared");});
      question.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();askForm.requestSubmit();}});
      askForm.addEventListener("submit",async e=>{e.preventDefault();const text=question.value.trim(),targetId=selectedId;if(!text||!targetId||pending)return;const thread=threads.get(targetId)||[];thread.push({role:"user",text});threads.set(targetId,thread);if(log.querySelector(".empty"))log.replaceChildren();appendTurn(thread[thread.length-1]);question.value="";setPending(true);busy(askButton,true,"Searching...");feedback(askForm,"",false);setProcessing(true,"Searching local PDF sections and asking the LM Studio model...");const waiting=addMessage(log,"assistant","Finding relevant passages and preparing an answer...");try{const body=new FormData();body.append("document_id",targetId);body.append("question",text);const data=await send("/api/documents/ask",{method:"POST",body});waiting.parentElement.remove();const answer={role:"assistant",text:data.answer||"The local model did not return an answer.",sources:data.sources||[]};thread.push(answer);threads.set(targetId,thread);appendTurn(answer);toast(data.grounded?"Document answer is ready":"No supporting passage was found");}catch(err){waiting.parentElement.remove();const message=err.message||"Could not reach the local document service.";thread.push({role:"assistant",text:message,error:true,sources:[]});appendTurn(thread[thread.length-1]);}finally{setProcessing(false);setPending(false);busy(askButton,false);question.focus();}});
      loadDocuments();
      }
      if(false){
      const uploadForm=document.getElementById("document-upload-form"),file=document.getElementById("doc-file"),uploadButton=uploadForm.querySelector('[type="submit"]');
      const askForm=document.getElementById("document-form"),askButton=askForm.querySelector('[type="submit"]'),library=document.getElementById("document-list"),askPanel=document.getElementById("document-question-panel");
      file.addEventListener("change",()=>document.getElementById("doc-name").textContent=file.files[0]?.name||"No file selected");
      function selectDocument(doc){
        document.getElementById("document-id").value=doc.id;
        document.getElementById("selected-document-name").textContent=doc.filename;
        document.getElementById("selected-document-meta").textContent=doc.page_count+" pages · "+(doc.chunk_count||0)+" chunks · "+Math.max(1,Math.ceil(doc.file_size/1024))+" KB";
        askPanel.hidden=false;document.getElementById("doc-result").hidden=true;
        library.querySelectorAll(".document-item").forEach(row=>row.classList.toggle("active",row.dataset.id===doc.id));
      }
      async function loadDocuments(selectId){
        try {
          const data=await send("/api/documents");const docs=data.documents||[];library.replaceChildren();
          if(!docs.length){const note=document.createElement("p");note.className="history-empty";note.textContent="Uploaded PDFs will appear here.";library.append(note);askPanel.hidden=true;return;}
          docs.forEach(doc=>{
            const row=document.createElement("div");row.className="document-item";row.dataset.id=doc.id;
            const open=document.createElement("button");open.className="document-open";open.type="button";open.textContent=doc.filename;open.title=doc.filename;open.addEventListener("click",()=>selectDocument(doc));
            const meta=document.createElement("span");meta.className="document-pages";meta.textContent=doc.page_count+" pages · "+(doc.chunk_count||0)+" chunks";
            const remove=document.createElement("button");remove.className="document-remove";remove.type="button";remove.setAttribute("aria-label","Delete "+doc.filename);remove.title="Delete document";remove.textContent="×";remove.addEventListener("click",()=>deleteDocument(doc.id));
            row.append(open,meta,remove);library.append(row);
          });
          const chosen=docs.find(doc=>doc.id===selectId)||docs.find(doc=>doc.id===document.getElementById("document-id").value);
          if(chosen)selectDocument(chosen);else askPanel.hidden=true;
        } catch(err) {library.replaceChildren();const note=document.createElement("p");note.className="feedback error";note.textContent="Could not load saved PDFs: "+err.message;library.append(note);}
      }
      async function deleteDocument(id){
        try {
          await send("/api/documents/"+encodeURIComponent(id),{method:"DELETE"});
          if(document.getElementById("document-id").value===id){document.getElementById("document-id").value="";askPanel.hidden=true;}
          await loadDocuments();toast("Document and local embeddings deleted");
        } catch(err) {feedback(uploadForm,"Could not delete the document: "+err.message,true);}
      }
      uploadForm.addEventListener("submit",async e=>{
        e.preventDefault();if(!file.files[0])return;
        const fd=new FormData();fd.append("file",file.files[0]);busy(uploadButton,true,"Uploading...");feedback(uploadForm,"",false);
        try {const data=await send("/api/documents/upload",{method:"POST",body:fd});await loadDocuments(data.id);file.value="";document.getElementById("doc-name").textContent="No file selected";toast(data.duplicate?"Already saved · "+data.filename:"PDF saved · "+data.page_count+" pages · "+data.chunk_count+" chunks embedded");}
        catch(err) {feedback(uploadForm,err.message,true);}
        finally {busy(uploadButton,false);}
      });
      document.getElementById("close-document").addEventListener("click",()=>{askPanel.hidden=true;document.getElementById("document-id").value="";library.querySelectorAll(".document-item").forEach(row=>row.classList.remove("active"));});
      askForm.addEventListener("submit",async e=>{
        e.preventDefault();const fd=new FormData();fd.append("document_id",document.getElementById("document-id").value);fd.append("question",document.getElementById("question").value);
        busy(askButton,true,"Reading...");feedback(askForm,"",false);document.getElementById("doc-result").hidden=true;
        try {const data=await send("/api/documents/ask",{method:"POST",body:fd});const citations=(data.sources||[]).map(source=>source.document_name+" (pages "+source.pages.join(", ")+")").join("; ");document.getElementById("doc-answer").textContent=data.answer+(citations?"\n\nSources: "+citations:"");document.getElementById("doc-result").hidden=false;toast(data.grounded?"Document answer is ready":"No relevant answer was found in the document");}
        catch(err) {feedback(askForm,err.message,true);}
        finally {busy(askButton,false);}
      });
      loadDocuments();
      }
    }
    if(page==="articles") {
      const form=document.getElementById("article-form"),button=form.querySelector('[type="submit"]');
      const output=document.getElementById("article-output"),result=document.getElementById("article-result"),saveFeedback=document.getElementById("article-save-feedback");
      let currentArticle=null;
      function articleTitle(markdown){return (markdown.match(/^#\s+(.+)$/m)||[])[1]?.trim()||"Untitled article";}
      function renderMarkdown(markdown){output.replaceChildren();let paragraph=[];function flush(){if(!paragraph.length)return;const p=document.createElement("p");p.textContent=paragraph.join(" ");output.append(p);paragraph=[];}markdown.split(/\r?\n/).forEach(line=>{const heading=line.match(/^(#{1,3})\s+(.+)$/);if(heading){flush();const h=document.createElement(heading[1].length===1?"h1":"h2");h.textContent=heading[2];output.append(h);return;}if(/^\s*[-*]\s+/.test(line)){flush();let list=output.lastElementChild;if(!list||list.tagName!=="UL"){list=document.createElement("ul");output.append(list);}const li=document.createElement("li");li.textContent=line.replace(/^\s*[-*]\s+/,"");list.append(li);return;}if(!line.trim()){flush();return;}paragraph.push(line.trim());});flush();}
      function showArticle(item){currentArticle=item;renderMarkdown(item.article);document.getElementById("article-heading").textContent=articleTitle(item.article);document.getElementById("article-details").textContent=[item.language,item.style,item.length?item.length.charAt(0).toUpperCase()+item.length.slice(1)+" draft":null,item.audience?"For "+item.audience:null,item.created_at?new Date(item.created_at).toLocaleString():null].filter(Boolean).join(" · ");result.hidden=false;}
      async function renderSaved(){const list=document.getElementById("saved-article-list");list.replaceChildren();try{const data=await send("/api/articles");const items=data.articles||[];document.getElementById("saved-article-count").textContent=`${items.length} ${items.length===1?"article":"articles"}`;if(!items.length){const empty=document.createElement("p");empty.className="history-empty";empty.textContent="Generated articles will appear here.";list.append(empty);saveFeedback.hidden=true;return;}items.forEach(item=>{const row=document.createElement("div");row.className="saved-article-row";const open=document.createElement("button");open.type="button";open.className="saved-article-open";open.textContent=item.title||item.topic||"Untitled article";open.addEventListener("click",async()=>{try{const article=await send("/api/articles/"+encodeURIComponent(item.id));showArticle({...article,article:article.content});document.getElementById("topic").value=article.topic;document.getElementById("audience").value=article.audience;document.getElementById("language").value=article.language;document.getElementById("style").value=article.style;document.getElementById("length").value=article.length;toast("Article opened from history");}catch(err){saveFeedback.textContent="Could not open article: "+err.message;saveFeedback.hidden=false;}});const meta=document.createElement("span");meta.className="saved-article-meta";meta.textContent=`${item.language} · ${new Date(item.created_at).toLocaleDateString()}`;const remove=document.createElement("button");remove.type="button";remove.className="saved-article-remove";remove.textContent="×";remove.title="Delete article from history";remove.setAttribute("aria-label","Delete "+(item.title||item.topic||"article"));remove.addEventListener("click",async()=>{try{await send("/api/articles/"+encodeURIComponent(item.id),{method:"DELETE"});await renderSaved();toast("Article deleted from history");}catch(err){saveFeedback.textContent="Could not delete article: "+err.message;saveFeedback.hidden=false;}});row.append(open,meta,remove);list.append(row);});saveFeedback.hidden=true;}catch(err){document.getElementById("saved-article-count").textContent="Unavailable";const note=document.createElement("p");note.className="history-empty";note.textContent="Could not load article history: "+err.message;list.append(note);}}
      function downloadArticle(extension){if(!currentArticle)return;const markdown=currentArticle.article;const text=extension==="txt"?markdown.replace(/^#{1,6}\s+/gm,"").replace(/\*\*(.*?)\*\*/g,"$1").replace(/\*(.*?)\*/g,"$1").replace(/\[(.*?)\]\([^)]*\)/g,"$1"):markdown;const base=articleTitle(markdown).replace(/[<>:"/\\|?*\x00-\x1f]/g,"").trim().replace(/\s+/g,"-").slice(0,80)||"omniai-article";const url=URL.createObjectURL(new Blob([text],{type:extension==="md"?"text/markdown;charset=utf-8":"text/plain;charset=utf-8"}));const link=document.createElement("a");link.href=url;link.download=`${base}.${extension}`;document.body.append(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000);toast(`Downloaded ${extension.toUpperCase()} article`);}
      form.addEventListener("submit",async e=>{
        e.preventDefault();feedback(form,"",false);saveFeedback.hidden=true;result.hidden=true;button.disabled=true;button.classList.add("is-loading");button.querySelector(".generate-label").textContent="Generating locally...";
        try {
          const data=await send("/api/articles/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({topic:document.getElementById("topic").value,audience:document.getElementById("audience").value,language:document.getElementById("language").value,style:document.getElementById("style").value,length:document.getElementById("length").value})});
          currentArticle={...data,article:data.article,topic:document.getElementById("topic").value.trim()};showArticle(currentArticle);await renderSaved();toast(`${data.language} article generated and saved to SQLite history`);
        } catch(err) { feedback(form,err.message,true); }
        finally { button.disabled=false;button.classList.remove("is-loading");button.querySelector(".generate-label").textContent="Generate article"; }
      });
      document.getElementById("copy-article").addEventListener("click",async e=>{if(!currentArticle)return;const copyButton=e.currentTarget;try{await navigator.clipboard.writeText(currentArticle.article);copyButton.textContent="Copied";toast("Article copied");window.setTimeout(()=>copyButton.textContent="Copy",1600);}catch(_){toast("Clipboard access is unavailable in this browser");}});
      const savedStatus=document.getElementById("save-article");savedStatus.textContent="Auto-saved";savedStatus.disabled=true;
      document.getElementById("download-txt").addEventListener("click",()=>downloadArticle("txt"));
      document.getElementById("download-md").addEventListener("click",()=>downloadArticle("md"));
      document.querySelector(".saved-articles-panel .kicker").textContent="SAVED IN SQLITE";document.querySelector(".saved-articles-panel h2").textContent="Article history";document.querySelector(".saved-articles-panel .saved-article-list").setAttribute("aria-live","polite");renderSaved();
    }
    if(page==="audio") {
      const form=document.getElementById("audio-form"),file=document.getElementById("audio-file"),button=form.querySelector('[type="submit"]');
      const processing=document.getElementById("audio-processing"),language=document.getElementById("language");
      file.addEventListener("change",()=>{const selected=file.files[0];document.getElementById("audio-name").textContent=selected?`${selected.name} · ${(selected.size/1024/1024).toFixed(1)} MB`:"No file selected";});
      form.addEventListener("submit",async e=>{
        e.preventDefault();if(!file.files[0]){feedback(form,"Choose an audio file to transcribe.",true);return;}const fd=new FormData();fd.append("file",file.files[0]);fd.append("language",language.value);
        busy(button,true,"Transcribing...");feedback(form,"",false);document.getElementById("audio-result").hidden=true;processing.hidden=false;
        try {
          const data=await send("/api/audio/transcribe",{method:"POST",body:fd});
          document.getElementById("transcript").textContent=data.text||"No speech was detected.";
          const minutes=Math.floor(data.duration_seconds/60),seconds=Math.round(data.duration_seconds%60);document.getElementById("audio-meta").textContent=`${data.language_name||data.language||"Language not detected"} · ${minutes}:${String(seconds).padStart(2,"0")} · ${data.model||"Local Whisper"}`;
          document.getElementById("audio-result").hidden=false;toast("Transcription complete");
        } catch(err) { feedback(form,err.message,true); }
        finally { processing.hidden=true;busy(button,false); }
      });
      document.getElementById("copy-transcript").addEventListener("click",e=>copyText("transcript",e.currentTarget));
      document.getElementById("download-transcript").addEventListener("click",()=>{const text=document.getElementById("transcript").textContent;if(!text.trim()){toast("There is no transcript to download");return;}const original=file.files[0]?.name||"omniai-transcript";const base=original.replace(/\.[^.]+$/,"").replace(/[<>:"/\\|?*\x00-\x1f]/g,"").trim()||"omniai-transcript";const url=URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));const link=document.createElement("a");link.href=url;link.download=`${base}-transcript.txt`;document.body.append(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000);toast("Transcript downloaded");});
    }
  }
  const menu=document.querySelector(".menu-toggle"),sidebar=document.getElementById("sidebar");
  if(menu&&sidebar)menu.addEventListener("click",()=>{const open=sidebar.classList.toggle("open");menu.setAttribute("aria-expanded",String(open));});
  document.addEventListener("click",e=>{if(sidebar?.classList.contains("open")&&!sidebar.contains(e.target)&&menu&&!menu.contains(e.target)){sidebar.classList.remove("open");menu.setAttribute("aria-expanded","false");}});
})();
