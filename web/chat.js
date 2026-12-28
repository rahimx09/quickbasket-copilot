const $ = id => document.getElementById(id);
let token, chatId;
async function api(path, body) {
  const headers = {"Content-Type":"application/json"};
  if(token) headers.Authorization = "Bearer " + token;
  const res = await fetch(path, {headers, method:body?"POST":"GET",body:JSON.stringify(body)});
  const data = await res.json();
  if(!res.ok) {
    if(res.status===401 && token) clearSession();
    throw new Error(typeof data.detail==="string"?data.detail:"Please try again.");
  }
  return data;
}
function showError(e) { $("error").textContent=e.message; }
function bubble(text, mine=false, parent="history") {
  const el=document.createElement("article");
  el.textContent=text;
  if(mine) el.className="mine";
  $(parent).append(el);
  return el;
}
function newChat() {
  chatId=crypto.randomUUID();
  $("history").replaceChildren();
  $("message").value="";
  $("cases").hidden=true;
  $("chat").hidden=false;
  $("tickets").textContent="My tickets";
  bubble("Hi! How can I help with your QuickBasket order today?");
}
function clearSession() {
  token=null;
  $("signin").reset();
  $("cases").replaceChildren();
  $("name").textContent="";
  $("desk").hidden=$("logout").hidden=true;
  $("welcome").hidden=false;
  newChat();
}
$("signin").onsubmit=async e=>{
  e.preventDefault();
  $("error").textContent="";
  e.submitter.disabled=true;
  try {
    const user=await api("/api/login",{customer_id:$("cid").value.trim().toUpperCase(), last4:$("digits").value});
    token=user.token;
    $("digits").value="";
    $("name").textContent=user.name;
    $("welcome").hidden=true;
    $("desk").hidden=$("logout").hidden=false;
    newChat();
  } catch(e) {showError(e)} finally { $("signin").querySelector("button").disabled=false; }
};
async function send(message) {
  if(!message.trim() || !$("typing").hidden) return;
  const id=chatId;
  $("error").textContent="";
  $("message").value="";
  bubble(message,true).scrollIntoView({block:"nearest"});
  $("typing").hidden=false;
  const controls=document.querySelectorAll("#desk button");
  controls.forEach(b=>b.disabled=true);
  try {
    const r=await api("/api/chat",{message,chat_id:id});
    if(id!==chatId) return;
    const el=bubble(r.reply);
    for(const source of new Set(r.sources)){
      const line=document.createElement("small");
      line.textContent="From: "+source;
      el.append(line);
    }
    if(r.ticket) el.append(document.createElement("hr"),r.ticket.ticket_id+" · "+r.ticket.status);
    $("history").scrollTop=$("history").scrollHeight;
  } catch(e) {showError(e)} finally {
    controls.forEach(b=>b.disabled=false);
    $("typing").hidden=true;
  }
}
$("compose").onsubmit=e=>{e.preventDefault();send($("message").value)};
$("human").onclick=()=>send("Talk to a person");
$("orders").onclick=()=>send("Show my orders");
$("reset").onclick=newChat;
$("tickets").onclick=async()=>{
  const show=$("cases").hidden;
  $("chat").hidden=show;
  $("cases").hidden=!show;
  $("tickets").textContent=show?"Back to chat":"My tickets";
  if(!show) return;
  $("cases").replaceChildren();
  const session=token;
  try {
    const data=await api("/api/tickets");
    if(session!==token) return;
    if(!data.tickets.length) bubble("No tickets yet.",false,"cases");
    for(const t of data.tickets) bubble([t.ticket_id+" · "+t.status,t.summary,t.staff_reply].filter(Boolean).join("\n"),false,"cases");
  } catch(e) {showError(e)}
};
$("logout").onclick=async()=>{
  try { await api("/api/logout",{}); } catch(e) {showError(e)} finally {clearSession()}
};
