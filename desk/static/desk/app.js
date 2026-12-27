const get = id => document.getElementById(id);
const theme = get("theme");
const system = matchMedia("(prefers-color-scheme:dark)");
theme.value = localStorage.getItem("resolve-theme") || "system";
function applyTheme() {
  document.documentElement.classList.toggle("dark",theme.value==="dark" || (theme.value==="system" && system.matches));
  window.dispatchEvent(new Event("themechange"));
}
theme.onchange = () => {localStorage.setItem("resolve-theme",theme.value);applyTheme()};
system.addEventListener("change",applyTheme);
window.addEventListener("storage",event => {if(event.key==="resolve-theme"){theme.value=event.newValue||"system";applyTheme()}});
get("mobile").onclick = e => e.currentTarget.setAttribute("aria-expanded", get("nav").classList.toggle("open"));
document.querySelectorAll('input[type="password"]').forEach(input => {
  const button=document.createElement("button");
  button.type="button";button.className="secondary";button.textContent="Show password";
  button.onclick=()=>{input.type=input.type==="password"?"text":"password";button.textContent=input.type==="text"?"Hide password":"Show password"};
  input.after(button);
});
const machine=document.querySelector(".machine");
if(machine && !matchMedia("(prefers-reduced-motion:reduce)").matches){
  machine.onpointermove=e=>{const b=machine.getBoundingClientRect();machine.style.setProperty("--ry",((e.clientX-b.left)/b.width*16-8)+"deg");machine.style.setProperty("--rx",((e.clientY-b.top)/b.height*-12+6)+"deg")};
  machine.onpointerleave=()=>{machine.style.removeProperty("--ry");machine.style.removeProperty("--rx")};
}
const lab=get("lab");
if(lab){
  let response=null, generation=0;
  const output=get("result"), description=lab.elements.description;
  function count(){get("count").textContent=description.value.length+" / 4000"}
  function show(){
    output.replaceChildren(); get("copy").hidden=!response;
    if(!response){output.textContent="Your analysis will appear here.";return}
    if(get("mode").value==="JSON Output"){
      const pre=document.createElement("pre");pre.textContent=JSON.stringify(response,null,2);output.append(pre);return;
    }
    const dl=document.createElement("dl");
    for(const [key,label] of Object.entries({category:"Category",sentiment:"Sentiment",score:"VADER score",priority:"Priority",keywords:"Keywords",department:"Department",similarity:"Duplicate similarity",duration_ms:"Processing time"})){
      const term=document.createElement("dt"),value=document.createElement("dd");term.textContent=label;
      value.textContent=key==="keywords"?response[key].join(", "):String(response[key])+(key==="similarity"?"%":key==="duration_ms"?" ms":"");
      dl.append(term,value);
    }
    output.append(dl);
  }
  description.oninput=count;get("example").onchange=e=>{description.value=e.target.value;count()};
  lab.onreset=()=>{generation++;response=null;output.parentElement.classList.remove("busy");show();requestAnimationFrame(count)};
  get("mode").onchange=show;
  get("copy").onclick=async()=>{try{await navigator.clipboard.writeText(JSON.stringify(response,null,2));get("copy").textContent="Copied"}catch{get("mode").value="JSON Output";show();get("copy").textContent="Select JSON to copy"}};
  lab.onsubmit=async e=>{
    e.preventDefault();const current=++generation;response=null;get("copy").hidden=true;get("copy").textContent="Copy JSON";output.textContent="Analyzing complaint…";output.parentElement.classList.add("busy");
    try{const res=await fetch(lab.action,{method:"POST",body:new FormData(lab)});const payload=await res.json();if(current!==generation)return;if(!res.ok)throw Error(payload.error||"Analysis failed.");response=payload;show()}
    catch(err){if(current===generation)output.textContent=err.message}
    finally{if(current===generation)output.parentElement.classList.remove("busy")}
  };
}
if(get("layout"))get("layout").onclick=e=>{const list=get("table-view").hidden;get("records").hidden=list;get("table-view").hidden=!list;e.target.textContent=list?"Grid view":"Table view"};
const panel=get("panel");
if(panel){
  document.querySelectorAll(".record-link").forEach(link=>link.onclick=e=>{if(e.ctrlKey||e.metaKey)return;e.preventDefault();panel.querySelector("iframe").src=link.href;panel.showModal()});
  get("dismiss").onclick=()=>panel.close();panel.onclose=()=>location.reload();
}


if (!matchMedia("(prefers-reduced-motion:reduce)").matches && "IntersectionObserver" in window) {
  const reveal = new IntersectionObserver(entries => entries.forEach(({target,isIntersecting}) => {
    if (!isIntersecting) return;
    target.animate([{opacity:.5,transform:"translateY(6px)"},{opacity:1,transform:"none"}],{duration:280});
    reveal.unobserve(target);
  }));
  document.querySelectorAll(".hero ~ section,.metrics b").forEach(el => reveal.observe(el));
}
