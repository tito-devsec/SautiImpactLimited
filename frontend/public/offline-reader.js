import {refreshPack,loadPack,loadLessonMedia,registerOffline} from "./offline-client.js";
import {PINNED_PUBLIC_KEY} from "./offline-config.js";
const $=id=>document.getElementById(id);
const target=()=>({locale:$("locale").value,audience:$("audience").value,topic:null});
const status=$("status"), root=$("cards");
const urls=new Set();
function clear(){for(const url of urls)URL.revokeObjectURL(url);urls.clear();root.replaceChildren();}
function objectURL(blob){const url=URL.createObjectURL(blob);urls.add(url);return url;}
function render(pack,scope){
  clear();
  for(const card of pack?.cards??[]){
    const article=document.createElement("article"),h=document.createElement("h2"),p=document.createElement("p"),source=document.createElement("p");
    h.textContent=card.title;p.textContent=card.body;source.textContent=card.source+(card.section?" · "+card.section:"");
    article.append(h,p,source);root.append(article);
    for(const asset of card.media??[]){
      if(asset.format==="captions")continue;
      const button=document.createElement("button");
      button.textContent=({audio:"Sikiliza / Listen",sign_tz:"Lugha ya alama / Sign language",icon:"Picha / Image",transcript:"Maandishi / Transcript"})[asset.format]??"Media";
      button.addEventListener("click",async()=>{
        button.disabled=true;
        try {
          const blob=await loadLessonMedia(PINNED_PUBLIC_KEY,scope,asset.path);
          if(asset.format==="transcript"){const text=document.createElement("p");text.textContent=await blob.text();article.append(text);}
          else if(asset.format==="icon"){const img=document.createElement("img");img.alt=card.title;img.src=objectURL(blob);img.style.maxWidth="100%";article.append(img);}
          else {
            const player=document.createElement(asset.format==="audio"?"audio":"video");
            player.controls=true;player.src=objectURL(blob);
            if(asset.format==="sign_tz"){const captions=card.media.find(x=>x.format==="captions");if(captions){try{const b=await loadLessonMedia(PINNED_PUBLIC_KEY,scope,captions.path);const track=document.createElement("track");track.kind="captions";track.srclang=scope.locale;track.label=scope.locale;track.src=objectURL(b);track.default=true;player.append(track);}catch{/* caption not available offline */}}}
            article.append(player);
          }
        }catch{status.textContent="Media haipatikani / Media unavailable";button.disabled=false;}
      });
      article.append(button);
    }
  }
  status.textContent=pack? "Masomo yaliyothibitishwa / Verified lessons" : "Hakuna masomo halali yaliyohifadhiwa / No valid saved lessons";
}
async function run(fn){clear();status.textContent="Inasubiri / Loading";const scope=target();try{render(await fn(scope),scope);}catch{status.textContent="Masomo hayapatikani / Lessons unavailable";}}
$("refresh").addEventListener("click",()=>run(scope=>refreshPack(PINNED_PUBLIC_KEY,scope)));
$("read").addEventListener("click",()=>run(scope=>loadPack(PINNED_PUBLIC_KEY,scope)));
registerOffline().catch(()=>{});
