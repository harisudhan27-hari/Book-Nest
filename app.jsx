import React,{useState as state,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {CalendarCheck,CalendarDays,Search,MapPin,Heart,Scissors,BedDouble,Landmark,LayoutGrid,Star,ChevronDown,ArrowUpDown,X,CheckCircle,ArrowRight} from 'lucide-react'

const cats=['All services','Barber Shop','Hotel','Function Hall']
const icons=[LayoutGrid,Scissors,BedDouble,Landmark]
const units=['','visit','night','day']
const money=n=>'₹'+Number(n).toLocaleString('en-IN')
const next=d=>new Date(Date.parse(d)+86400000).toISOString().slice(0,10)
const photo=s=>s.photo||'/static/photos/'+cats.indexOf(s.category)+'.jpg'
const go=p=>location.hash=p
async function api(action='data',body){
 const r=await fetch('/api/'+action+'/',body?{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':document.cookie.match(/csrftoken=([^;]+)/)?.[1]},body:JSON.stringify(body)}:{})
 if(r.status>=500||r.status===403)throw Error('Please refresh the page and try again.')
 const json=await r.json()
 if(!r.ok)throw Error(json.error)
 return json
}
function useSlots(day,revision){
 const [slots,set]=state(null)
 useEffect(()=>{
  let live=true
  set(null)
  if(day)api('availability',{day}).then(x=>{if(live)set(x)}).catch(()=>{if(live)set({})})
  return ()=>{live=false}
 },[day,revision])
 return slots
}
function App(){
 const [data,set]=state({services:[],bookings:[]}),[page,setPage]=state(location.hash.slice(1)),[error,err]=state(''),[busy,wait]=state(false)
 const [cat,choose]=state(0),[query,search]=state(''),[place,loc]=state(''),[day,date]=state(''),[sort,order]=state('Recommended'),[slide,show]=state(0)
 const [selected,pick]=state(null),[pending,after]=state(''),[cancel,ask]=state(null),[done,success]=state(false)
 const [saved,save]=state(JSON.parse(localStorage.savedServices||'[]'))
 const load=()=>api().then(set).catch(e=>err(e.message))
 useEffect(()=>{load();window.onhashchange=()=>{setPage(location.hash.slice(1));err('');window.scrollTo(0,0)};window.onfocus=load},[])
 const preview=data.preview===true
 const auth=!!data.today&&!preview&&(page==='login'||page==='register'), register=page==='register', bookings=!!data.today&&!preview&&page==='bookings', favorites=page==='saved'
 const home=()=>{search('');loc('');date('');choose(0);order('Recommended');go('')}
 const open=s=>{err('');pick(s);if(!data.user&&!preview){after('service');go('login')}}
 const close=()=>{pick(null);ask(null);err('');success(false)}
 async function post(action,form){
  wait(true);err('')
  try{
   await api(action,form)
   set(await api())
   if(action==='book'){pick(null);success(true)}
   if(action==='cancel')ask(null)
   if(action==='logout'){close();after('');home()}
   if(['login','register'].includes(action)){go(pending==='bookings'?'bookings':'');after('')}
  }catch(e){err(e.message)}finally{wait(false)}
 }
 const modal=(selected&&(data.user||preview)&&!auth)||cancel||done
 useEffect(()=>{if(modal){const d=document.querySelector('dialog');d?.showModal()}},[modal])
 const slots=useSlots(day,data)
 const list=data.services.filter(s=>favorites?saved.includes(s.id):(!day||!slots||slots[s.id]?.length)&&(!cat||s.category===cats[cat])&&s.location.includes(place)&&[s.name,s.category,s.location,s.description].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
 if(sort==='Price: low to high')list.sort((a,b)=>a.price-b.price)
 if(sort==='Top rated')list.sort((a,b)=>b.rating-a.rating)
 const bookingPage=()=>{close();if(!data.user){after('bookings');go('login')}else go('bookings')}
 const warning=error&&<p role="alert">{error}</p>
 return <>
 <header><div className="wrap bar">
 <button className="logo" onClick={home}><CalendarCheck strokeWidth={2.6}/>BookNest</button>
 <nav><button className={!page?'active':''} onClick={home}>Explore</button>{!preview&&<button className={bookings?'active':''} onClick={bookingPage}>My bookings</button>}<button className={favorites?'active':''} onClick={()=>go('saved')}>Saved</button></nav>
 <div className="account">{preview?<b style={{color:"var(--blue)"}}>Preview</b>:data.user?<>{data.staff?<a href="/admin/">Admin</a>:<b>{data.user}</b>}<button onClick={()=>post('logout',{})}>Log out</button></>:<><button onClick={()=>go('login')}>Log in</button><button className="blue" onClick={()=>go('register')}>Sign up</button></>}</div>
 </div></header>
 <main className="wrap">
 {preview&&<p style={{margin:"0 0 16px",textAlign:"center"}}>Explore sample listings. Accounts and reservations are unavailable in this preview.</p>}
 {auth?<section className="auth"><div/><form key={page} onSubmit={e=>{e.preventDefault();post(page,Object.fromEntries(new FormData(e.target)))}}>
 <h2>{register?'Create your account':'Welcome back'}</h2>
 <p>{selected?'Continue to '+selected.name:'Manage your reservations with BookNest.'}</p>
 <label>Username<input name="username" required autoComplete="username"/></label>
 <label>Password<input type="password" name={register?'password1':'password'} required autoComplete={register?'new-password':'current-password'}/></label>
 {register&&<label>Confirm password<input type="password" name="password2" required autoComplete="new-password"/></label>}
 {warning}<button className="blue wide" disabled={busy}>{register?'Sign up':'Log in'}</button>
 <p>{register?'Already registered? ':'New to BookNest? '}<a href={register?'#login':'#register'}>{register?'Log in':'Sign up'}</a></p></form></section>
 :bookings?<><h2>My bookings</h2>{!modal&&warning}
 {!data.bookings.length&&<p>No bookings yet. <a href="#">Explore services</a></p>}
 {data.bookings.map(b=><article key={b.id} className="booking"><div><small>#{b.id} · {b.status}</small><h3>{b.service__name}</h3>{b.service__location}<p>{b.start}{b.hour?' · '+b.hour+':00':b.service__category==='Hotel'?' to '+b.end:''} · {money(b.total)}</p></div>
 {b.status==='Confirmed'&&b.start>=data.today&&<button className="pill" onClick={()=>ask(b)}>Cancel booking</button>}</article>)}</>
 :<>
 {!favorites&&<>
 <section className="hero" style={{backgroundImage:'linear-gradient(90deg,#03193388,#03193355),url(/static/photos/'+[11,1,3][slide]+'.jpg)'}}>
 <h1>Discover. Book. Enjoy.</h1>
 <div>Book barber shops, hotels and function halls in one place.</div>
 <form className="search" style={preview?{gridTemplateColumns:"1fr"}:undefined} onSubmit={e=>{e.preventDefault();document.querySelector('#results').scrollIntoView({behavior:'smooth'})}}>
 <label><Search/><input aria-label="Search services" type="search" placeholder="What are you looking for?" value={query} onChange={e=>search(e.target.value)}/></label>
 <label><MapPin/><select aria-label="Location" value={place} onChange={e=>loc(e.target.value)}><option value="">All locations</option>{[...new Set(data.services.map(s=>s.location))].map(l=><option key={l}>{l}</option>)}</select><ChevronDown size={16}/></label>
 {!preview&&<label><CalendarDays/>{day||'Select date'}<input aria-label="Select date" type="date" value={day} min={data.today} onChange={e=>date(e.target.value)} onClick={e=>e.target.showPicker?.()}/></label>}
 <button className="blue">Search</button></form>
 <div className="dots">{[0,1,2].map(i=><button key={i} aria-label={'Photo '+(i+1)} className={slide===i?'on':''} onClick={()=>show(i)}/>)}</div>
 </section>
 <div id="results" className="cats">{cats.map((c,i)=>{let Icon=icons[i];return <button key={i} className={'pill '+(cat===i?'chosen':'')} onClick={()=>choose(i)}><Icon/>{['All services','Barber Shops','Hotels','Function Halls'][i]}</button>})}</div></>}
 <div className="heading"><h2>{favorites?'Saved services':cat||query||place||day?'Search results':'Featured services'}</h2>
 <label className="sort"><ArrowUpDown size={16}/><select aria-label="Sort services" value={sort} onChange={e=>order(e.target.value)}>{['Recommended','Top rated','Price: low to high'].map(x=><option key={x}>{x}</option>)}</select><ChevronDown size={15}/></label></div>
 {!modal&&warning}
 {!list.length&&<p>{!data.today?'Loading services…':favorites?'Tap the heart on a service to save it here.':'No matching services.'} <button onClick={home}>Show all services</button></p>}
 <div className="grid">{list.map(s=>{const i=cats.indexOf(s.category),Icon=icons[i],liked=saved.includes(s.id)
 return <article key={s.id} className="card">
 <button className="cover" onClick={()=>open(s)} aria-label={(preview?'View ':'Book ')+s.name}><img src={photo(s)} alt=""/><span><Icon size={15}/>{s.category}</span></button>
 <button aria-label={'Save '+s.name} aria-pressed={liked} className="heart" onClick={()=>{const a=liked?saved.filter(x=>x!==s.id):[...saved,s.id];save(a);localStorage.savedServices=JSON.stringify(a)}}><Heart fill={liked?'#ed4266':'none'} color={liked?'#ed4266':'currentColor'} size={19}/></button>
 <div className="info"><div className="row"><h3>{s.name}</h3><strong><Star fill="#ffb21b" color="#ffb21b" size={16}/>{s.rating||'New'}</strong></div>
 <p><MapPin size={16}/>{s.location}</p><div className="row price"><div><b>{money(s.price)}</b> / {units[i]}</div><button onClick={()=>open(s)}>{preview?'Details':'Book now'} <ArrowRight size={16}/></button></div></div></article>})}</div>
 </>}
 </main>
 {modal&&<dialog onCancel={close}><button className="close" onClick={close} aria-label="Close"><X size={18}/></button>
 {done?<><CheckCircle color="#178463"/><h2>Booking confirmed</h2><p>Your reservation is in My bookings.</p><button className="wide blue" onClick={bookingPage}>View my bookings</button></>:cancel?<><h2>Cancel booking?</h2><p>{cancel.service__name} · {cancel.start}</p><button className="wide blue" disabled={busy} onClick={()=>post('cancel',{id:String(cancel.id)})}>Confirm cancellation</button></>:preview?<><h2>{selected.name}</h2><p>{selected.location}</p><p>{selected.description}</p><b>{money(selected.price)} / {units[cats.indexOf(selected.category)]}</b><p>Reservations are unavailable in this preview.</p><button className="blue wide" onClick={close}>Back to services</button></>:<Reservation {...{selected,day,post,busy}} today={data.today}/>}
 {warning}</dialog>}
 </>
}
function Reservation({selected:s,day,today,post,busy}){
 const [start,date]=state(day>=today?day:next(today)),[end,to]=state(next(start))
 const available=useSlots(start,busy)?.[s.id]
 const hotel=s.category==='Hotel',total=s.price*(hotel?(Date.parse(end)-Date.parse(start))/86400000:1)
 return <form onSubmit={e=>{e.preventDefault();post('book',{id:String(s.id),total:String(total),...Object.fromEntries(new FormData(e.target))})}}>
 <h2>{s.name}</h2><p>{s.location}</p><p>{s.description}</p>
 <label>{hotel?'Check-in':'Date'}<input type="date" name="start" required min={today} value={start} onChange={e=>{if(e.target.value){date(e.target.value);to(next(e.target.value))}}}/></label>
 {hotel&&<label>Check-out<input required type="date" name="end" min={next(start)} value={end} onChange={e=>to(e.target.value)}/></label>}
 {s.category==='Barber Shop'&&<label>Appointment time (IST)<select name="hour">{available?.map(i=><option key={i} value={i}>{i}:00</option>)}</select></label>}
 <p>Total <b>{money(total||0)}</b> · Pay at venue</p>{available?.length===0&&<p role="alert">Fully booked. Choose another date.</p>}<button disabled={busy||!available?.length} className="blue wide">Confirm booking</button></form>
}
createRoot(document.getElementById('root')).render(<App/>)

