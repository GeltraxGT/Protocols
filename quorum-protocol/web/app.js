"use strict";
const POLICIES = {
  "single": {k:1,n:1,title:"Single key — 1-of-1",sub:"One member holds the whole authority.",explain:"Single = 1 steal compromises. There is no quorum: the one share is the whole secret, so theft, loss, or coercion of that one member decides everything."},
  "2-of-3": {k:2,n:3,title:"2-of-3 quorum",sub:"Any 2 of 3 members must approve.",explain:"One stolen or coerced share is not enough (1 < 2), and one member can be offline while the other two still act."},
  "3-of-5": {k:3,n:5,title:"3-of-5 quorum",sub:"Any 3 of 5 members must approve.",explain:"An attacker needs 3 shares. The group tolerates 2 offline members; at 3 offline, availability falls off a cliff."},
  "4-of-7": {k:4,n:7,title:"4-of-7 quorum",sub:"Any 4 of 7 members must approve.",explain:"An attacker needs 4 shares and 3 members may be offline — at the cost of gathering 4 approvals every time."}
};
const NAMES = ["Ada","Ben","Cleo","Dev","Esme","Finn","Gia"];
let policyKey = "3-of-5", members = [], proposalNo = 1, executed = false, assembleNext = true;
const $ = id => document.getElementById(id);

function freshMembers(n){return Array.from({length:n},(_,i)=>({name:NAMES[i],approved:false,offline:false,stolen:false,coerced:false}));}
function policy(){return POLICIES[policyKey];}
function honest(){return members.filter(m=>m.approved&&!m.coerced).length;}
function attackerShares(){return members.filter(m=>m.stolen||m.coerced).length;}
function available(){return members.filter(m=>!m.offline).length;}
function canExecute(){return !executed && honest()>=policy().k;}
function compromised(){return attackerShares()>=policy().k;}

function log(msg){const li=document.createElement("li");li.textContent=msg;$("log").prepend(li);}
function stateWord(m){
  if(m.coerced) return "⚠ COERCED — approval forced for attacker";
  if(m.offline) return "✕ Offline / share lost";
  if(m.approved&&m.stolen) return "✓ Approved · ! share also stolen";
  if(m.approved) return "✓ Approved";
  if(m.stolen) return "! Share stolen — attacker has a copy";
  return "Available — not yet approved";
}
function blockedReason(){
  const {k}=policy();
  if(executed) return "Not blocked — proposal already executed.";
  if(compromised()) return "Compromised: attacker holds "+attackerShares()+" of "+k+" shares needed — they can act without honest approval.";
  if(honest()>=k) return "Not blocked — quorum reached, execute is unlocked.";
  if(available()<k) return "Availability cliff: only "+available()+" member(s) available, fewer than k="+k+" — nobody can reach quorum.";
  const left=k-honest(), reachable=members.filter(m=>!m.offline&&!m.approved&&!m.coerced).length;
  if(honest()+reachable<k) return "Unreachable: even if every remaining available member approves, honest approvals ("+(honest()+reachable)+") stay below k="+k+".";
  return "Needs "+left+" more honest approval"+(left===1?"":"s")+" ("+honest()+" of "+k+").";
}

