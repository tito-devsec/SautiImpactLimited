import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import type { components } from "./api";
import "./events.css";

type S = components["schemas"];
type Event = S["AccessibleEvent"];
type EventData = S["EventInput"];
type Context = S["Context"];
type Choice = S["SchoolChoice"];
type RSVP = S["MyRSVP"];
type Notice = S["EventNotice"];
type Learner = S["Learner"];
type Enrollment = S["LearnerEnrollment"];
type Roster = S["RosterRow"];
type Lang = "sw" | "en";
type T = (en:string, sw:string) => string;
type Api = <T>(path:string, method?:string, data?:unknown) => Promise<T>;
const BASE = "/api/v1";
const categories = [["visit","Visit","Ziara"],["training","Training","Mafunzo"],["club","Club","Klabu"],["sports","Sports","Michezo"],["health","Health","Afya"]] as const;
const features = [["sign_language_interpreter","Sign language interpreter","Mkalimani wa lugha ya alama"],["wheelchair_accessible","Wheelchair access","Njia ya kiti cha magurudumu"],["braille_materials","Braille materials","Nyenzo za nukta nundu"],["audio_description","Audio description","Maelezo ya sauti"],["accessible_toilet","Accessible toilet","Choo rafiki"],["transport","Transport","Usafiri"]] as const;
const supportOptions = [["interpreter","Interpreter","Mkalimani"],["mobility_assistance","Mobility assistance","Msaada wa kutembea"],["menstrual_kit","Menstrual kit","Vifaa vya hedhi"],["transport","Transport","Usafiri"],["trusted_female_teacher","Trusted female teacher","Mwalimu wa kike ninayemwamini"]] as const;
const langOf = (lang:Lang):T => (en,sw)=>lang==="en"?en:sw;
const label = (items:readonly (readonly [string,string,string])[], value:string, t:T) => {const item=items.find(i=>i[0]===value);return item?t(item[1],item[2]):value;};
const statusText=(v:string,t:T)=>label([["pending","Awaiting approval","Inasubiri idhini"],["approved","Approved","Imeidhinishwa"],["cancelled","Cancelled","Imefutwa"],["going","Attending","Nitahudhuria"],["unmarked","Not marked","Haijathibitishwa"],["present","Present","Amehudhuria"],["absent","Absent","Hakuhudhuria"]],v,t);
const dateText=(value:string,lang:Lang)=>new Intl.DateTimeFormat(lang==="sw"?"sw-TZ":"en-TZ",{dateStyle:"full",timeStyle:"short",timeZone:"Africa/Dar_es_Salaam"}).format(new Date(value));
const dateTimeInput=(value:string)=>new Intl.DateTimeFormat("sv-SE",{timeZone:"Africa/Dar_es_Salaam",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(new Date(value)).replace(" ","T");
class ApiFailure extends Error { constructor(readonly code:string,readonly status:number){super(code);} }
async function request<T>(path:string, token:string|null, method="GET", data?:unknown):Promise<T> {
  const response=await fetch(BASE+path,{method,cache:"no-store",headers:{...(token?{Authorization:"Bearer "+token}:{}),...(data===undefined?{}:{"Content-Type":"application/json"})},body:data===undefined?undefined:JSON.stringify(data)});
  if(!response.ok){const error=await response.json().catch(()=>({}));throw new ApiFailure(error.code||"request_failed",response.status);}
  return response.json();
}
function message(error:unknown,t:T){
  const code=error instanceof ApiFailure?error.code:"network";
  const messages:Record<string,[string,string]>={
    open_pad_request:["You already have an open pad request.","Tayari una ombi la pedi linalosubiri."],
    insufficient_stock:["Not enough pads in school stock.","Pedi zilizopo shuleni hazitoshi."],
    day_already_closed:["The inventory day is already closed. Ask the matron.","Daftari la stoo la leo limefungwa. Wasiliana na matron."],
    event_full:["This event is full.","Nafasi za tukio zimejaa."],
    event_closed:["This event is closed.","Tukio hili limefungwa."],
    event_unavailable:["This event is not available.","Tukio hili halipatikani."],
    session_expired:["Your session expired. Sign in again.","Muda wa kuingia umeisha. Ingia tena."],
    invalid_credentials:["Check your login details.","Hakiki taarifa za kuingia."],
    capacity_below_rsvps:["Capacity cannot be lower than existing RSVPs.","Nafasi zisipungue idadi ya waliosajiliwa."],
    attendance_not_open:["Attendance opens when the event starts.","Mahudhurio yanafunguliwa tukio likianza."],
    verified_focal_required:["A verified focal teacher is required.","Mwalimu mlezi aliyethibitishwa anahitajika."],
    organizer_required:["This organizer is not authorized for the school.","Mratibu huyu hana ruhusa ya shule hii."],
    invalid_consent_basis:["Check the required consent type.","Hakiki aina sahihi ya ridhaa."],
    network:["Connection failed. Check your internet and retry.","Muunganisho umeshindikana. Angalia intaneti ujaribu tena."],
  };
  return t(...(messages[code]||["The request could not be completed. Check your details or permissions and retry.","Ombi halikukamilika. Hakiki taarifa au ruhusa zako ujaribu tena."]));
}
function useData<T>(api:Api,path:string|null,refresh:number){
  const [data,setData]=useState<T|null>(null),[error,setError]=useState<unknown>(null),[loading,setLoading]=useState(true);
  useEffect(()=>{let active=true;setData(null);setError(null);if(!path){setLoading(false);return;}setLoading(true);api<T>(path).then(v=>{if(active)setData(v);}).catch(e=>{if(active)setError(e);}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[api,path,refresh]);
  return {data,error,loading};
}
function State({loading,error,t,onRetry,children}:{loading:boolean,error:unknown,t:T,onRetry:()=>void,children:ReactNode}){
  if(loading)return <p role="status" className="state">{t("Loading…","Inapakia…")}</p>;
  if(error)return <div role="alert" className="state error"><p>{message(error,t)}</p><button onClick={onRetry}>{t("Retry","Jaribu tena")}</button></div>;
  return <>{children}</>;
}
function Action({run,t,children,className=""}:{run:()=>Promise<unknown>,t:T,children:ReactNode,className?:string}){
  const [busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null);
  return <div className="action"><button className={className} disabled={busy} onClick={async()=>{setBusy(true);setError(null);try{await run();}catch(e){setError(e);}finally{setBusy(false);}}}>{busy?t("Working…","Inashughulika…"):children}</button>{error?<p role="alert" className="error">{message(error,t)}</p>:null}</div>;
}
function Login({t,onLogin}:{t:T,onLogin:(token:string,mode:"staff"|"portal")=>void}){
  const [mode,setMode]=useState<"staff"|"portal">("portal"),[error,setError]=useState<unknown>(null),[busy,setBusy]=useState(false);
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();setBusy(true);setError(null);const fields=new FormData(e.currentTarget);
    try{const credentials={username:String(fields.get("username")),password:String(fields.get("password"))};const r=await request<S["Token"]>(mode==="staff"?"/auth/login":"/portal/login",null,"POST",mode==="staff"?{...credentials,otp:String(fields.get("otp"))}:credentials);onLogin(r.access_token,mode);}catch(e){setError(e);}finally{setBusy(false);}
  }
  return <section className="panel login"><h1>{t("Welcome to Sauti events","Karibu kwenye matukio ya Sauti")}</h1><p>{t("Sign in with your school-issued or staff account.","Ingia kwa akaunti uliyopewa shuleni au ya mfanyakazi.")}</p>
    <div className="switch" role="group" aria-label={t("Account type","Aina ya akaunti")}><button aria-pressed={mode==="portal"} onClick={()=>setMode("portal")}>{t("Student / guardian","Mwanafunzi / mlezi")}</button><button aria-pressed={mode==="staff"} onClick={()=>setMode("staff")}>{t("School / NGO / admin","Shule / NGO / msimamizi")}</button></div>
    <form onSubmit={submit} key={mode}><label>{t("Username","Jina la akaunti")}<input name="username" required autoComplete="username" autoCapitalize="none" spellCheck={false}/></label><label>{t("Password","Nenosiri")}<input name="password" type="password" required autoComplete="current-password"/></label>{mode==="staff"&&<label>{t("Authentication code","Nambari ya uthibitishaji")}<input name="otp" inputMode="numeric" pattern="[0-9]{6}" required autoComplete="one-time-code"/></label>}
      {error?<p role="alert" className="error">{message(error,t)}</p>:null}<button className="primary" disabled={busy}>{busy?t("Signing in…","Inaingia…"):t("Sign in","Ingia")}</button></form>
    <p className="muted">{t("There is no public sign-up for children. Ask your verified school teacher for access.","Hakuna usajili wa wazi kwa watoto. Omba akaunti kwa mwalimu mlezi aliyethibitishwa.")}</p></section>;
}
function EventImage({event,token,t}:{event:Event,token:string,t:T}){
  const [url,setUrl]=useState<string|null>(null),[error,setError]=useState(false);
  useEffect(()=>()=>{if(url)URL.revokeObjectURL(url);},[url]);
  if(!event.image_id)return null;
  return url?<img className="event-image" src={url} alt={t("Reviewed illustration for "+event.title_en,"Picha iliyoidhinishwa ya "+event.title_sw)}/>:<div><button onClick={async()=>{setError(false);try{const response=await fetch(BASE+"/events/"+event.id+"/image",{cache:"no-store",headers:{Authorization:"Bearer "+token}});if(!response.ok)throw Error();setUrl(URL.createObjectURL(await response.blob()));}catch{setError(true);}}}>{t("Load event image","Pakia picha ya tukio")}</button>{error&&<p role="alert">{t("Image unavailable.","Picha haipatikani.")}</p>}</div>;
}
function EventCard({event,t,lang,onSelect}:{event:Event,t:T,lang:Lang,onSelect:()=>void}){
  return <article className="event-card"><div className="eyebrow">{label(categories,event.category,t)} · {statusText(event.status,t)}</div><h2>{t(event.title_en,event.title_sw)}</h2><p>{dateText(event.starts_at,lang)}</p><p>{event.school_name} · {event.location}</p><div className="chips">{(event.features||[]).map(f=><span key={f}>✓ {label(features,f,t)}</span>)}</div><button onClick={onSelect}>{t("View event","Angalia tukio")}</button></article>;
}
function Checks({items,selected,onChange,t}:{items:readonly (readonly [string,string,string])[],selected:string[],onChange:(v:string[])=>void,t:T}){
  return <div className="checks">{items.map(i=><label key={i[0]} className="check"><input type="checkbox" checked={selected.includes(i[0])} onChange={e=>onChange(e.target.checked?[...selected,i[0]]:selected.filter(v=>v!==i[0]))}/>{t(i[1],i[2])}</label>)}</div>;
}
function EventForm({api,t,existing,schools,onDone,onBack}:{api:Api,t:T,existing:Event|null,schools:Choice[],onDone:()=>void,onBack:()=>void}){
  const choices=schools.filter(s=>s.can_create);
  const [school,setSchool]=useState("0"),[selected,setSelected]=useState<string[]>(existing?.features||[]),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null),[refresh,setRefresh]=useState(0);
  const images=useData<S["ID"][]>(api,"/events/images",refresh);
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault();setBusy(true);setError(null);const f=new FormData(e.currentTarget);
    const data:EventData={title_en:String(f.get("title_en")),title_sw:String(f.get("title_sw")),description_en:String(f.get("description_en")),description_sw:String(f.get("description_sw")),starts_at:String(f.get("starts_at"))+":00+03:00",location:String(f.get("location")),category:String(f.get("category")) as EventData["category"],capacity:Number(f.get("capacity")),features:selected as EventData["features"],image_id:f.has("image_id")?String(f.get("image_id")||"")||null:existing?.image_id||null};
    try{if(existing)await api("/events/"+existing.id,"PUT",data);else{const choice=choices[Number(school)];if(!choice)throw new ApiFailure("organizer_required",403);await api("/events","POST",{...data,school:choice.id,organizer:choice.organizer||null});}onDone();}catch(e){setError(e);}finally{setBusy(false);}
  }
  return <section className="panel"><button onClick={onBack}>← {t("Back","Rudi")}</button><h1>{existing?t("Edit event","Hariri tukio"):t("Create event","Tengeneza tukio")}</h1><form onSubmit={submit}>
    {!existing&&<label>{t("School / organizer","Shule / mratibu")}<select value={school} onChange={e=>setSchool(e.target.value)} required>{choices.map((s,i)=><option value={i} key={s.id+(s.organizer||"")}>{s.name} · {s.organizer_name||"Sauti Impact"}</option>)}</select></label>}
    <div className="two"><label>{t("Title (English)","Jina (Kiingereza)")}<input name="title_en" defaultValue={existing?.title_en} required maxLength={120}/></label><label>{t("Title (Swahili)","Jina (Kiswahili)")}<input name="title_sw" defaultValue={existing?.title_sw} required maxLength={120}/></label></div>
    <div className="two"><label>{t("Description (English)","Maelezo (Kiingereza)")}<textarea name="description_en" defaultValue={existing?.description_en} required maxLength={2000}/></label><label>{t("Description (Swahili)","Maelezo (Kiswahili)")}<textarea name="description_sw" defaultValue={existing?.description_sw} required maxLength={2000}/></label></div>
    <label>{t("Date and time (Tanzania time)","Tarehe na muda (saa za Tanzania)")}<input name="starts_at" type="datetime-local" defaultValue={existing?dateTimeInput(existing.starts_at):undefined} required/></label><label>{t("Location","Mahali")}<input name="location" defaultValue={existing?.location} maxLength={200} required/></label>
    <div className="two"><label>{t("Category","Aina")}<select name="category" defaultValue={existing?.category||"visit"}>{categories.map(i=><option key={i[0]} value={i[0]}>{t(i[1],i[2])}</option>)}</select></label><label>{t("Capacity","Idadi ya nafasi")}<input name="capacity" type="number" min="1" max="2000" defaultValue={existing?.capacity||20} required/></label></div>
    <fieldset><legend>{t("Accessibility features","Huduma za ufikivu")}</legend><Checks items={features} selected={selected} onChange={setSelected} t={t}/></fieldset>
    <State {...images} t={t} onRetry={()=>setRefresh(v=>v+1)}><label>{t("Reviewed event image (optional)","Picha iliyoidhinishwa (si lazima)")}<select name="image_id" defaultValue={existing?.image_id||""}><option value="">{t("No image","Hakuna picha")}</option>{(images.data||[]).map(i=><option key={i.id} value={i.id}>{i.id}</option>)}</select></label></State>
    <p className="muted">{t("Your event will be visible to learners after the school focal teacher approves it. Edits require approval again.","Wanafunzi wataona tukio baada ya mwalimu mlezi kuidhinisha. Mabadiliko yanahitaji idhini tena.")}</p>
    {error?<p role="alert" className="error">{message(error,t)}</p>:null}<button className="primary" disabled={busy||(!existing&&!choices.length)}>{busy?t("Saving…","Inahifadhi…"):t("Save for approval","Hifadhi kwa idhini")}</button></form></section>;
}
function RSVPForm({event,api,t,current,onDone}:{event:Event,api:Api,t:T,current:RSVP|undefined,onDone:()=>void}){
  const [selected,setSelected]=useState<string[]>(current?.support||[]),[busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null);
  async function save(status:"going"|"cancelled"){setBusy(true);setError(null);try{await api("/events/"+event.id+"/rsvp","PUT",{status,support:status==="going"?selected:[]});onDone();}catch(e){setError(e);}finally{setBusy(false);}}
  return <section className="panel inset"><h2>{t("Join this event","Hudhuria tukio")}</h2><p>{t("Only your verified female focal teacher can see your support requests. Other students and organizers cannot see them.","Mwalimu wako mlezi wa kike pekee ndiye ataona mahitaji yako ya msaada. Wanafunzi wengine na waandaaji hawatayaona.")}</p>
    <fieldset><legend>{t("Do you need support? (optional)","Unahitaji msaada? (si lazima)")}</legend><Checks items={supportOptions} selected={selected} onChange={setSelected} t={t}/></fieldset>{error?<p role="alert" className="error">{message(error,t)}</p>:null}
    <div className="row"><button className="primary" disabled={busy} onClick={()=>void save("going")}>{current?.status==="going"?t("Update RSVP","Badili usajili"):t("Confirm attendance","Thibitisha kuhudhuria")}</button>{current?.status==="going"&&<button disabled={busy} onClick={()=>void save("cancelled")}>{t("Cancel my RSVP","Futa usajili wangu")}</button>}</div></section>;
}
function TeacherRoster({event,api,token,t,refresh,onRefresh}:{event:Event,api:Api,token:string,t:T,refresh:number,onRefresh:()=>void}){
  const state=useData<Roster[]>(api,"/events/"+event.id+"/roster",refresh);
  return <section className="panel inset"><div className="heading"><h2>{t("RSVPs and attendance","Usajili na mahudhurio")}</h2><Action t={t} run={async()=>{const r=await fetch(BASE+"/events/"+event.id+"/attendance.csv",{cache:"no-store",headers:{Authorization:"Bearer "+token}});if(!r.ok)throw new ApiFailure("request_failed",r.status);const url=URL.createObjectURL(await r.blob());const link=document.createElement("a");link.href=url;link.download="attendance-"+event.id+".csv";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}}>{t("Export attendance CSV","Pakua CSV ya mahudhurio")}</Action></div>
    <p className="muted">{t("Private school roster. Do not publish or forward it.","Orodha ya siri ya shule. Usiisambaze.")}</p>
    <State {...state} t={t} onRetry={onRefresh}>{state.data?.length?<div className="roster">{state.data.map(r=><article key={r.id}><strong>{r.learner_code}</strong><div>{r.age_band} · {statusText(r.status,t)}</div><p>{r.support.length?r.support.map(s=>label(supportOptions,s,t)).join(" · "):t("No support requested","Hakuna msaada ulioombwa")}</p><label>{t("Attendance","Mahudhurio")}<select disabled={r.status!=="going"||event.status!=="approved"||Date.parse(event.starts_at)>Date.now()} value={r.attendance} onChange={async e=>{const input=e.currentTarget;try{await api("/events/"+event.id+"/roster/"+r.id+"/attendance","PUT",{attendance:input.value});onRefresh();}catch(err){input.value=r.attendance;window.alert(message(err,t));}}}>{["unmarked","present","absent"].map(v=><option key={v} value={v}>{statusText(v,t)}</option>)}</select></label></article>)}</div>:<p className="state">{t("No RSVPs yet.","Hakuna usajili bado.")}</p>}</State></section>;
}
function Detail({api,token,t,lang,id,context,refresh,onRefresh,onBack,onEdit}:{api:Api,token:string,t:T,lang:Lang,id:string,context:Context,refresh:number,onRefresh:()=>void,onBack:()=>void,onEdit:(e:Event)=>void}){
  const state=useData<Event>(api,"/events/"+id,refresh),mine=useData<RSVP[]>(api,context.role==="student"?"/events/my":null,refresh);
  const event=state.data;
  return <><button onClick={onBack}>← {t("Back to events","Rudi kwenye matukio")}</button><State {...state} t={t} onRetry={onRefresh}>{event&&<><section className="panel"><div className="eyebrow">{label(categories,event.category,t)} · {statusText(event.status,t)}</div><h1>{t(event.title_en,event.title_sw)}</h1><EventImage key={event.id+String(event.image_id)} event={event} token={token} t={t}/><p className="description">{t(event.description_en,event.description_sw)}</p><dl><dt>{t("When","Lini")}</dt><dd>{dateText(event.starts_at,lang)}</dd><dt>{t("Where","Wapi")}</dt><dd>{event.school_name} · {event.location}</dd><dt>{t("Organizer","Mratibu")}</dt><dd>{event.organizer_name||"Sauti Impact"}</dd><dt>{t("Capacity","Nafasi")}</dt><dd>{event.capacity}</dd></dl>
    <h2>{t("Accessibility","Ufikivu")}</h2>{event.features?.length?<ul>{(event.features||[]).map(f=><li key={f}>✓ {label(features,f,t)}</li>)}</ul>:<p>{t("Ask the school about available support.","Uliza shuleni kuhusu msaada uliopo.")}</p>}
    <div className="row">{event.can_edit&&<button onClick={()=>onEdit(event)}>{t("Edit","Hariri")}</button>}{event.can_approve&&<Action t={t} className="primary" run={async()=>{await api("/events/"+id+"/approve","POST");onRefresh();}}>{t("Approve event","Idhinisha tukio")}</Action>}{(event.can_edit||event.can_roster)&&event.status!=="cancelled"&&Date.parse(event.starts_at)>Date.now()&&<Action t={t} run={async()=>{if(!window.confirm(t("Cancel this event?","Futa tukio hili?")))return;await api("/events/"+id+"/cancel","POST");onRefresh();}}>{t("Cancel event","Futa tukio")}</Action>}</div></section>
    {event.can_rsvp&&<State {...mine} t={t} onRetry={onRefresh}><RSVPForm key={event.id+refresh} event={event} api={api} t={t} current={mine.data?.find(r=>r.event.id===event.id)} onDone={onRefresh}/></State>}
    {event.can_roster&&<TeacherRoster event={event} api={api} token={token} t={t} refresh={refresh} onRefresh={onRefresh}/>}</>}</State></>;
}
function Notices({api,t,lang,refresh,onRefresh}:{api:Api,t:T,lang:Lang,refresh:number,onRefresh:()=>void}){
  const state=useData<Notice[]>(api,"/events/notifications",refresh);
  return <section><h1>{t("Notifications","Taarifa")}</h1><State {...state} t={t} onRetry={onRefresh}>{state.data?.length?state.data.map(n=><article className="panel" key={n.id}><h2>{t(n.title_en,n.title_sw)}</h2><p>{t(n.body_en,n.body_sw)}</p><small>{dateText(n.created,lang)}</small>{!n.read_at&&<Action t={t} run={async()=>{await api("/events/notifications/"+n.id+"/read","PUT");onRefresh();}}>{t("Mark read","Weka kuwa imesomwa")}</Action>}</article>):<p className="state">{t("No notifications yet.","Hakuna taarifa bado.")}</p>}</State></section>;
}
function LearnerManagement({api,t,schools}:{api:Api,t:T,schools:Choice[]}){
  const choices=schools.filter(s=>s.can_approve),[school,setSchool]=useState(choices[0]?.id||""),[band,setBand]=useState("10-12"),[refresh,setRefresh]=useState(0),[enrollment,setEnrollment]=useState<Enrollment|null>(null),[error,setError]=useState<unknown>(null),[busy,setBusy]=useState(false);
  const state=useData<Learner[]>(api,school?"/schools/"+school+"/learners":null,refresh);
  async function enroll(e:FormEvent<HTMLFormElement>){e.preventDefault();setBusy(true);setError(null);const f=new FormData(e.currentTarget);try{setEnrollment(await api<Enrollment>("/schools/"+school+"/learners","POST",{age_band:band,consent_basis:band==="6-9"?"parent":"school",consent_confirmed:f.get("consent")==="on",consent_until:f.get("until")}));setRefresh(v=>v+1);}catch(e){setError(e);}finally{setBusy(false);}}
  return <section className="panel"><h1>{t("School-issued access","Akaunti za shule")}</h1><label>{t("School","Shule")}<select value={school} onChange={e=>{setSchool(e.target.value);setEnrollment(null);}}>{choices.map(s=><option value={s.id} key={s.id}>{s.name}</option>)}</select></label>
    <h2>{t("Register a learner","Sajili mwanafunzi")}</h2><form onSubmit={enroll}><label>{t("Age group","Kundi la umri")}<select value={band} onChange={e=>setBand(e.target.value)}><option>6-9</option><option>10-12</option><option>13-19</option></select></label><label>{t("Consent expiry date","Tarehe ya mwisho ya ridhaa")}<input type="date" name="until" required/></label><label className="check"><input name="consent" type="checkbox" required/>{band==="6-9"?t("I have verified parent/guardian consent.","Nimethibitisha ridhaa ya mzazi/mlezi."):t("I have verified school consent and the learner's participation.","Nimethibitisha ridhaa ya shule na ushiriki wa mwanafunzi.")}</label>{error?<p role="alert" className="error">{message(error,t)}</p>:null}<button className="primary" disabled={!school||busy}>{busy?t("Creating…","Inatengeneza…"):t("Create school account","Tengeneza akaunti")}</button></form>
    {enrollment&&<div className="credential" role="status"><h3>{t("Private credentials — shown once","Taarifa za siri — zinaonekana mara moja")}</h3><p>{t("Give these directly to the verified learner or guardian. Never publish or send in a group.","Mkabidhi mwanafunzi au mlezi aliyethibitishwa moja kwa moja. Usisambaze hadharani.")}</p><dl><dt>{t("Learner code","Nambari ya mwanafunzi")}</dt><dd>{enrollment.code}</dd><dt>{t("Username","Akaunti")}</dt><dd>{enrollment.username}</dd><dt>{t("Password","Nenosiri")}</dt><dd>{enrollment.password}</dd></dl><button onClick={()=>setEnrollment(null)}>{t("Hide credentials","Ficha taarifa")}</button></div>}
    <h2>{t("Learners","Wanafunzi")}</h2><State {...state} t={t} onRetry={()=>setRefresh(v=>v+1)}>{state.data?.length?state.data.map(l=><article className="learner" key={l.id}><strong>{l.code} · {l.age_band}</strong><p>{l.active?t("Consent until ","Ridhaa hadi ")+l.consent_until:t("Consent withdrawn","Ridhaa imeondolewa")}</p><div className="row"><Action t={t} run={async()=>{setEnrollment(await api<Enrollment>("/schools/"+school+"/learners/"+l.id+"/reset","POST"));}}>{t("Reset access","Badili taarifa za kuingia")}</Action>{l.active&&<Action t={t} run={async()=>{if(!window.confirm(t("Withdraw consent and revoke access?","Ondoa ridhaa na ruhusa?")))return;await api("/schools/"+school+"/learners/"+l.id+"/consent","PUT",{consent_confirmed:false});setEnrollment(null);setRefresh(v=>v+1);}}>{t("Withdraw consent","Ondoa ridhaa")}</Action>}</div></article>):<p className="state">{t("No learners registered.","Hakuna wanafunzi waliosajiliwa.")}</p>}</State></section>;
}
function AdminSetup({api,t,schools}:{api:Api,t:T,schools:Choice[]}){
  const [error,setError]=useState<unknown>(null),[done,setDone]=useState(false),[busy,setBusy]=useState(false);
  async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();setError(null);setDone(false);setBusy(true);const f=new FormData(e.currentTarget);const school=f.get("school");try{if(f.get("type")==="focal")await api("/admin/schools/"+school+"/focal","PUT",{staff_id:f.get("target"),female_teacher_verified:f.get("verified")==="on",safeguarding_trained:f.get("trained")==="on"});else await api("/admin/schools/"+school+"/event-partners","PUT",{ngo_id:f.get("target"),authorized:f.get("authorized")==="on"});setDone(true);}catch(e){setError(e);}finally{setBusy(false);}}
  const [mode,setMode]=useState("focal");
  return <section className="panel"><h1>{t("School event access","Ruhusa za matukio ya shule")}</h1><form onSubmit={submit}><label>{t("School","Shule")}<select name="school" required>{schools.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>{t("Assignment","Jukumu")}<select name="type" value={mode} onChange={e=>setMode(e.target.value)}><option value="focal">{t("Verified female focal teacher","Mwalimu mlezi wa kike")}</option><option value="partner">{t("Authorized NGO partner","NGO iliyoidhinishwa")}</option></select></label><label>{mode==="focal"?t("Existing teacher staff ID","Kitambulisho cha mwalimu"):t("Verified NGO organization ID","Kitambulisho cha NGO")}<input name="target" required placeholder="UUID" autoCapitalize="none"/></label>{mode==="focal"?<><label className="check"><input name="verified" type="checkbox" required/>{t("Female teacher identity verified","Utambulisho wa mwalimu wa kike umethibitishwa")}</label><label className="check"><input name="trained" type="checkbox" required/>{t("Safeguarding training verified","Mafunzo ya ulinzi wa watoto yamethibitishwa")}</label></>:<label className="check"><input name="authorized" type="checkbox" defaultChecked/>{t("Authorize NGO for this school","Idhinisha NGO katika shule hii")}</label>}{error?<p role="alert" className="error">{message(error,t)}</p>:null}{done&&<p role="status">{t("Assignment saved.","Jukumu limehifadhiwa.")}</p>}<button className="primary" disabled={busy||!schools.length}>{t("Save assignment","Hifadhi jukumu")}</button></form></section>;
}
function MenstrualSupport({api,t,ctx,lang}:{api:Api,t:T,ctx:Context,lang:Lang}){
  const teacher=ctx.role==="staff",choices=ctx.schools.filter(s=>s.can_approve),[school,setSchool]=useState(choices[0]?.id||""),[refresh,setRefresh]=useState(0),[problem,setProblem]=useState<unknown>(null),[busy,setBusy]=useState(false),[month,setMonth]=useState(new Intl.DateTimeFormat("sv-SE",{timeZone:"Africa/Dar_es_Salaam",year:"numeric",month:"2-digit"}).format(new Date()).slice(0,7));
  const root=teacher?"/schools/"+school+"/menstrual":"/menstrual/my";
  const requests=useData<(S["PadRequestView"]|S["TeacherPadRequestView"])[]>(api,teacher?(school?root+"/requests":null):root,refresh);
  const stock=useData<S["Balance"]>(api,teacher&&school?root+"/stock":null,refresh);
  const learners=useData<Learner[]>(api,teacher&&school?"/schools/"+school+"/learners":null,refresh);
  const report=useData<S["MonthlyPadReport"]>(api,teacher&&school&&month?root+"/monthly?month="+month+"-01":null,refresh);
  const reload=()=>setRefresh(v=>v+1);
  const status=(v:string)=>label([["pending","Waiting for teacher","Inasubiri mwalimu"],["approved","Approved","Imeidhinishwa"],["fulfilled","Provided","Imetolewa"],["declined","Declined","Haijaidhinishwa"],["cancelled","Cancelled","Imefutwa"]],v,t);
  async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();setBusy(true);setProblem(null);const form=new FormData(e.currentTarget);try{await api(teacher?root+"/requests":root,"POST",{units:Number(form.get("units")),...(teacher?{learner_id:form.get("learner")}:{} )});reload();}catch(err){setProblem(err);}finally{setBusy(false);}}
  return <section><h1>{t("Private menstrual support","Msaada wa hedhi kwa siri")}</h1><p>{t("Only your verified female focal teacher can see individual requests. No medical information is collected.","Mwalimu mlezi wa kike aliyethibitishwa pekee ndiye ataona maombi ya mtu mmoja. Hatukusanyi taarifa za kitabibu.")}</p>
  {teacher&&<section className="panel"><label>{t("School","Shule")}<select value={school} onChange={e=>{setSchool(e.target.value);setProblem(null);}}>{choices.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><State {...stock} t={t} onRetry={reload}>{stock.data&&<><h2>{t("Pads available","Pedi zilizopo")}</h2><p className="stock-number">{stock.data.stock}</p></>}</State></section>}
  <section className="panel"><h2>{teacher?t("Request on behalf of ages 6–9","Omba kwa niaba ya umri 6–9"):t("Request pads","Omba pedi")}</h2>
  <form onSubmit={submit}>{teacher&&<State {...learners} t={t} onRetry={reload}><label>{t("Learner code","Nambari ya mwanafunzi")}<select required name="learner"><option value="">{t("Choose learner","Chagua mwanafunzi")}</option>{learners.data?.filter(l=>l.age_band==="6-9"&&l.active).map(l=><option key={l.id} value={l.id}>{l.code}</option>)}</select></label></State>}<label>{t("Number of pads","Idadi ya pedi")}<input type="number" name="units" min="1" max="30" defaultValue="5" required/></label>{problem?<p role="alert" className="error">{message(problem,t)}</p>:null}<button className="primary" disabled={busy||(teacher&&!learners.data?.some(l=>l.age_band==="6-9"&&l.active))}>{busy?t("Sending…","Inatuma…"):t("Send private request","Tuma ombi la siri")}</button></form></section>
  <section className="panel"><h2>{teacher?t("School requests","Maombi ya shule"):t("My requests","Maombi yangu")}</h2><State {...requests} t={t} onRetry={reload}>{requests.data?.length?requests.data.map(r=><article className="learner" key={r.id}><strong>{r.units} {t("pads","pedi")} · {status(r.status)}</strong><p>{dateText(r.created,lang)}</p>{teacher&&"learner_code" in r&&<p>{r.learner_code} · {r.age_band}</p>}<div className="row">{teacher&&r.status==="pending"&&<Action t={t} run={async()=>{await api(root+"/requests/"+r.id,"PUT",{status:"approved"});reload();}}>{t("Approve","Idhinisha")}</Action>}{teacher&&r.status==="approved"&&<Action t={t} className="primary" run={async()=>{await api(root+"/requests/"+r.id,"PUT",{status:"fulfilled"});reload();}}>{t("Mark provided","Thibitisha imetolewa")}</Action>}{(r.status==="pending"||r.status==="approved")&&<Action t={t} run={async()=>{if(teacher)await api(root+"/requests/"+r.id,"PUT",{status:"declined"});else await api(root+"/"+r.id+"/cancel","POST");reload();}}>{teacher?t("Decline","Kataa"):t("Cancel request","Futa ombi")}</Action>}</div></article>):<p className="state">{t("No requests yet.","Hakuna maombi bado.")}</p>}</State></section>
  {teacher&&<section className="panel"><h2>{t("Monthly school report","Ripoti ya mwezi ya shule")}</h2><label>{t("Month","Mwezi")}<input type="month" value={month} onChange={e=>setMonth(e.target.value)} /></label><State {...report} t={t} onRetry={reload}>{report.data&&<dl><dt>{t("Requests","Maombi")}</dt><dd>{report.data.requests}</dd><dt>{t("Pads requested","Pedi zilizoombwa")}</dt><dd>{report.data.requested_units}</dd><dt>{t("Pads provided","Pedi zilizotolewa")}</dt><dd>{report.data.fulfilled_units}</dd><dt>{t("Pending requests","Maombi yanayosubiri")}</dt><dd>{report.data.pending_requests}</dd></dl>}</State></section>}</section>;
}
function Dashboard({token,mode,t,lang,onLogout}:{token:string,mode:"staff"|"portal",t:T,lang:Lang,onLogout:()=>void}){
  const [api]=useState<Api>(()=><R,>(path:string,method?:string,data?:unknown)=>request<R>(path,token,method,data));
  const [refresh,setRefresh]=useState(0),[screen,setScreen]=useState("events"),[detail,setDetail]=useState<string|null>(null),[edit,setEdit]=useState<Event|null>(null);
  const reload=()=>setRefresh(v=>v+1),context=useData<Context>(api,"/events/context",refresh);
  const ctx=context.data;
  const list=useData<Event[]>(api,ctx&&ctx.role!=="guardian"&&screen==="events"?"/events":null,refresh),mine=useData<RSVP[]>(api,ctx?.role==="student"&&screen==="my"?"/events/my":null,refresh);
  const nav=(v:string)=>{setScreen(v);setDetail(null);setEdit(null);};
  return <><div className="toolbar"><nav aria-label={t("Event navigation","Urambazaji wa matukio")}>
    {ctx?.role!=="guardian"&&<button aria-current={screen==="events"?"page":undefined} onClick={()=>nav("events")}>{t("Events","Matukio")}</button>}
    {(ctx?.role==="student"||ctx?.schools.some(s=>s.can_approve))&&<button aria-current={screen==="menstrual"?"page":undefined} onClick={()=>nav("menstrual")}>{t("Pad support","Msaada wa pedi")}</button>}
    {ctx?.role==="student"&&<button aria-current={screen==="my"?"page":undefined} onClick={()=>nav("my")}>{t("My events","Matukio yangu")}</button>}
    {ctx&&<button aria-current={screen==="notices"?"page":undefined} onClick={()=>nav("notices")}>{t("Notifications","Taarifa")}</button>}
    {ctx?.schools.some(s=>s.can_create)&&<button onClick={()=>nav("create")}>{t("+ Create event","+ Tengeneza tukio")}</button>}
    {ctx?.schools.some(s=>s.can_approve)&&<button onClick={()=>nav("learners")}>{t("Learner access","Akaunti za wanafunzi")}</button>}
    {ctx?.role==="admin"&&<button onClick={()=>nav("setup")}>{t("School access","Ruhusa za shule")}</button>}</nav><button onClick={async()=>{try{await api(mode==="staff"?"/auth/logout":"/portal/logout","POST");}finally{onLogout();}}}>{t("Sign out","Toka")}</button></div>
    <State {...context} t={t} onRetry={reload}>{ctx&&(
      ctx.role==="guardian"||screen==="notices"?<Notices api={api} t={t} lang={lang} refresh={refresh} onRefresh={reload}/>:
      screen==="menstrual"?<MenstrualSupport api={api} t={t} ctx={ctx} lang={lang}/>:
      screen==="learners"?<LearnerManagement api={api} t={t} schools={ctx.schools}/>:
      screen==="setup"?<AdminSetup api={api} t={t} schools={ctx.schools}/>:
      screen==="create"?<EventForm key={edit?.id||"new"} api={api} t={t} existing={edit} schools={ctx.schools} onDone={()=>{nav("events");reload();}} onBack={()=>nav("events")}/>:
      detail?<Detail id={detail} api={api} token={token} context={ctx} t={t} lang={lang} refresh={refresh} onRefresh={reload} onBack={()=>setDetail(null)} onEdit={e=>{setEdit(e);setScreen("create");}}/>:
      screen==="my"?<section><h1>{t("My events","Matukio yangu")}</h1><State {...mine} t={t} onRetry={reload}>{mine.data?.length?<div className="cards">{mine.data.map(r=><div key={r.id}><p>{statusText(r.status,t)} · {statusText(r.attendance,t)}</p><EventCard event={r.event} lang={lang} t={t} onSelect={()=>setDetail(r.event.id)}/></div>)}</div>:<p className="state">{t("You haven't joined an event yet.","Bado hujajiunga na tukio.")}</p>}</State></section>:
      <section><div className="heading"><div><h1>{t("Accessible events","Matukio jumuishi")}</h1><p>{t("School visits, learning, clubs and activities.","Ziara za shule, kujifunza, klabu na shughuli.")}</p></div><button onClick={reload}>{t("Refresh","Sasisha")}</button></div><State {...list} t={t} onRetry={reload}>{list.data?.length?<div className="cards">{list.data.map(e=><EventCard key={e.id} event={e} lang={lang} t={t} onSelect={()=>setDetail(e.id)}/>)}</div>:<p className="state">{t("No events available yet.","Hakuna matukio kwa sasa.")}</p>}</State></section>
    )}</State></>;
}
function App(){
  const [lang,setLang]=useState<Lang>("sw"),[auth,setAuth]=useState<{token:string,mode:"staff"|"portal"}|null>(null),[large,setLarge]=useState(false),[contrast,setContrast]=useState(false);
  const t=langOf(lang);
  useEffect(()=>{document.documentElement.lang=lang;},[lang]);
  return <div className={"app"+(large?" large":"")+(contrast?" high-contrast":"")}><a className="skip" href="#main">{t("Skip to content","Nenda kwenye maudhui")}</a><header><div className="brand">SAUTI<span>{t("Impact · Events","Impact · Matukio")}</span></div><div className="row"><button aria-label={t("Use English","Tumia Kiingereza")} aria-pressed={lang==="en"} onClick={()=>setLang("en")}>EN</button><button aria-label={t("Use Swahili","Tumia Kiswahili")} aria-pressed={lang==="sw"} onClick={()=>setLang("sw")}>SW</button><button aria-pressed={large} onClick={()=>setLarge(v=>!v)}>{t("Large text","Maandishi makubwa")}</button><button aria-pressed={contrast} onClick={()=>setContrast(v=>!v)}>{t("High contrast","Rangi kinzani")}</button></div></header><main id="main">{auth?<Dashboard key={auth.token} {...auth} lang={lang} t={t} onLogout={()=>setAuth(null)}/>:<Login t={t} onLogin={(token,mode)=>setAuth({token,mode})}/>}</main><footer>{t("Sauti Impact · Safe, inclusive participation","Sauti Impact · Ushiriki salama na jumuishi")}</footer></div>;
}
createRoot(document.getElementById("root")!).render(<App/>);
