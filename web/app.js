"use strict";
const $ = (id) => document.getElementById(id);
const all = (q) => Array.from(document.querySelectorAll(q));
const names = {priority:"Öncelikli",review:"Uzman kontrolü",sample:"Örneklem",outside:"Kapsam dışı"};
const codes = {dispute:"İşlem itirazı",delay_advice:"Bekleme önerisi",stop_closure:"Olumsuz talep",lost:"Kart kaybı",block_claim:"Bloke beyanı",untrusted_instruction:"Sözlü talimat",card_query:"Kart sorusu",unclear_scope:"Belirsiz kapsam"};
const number = (value,places=0) => value.toLocaleString("tr-TR",{maximumFractionDigits:places});
const percent = (ratio) => "%"+number(ratio*100,2);
function clock(ms) {
  return [Math.floor(ms/60000),Math.floor(ms/1000)%60].map(n=>String(n).padStart(2,"0")).join(":");
}
function el(type,cls,text){
  const n=document.createElement(type);
  if(cls)n.className=cls;
  if(text!==undefined)n.textContent=text;
  return n;
}
function line(left,right) {
  const div=el("div","spread");
  div.append(el("span","",left),el("b","",right));
  return div;
}
function bar(ratio) {
  const n=el("div","bar");
  const fill=el("div");
  fill.style.width=(ratio*100)+"%";
  n.append(fill);
  return n;
}
let player=null, utterance=null;
function stop() {
  if(player){player.onended=null;player.pause();player=null;}
  if(utterance){utterance.onend=null;window.speechSynthesis.cancel();utterance=null;}
  $("stop").hidden=true;
}
$("stop").onclick=()=>{stop();$("player").textContent="Oynatma durduruldu."};
function choose(index) {
  stop();
  const item=QA_DATA.examples[index];
  const r=item.result;
  all("#queue button").forEach((btn,i)=>btn.setAttribute("aria-pressed",i===index));
  $("caseNo").textContent="QA–0"+(index+1)+"   /   "+item.category;
  $("caseTitle").textContent=item.title;
  $("route").className="badge "+r.route;
  $("route").textContent=names[r.route];
  $("reason").textContent=r.checks.length?"DEMO-CARD-01 · CRM teyidi yok":"İnceleme notu";
  $("note").textContent=item.note;
  $("duration").textContent=number(r.duration_ms/1000,1)+" sn";
  $("mid").textContent=clock(r.duration_ms/2);
  $("end").textContent=clock(r.duration_ms);
  $("counts").textContent=r.evidence.length+" bulgu · "+number(r.timing.overlap_ms/1000,1)+" sn örtüşme";
  $("turns").replaceChildren();
  $("lanes").replaceChildren();
  $("player").textContent="Bir replik seçin. İşaretli cümleler sentetik sesle okunur.";
  item.turns.forEach((turn,i)=>{
    const role=turn.role==="agent"?"Temsilci":"Müşteri";
    const row=el("button","row "+turn.role);
    const cue=el("button","segment "+turn.role);
    cue.style.width=(100*(turn.end_ms-turn.start_ms)/r.duration_ms)+"%";
    cue.style.left=(100*turn.start_ms/r.duration_ms)+"%";
    cue.setAttribute("aria-label",role+" "+clock(turn.start_ms));
    const body=el("span","",turn.text);
    const label=turn.codes.map(c=>codes[c]||c).join(" · ");
    if(label)body.append(el("small","",label));
    row.append(el("time","",clock(turn.start_ms)),el("b","",role),body,el("i","",label?"▶":"–"));
    row.onclick=cue.onclick=()=>{
      stop();
      ["#turns button","#lanes button"].forEach(q=>all(q).forEach((btn,j)=>btn.setAttribute("aria-pressed",i===j)));
      const detail=number(turn.start_ms/1000,2)+"–"+number(turn.end_ms/1000,2)+" sn · "+role+" · ";
      const done=()=>{ $("stop").hidden=true;$("player").textContent=detail+"Dinlendi."; };
      const failed=()=>{$("stop").hidden=true;$("player").textContent=detail+"Yerel Türkçe ses bulunamadı. Metin seçildi.";};
      if(!label){$("player").textContent=detail+"Bu replik bulgu üretmedi. Ses saklanmadı.";return;}
      $("player").textContent=detail+"Sentetik örnek oynatılıyor.";
      $("stop").hidden=false;
      if(turn.audio){
        player=new Audio("data:audio/wav;base64,"+turn.audio);
        player.onended=done;
        player.play().catch(failed);
      }else{
        const voice=window.speechSynthesis?.getVoices().find(v=>v.localService && /^tr(-|_)/i.test(v.lang));
        if(!voice){failed();return;}
        utterance=new SpeechSynthesisUtterance(turn.text);
        utterance.voice=voice;utterance.lang="tr-TR";utterance.onend=done;utterance.onerror=failed;
        window.speechSynthesis.speak(utterance);
      }
    };
    $("lanes").append(cue);
    $("turns").append(row);
  });
}
QA_DATA.examples.forEach((example,i)=>{
  const btn=el("button");
  const label=el("div","spread");
  label.append(el("b","",example.title),el("span","dots "+example.result.route));
  btn.append(label,el("small","","QA–0"+(i+1)+"  ·  "+names[example.result.route]));
  btn.onclick=()=>choose(i);
  $("queue").append(btn);
});
function lab(key){
  all("#conditions button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.c===key));
  $("models").replaceChildren();
  QA_DATA.models.forEach(m=>{
    const t=m.conditions[key];
    const card=el("div","model");
    card.append(el("h2","","Whisper "+m.model),el("strong","metric",t.target_exact+" / "+t.clips),
      el("span","","Hedef ifade eşleşmesi"),bar(t.target_exact/t.clips),line("Kelime hata oranı",percent(t.wer)),
      line("RTF",number(t.rtf,3)),line("p95 işlem süresi",number(t.p95_s,2)+" sn"));
    $("models").append(card);
  });
  $("decision").textContent={
    clean:"Small daha az kelime hatası yaptı. Base seçilen hedef ifadelerden birini daha yakaladı. Genel hata oranı, kritik ifadelerin korunduğunu tek başına göstermez.",
    phone:"Small 5 ek hedef ifade yakaladı ve ses süresinin yaklaşık 1,46 katı hesap zamanı kullandı. Toplu incelemede bu farkı kapasite planına ekleyin.",
    phone_noise:"İki model de gürültüde zorlandı. Denenen filtre hata oranını artırdı. Bu geliştirme setindeki 12 gürültülü kaydın tamamı ön kontrolde incelemeye ayrıldı."
  }[key];
}
function study(){
  const minutes=Number($("budget").value);
  const st=QA_DATA.pilot.find(d=>d.budget_seconds===minutes*60);
  $("budgetLabel").textContent=minutes+" dk";
  $("study").replaceChildren();
  for(const [name,arm] of [["Mevcut sıra",st.baseline],["Önerilen sıra",st.assisted]]){
    const div=el("div","studyRow");
    div.append(line(name,arm.critical_reached+" / "+st.critical+" kritik"),bar(arm.recall),el("small","",arm.reviewed+" çağrı incelendi · "+arm.noncritical_reviewed+" tanesi kritik değildi."));
    $("study").append(div);
  }
}
function economics(){
  const fields=["volume","cost","before","after"].map($);
  if(fields.some(el=>!el.value||!el.validity.valid)){$("breakEven").textContent="Girdileri kontrol edin";$("hours").textContent="";return;}
  const [count,cost,before,after]=fields.map(f=>Number(f.value));
  const hours=count*(before-after)/60;
  $("breakEven").textContent=number(Math.max(0,hours*cost),2)+" TL";
  $("hours").textContent=hours>=0?number(hours,1)+" saat kapasite açılır.":number(-hours,1)+" saat ek süre gerektirir.";
}
all("nav button").forEach(btn=>btn.onclick=()=>{
  stop();
  all("nav button").forEach(other=>other.setAttribute("aria-pressed",btn===other));
  all("main>section").forEach(page=>page.hidden=page.id!==btn.dataset.page);
  if(btn.dataset.page==="calls")$("player").textContent="İşaretli replikleri seçerek dinleyin.";
});
all("#conditions button").forEach(btn=>btn.onclick=()=>lab(btn.dataset.c));
$("budget").oninput=study;
all(".inputgrid input").forEach(input=>input.oninput=economics);
window.speechSynthesis?.getVoices();
choose(0);lab("phone");study();economics();