function render(){
  const {k,n,title,sub,explain}=policy();
  $("policy-title").textContent=title;
  $("policy-sub").textContent=sub;
  $("policy-explain").textContent=explain;
  // members in a circle
  const box=$("members"); box.innerHTML="";
  members.forEach((m,i)=>{
    const angle=-Math.PI/2 + i*2*Math.PI/n;
    const btn=document.createElement("button");
    btn.type="button"; btn.className="member"+(assembleNext?" assemble":"")+(m.approved&&!m.coerced?" approved":"")+(m.offline?" offline":"")+(m.stolen?" stolen":"")+(m.coerced?" coerced":"");
    btn.style.left=(50+39*Math.cos(angle))+"%";
    btn.style.top=(50+39*Math.sin(angle))+"%";
    btn.style.animationDelay=(i*70)+"ms";
    btn.disabled=m.offline||m.coerced||executed;
    btn.setAttribute("aria-label",m.name+": "+stateWord(m)+(btn.disabled?"":m.approved?". Press to withdraw approval.":". Press to approve."));
    btn.innerHTML='<span class="avatar" aria-hidden="true">'+m.name[0]+'</span><span class="name">'+m.name+'</span><span class="state">'+stateWord(m)+'</span>';
    btn.addEventListener("click",()=>toggleApprove(i));
    box.appendChild(btn);
  });
  // rings: circumference 2*pi*86 = 540.4
  $("ring-fill").style.strokeDashoffset=String(540.4*(1-Math.min(honest(),k)/k));
  $("ring-attacker").classList.toggle("on",attackerShares()>0);
  $("ring-attacker").style.strokeDasharray=(Math.min(attackerShares(),k)/k*464.96)+" 464.96";
  // proposal + verdict
  document.querySelector(".proposal-kicker").textContent="Proposal #"+proposalNo;
  $("proposal-state").textContent=executed?"Executed ✓ — quorum was reached":compromised()?"Compromised ⚠ — attacker reached k shares":"Pending — "+honest()+" of "+k+" honest approvals";
  const ex=$("execute");
  ex.disabled=!canExecute();
  ex.textContent=executed?"Executed ✓":canExecute()?"Execute — unlocked ("+honest()+" of "+k+")":"Execute — locked ("+honest()+" of "+k+")";
  const v=$("verdict");
  if(compromised()){v.textContent="COMPROMISED — attacker has "+attackerShares()+" of "+k+" shares";v.className="verdict bad";}
  else if(executed){v.textContent="EXECUTED — quorum approved";v.className="verdict ok";}
  else if(canExecute()){v.textContent="QUORUM REACHED — execute unlocked";v.className="verdict ok";}
  else{v.textContent="BLOCKED — needs "+(k-honest())+" more honest approval"+(k-honest()===1?"":"s");v.className="verdict";}
  // counters in words
  $("c-approvals").textContent=honest()+" of "+k+" needed";
  $("c-attacker").textContent=attackerShares()+" of "+k+" needed to compromise";
  $("c-available").textContent=available()+" of "+n+" not offline";
  $("c-execute").textContent=executed?"Already executed":canExecute()?"Yes — quorum reached":"No";
  $("c-compromised").textContent=compromised()?"Yes — attacker reached k":"No";
  $("c-blocked").textContent=blockedReason();
  assembleNext=false;
  // control availability
  $("approve-next").disabled=executed||!members.some(m=>!m.offline&&!m.approved&&!m.coerced);
  $("steal").disabled=members.every(m=>m.stolen||m.coerced);
  $("offline").disabled=!members.some(m=>!m.offline&&!m.approved);
  $("coerce").disabled=executed||!members.some(m=>!m.offline&&!m.approved&&!m.coerced);
}

function toggleApprove(i){
  const m=members[i]; if(m.offline||m.coerced||executed) return;
  m.approved=!m.approved;
  log(m.approved?m.name+" approved honestly ("+honest()+" of "+policy().k+").":m.name+" withdrew their approval ("+honest()+" of "+policy().k+").");
  render();
}
function resetAll(keepPolicyMsg){
  members=freshMembers(policy().n); executed=false; assembleNext=true;
  if(!keepPolicyMsg) log("Reset: all members available, no shares stolen, approvals cleared.");
  render();
}

$("policy").addEventListener("change",e=>{
  policyKey=e.target.value; proposalNo=1; resetAll(true);
  log("Policy set to "+policy().title+". "+(policyKey==="single"?"One steal now compromises everything.":"Attacker needs "+policy().k+" shares; execute needs "+policy().k+" honest approvals."));
  render();
});
$("approve-next").addEventListener("click",()=>{
  const i=members.findIndex(m=>!m.offline&&!m.approved&&!m.coerced);
  if(i>=0) toggleApprove(i);
});
$("steal").addEventListener("click",()=>{
  const m=members.find(m=>!m.stolen&&!m.coerced);
  if(!m) return;
  m.stolen=true;
  log("Attacker stole "+m.name+"'s share ("+attackerShares()+" of "+policy().k+" needed)."+(compromised()?" COMPROMISED — attacker can act alone.":" Not enough on its own."));
  render();
});
$("offline").addEventListener("click",()=>{
  const m=members.find(m=>!m.offline&&!m.approved);
  if(!m) return;
  m.offline=true;
  log(m.name+" went offline / lost their share. "+available()+" of "+policy().n+" members available."+(available()<policy().k?" Availability cliff: fewer than k remain.":""));
  render();
});
$("coerce").addEventListener("click",()=>{
  const m=members.find(m=>!m.offline&&!m.approved&&!m.coerced);
  if(!m) return;
  m.coerced=true; m.approved=true;
  log(m.name+" was coerced: their approval is forced for the attacker ("+attackerShares()+" attacker share(s) of "+policy().k+" needed)."+(compromised()?" COMPROMISED.":""));
  render();
});
$("new-proposal").addEventListener("click",()=>{
  proposalNo++; executed=false;
  members.forEach(m=>{m.approved=false;m.coerced=false;});
  log("New proposal #"+proposalNo+": approvals and coercion cleared; stolen shares and offline members carry over.");
  render();
});
$("reset").addEventListener("click",()=>{proposalNo=1;resetAll(false);});
$("execute").addEventListener("click",()=>{
  if(!canExecute()) return;
  executed=true;
  log("Executed with "+honest()+" honest approvals (k="+policy().k+"). No single member could have done this alone"+(policy().k>1?".":" — under single, one member was the whole authority."));
  render();
});

members=freshMembers(policy().n);
log("3-of-5 quorum ready. Approve 3 members to unlock execute — or try stealing shares first.");
render();
requestAnimationFrame(()=>$("loading").classList.add("done"));
