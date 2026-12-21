'use strict'
document.documentElement.classList.add('js')
const $ = s => document.querySelector(s)
const menu = $('#menutoggle')
const nav = $('#mainnav')
menu.hidden = false
function toggleMenu(open) {
  menu.setAttribute('aria-expanded', String(open))
  menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation')
  nav.classList.toggle('active', open)
}
menu.onclick = () => toggleMenu(!nav.classList.contains('active'))
document.addEventListener('click', e => {
  if (!menu.contains(e.target)) toggleMenu(false)
})
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && nav.classList.contains('active')) {
    toggleMenu(false)
    menu.focus()
  }
  if (e.key === 'Tab' && nav.classList.contains('active')) {
    if (!e.shiftKey && document.activeElement === menu) {
      e.preventDefault()
      nav.firstElementChild.focus()
    } else if (e.shiftKey && document.activeElement === nav.firstElementChild) {
      e.preventDefault()
      menu.focus()
    } else if (!e.shiftKey && document.activeElement === nav.lastElementChild) {
      toggleMenu(false)
      menu.focus()
    }
  }
})
matchMedia('(min-width:741px)').addEventListener('change',()=>toggleMenu(false))

if ($('.filters')) {
  const filters = [...document.querySelectorAll('[data-filter]')]
  const cards = [...document.querySelectorAll('[data-group]')]
  function show(group, announce=true) {
    if (!filters.some(b=>b.dataset.filter===group)) group='All'
    let count=0
    for (const f of filters) f.setAttribute('aria-pressed', String(f.dataset.filter===group))
    for (const card of cards) {
      card.hidden = group !== 'All' && card.dataset.group !== group
      if(!card.hidden) count++
    }
    if(announce) $('#notice').textContent = count+' projects shown'
  }
  $('.filters').hidden=false
  for (const button of filters) button.onclick=()=>{
    const group=button.dataset.filter
    history.replaceState({...history.state,group},'')
    show(group)
  }
  show(history.state?.group,false)
  window.addEventListener('pageshow',()=>show(history.state?.group,false))
}

const copy = $('.copy')
if (copy) {
  copy.hidden=false
  let reset
  copy.onclick=async()=>{
    const fallback=$('.copy-fallback')
    try {
      await navigator.clipboard.writeText(fallback.value)
      copy.lastElementChild.textContent='Link copied'
      clearTimeout(reset)
      reset=setTimeout(()=>copy.lastElementChild.textContent='Copy link',2600)
    } catch {
      fallback.hidden=false
      fallback.focus()
      fallback.select()
      copy.lastElementChild.textContent='Link selected'
    }
  }
}

if ($('.demo')) {
  const prices = [102,104,104,103,105,107,106,108,109,108,107,104,103,105,103,100,101,102,104,105,104,106,107,110,109,108,110,112,111,113]
  const slider=$('#cutoff')
  function replay(){
    const count=Number(slider.value)
    const time='10:'+String(count).padStart(2,'0')
    const known=prices.slice(0,count)
    $('output').value=time
    slider.setAttribute('aria-valuetext',time+', last close '+known.at(-1))
    $('.plot').replaceChildren(...known.map(price=>{
      const bar=document.createElement('b')
      bar.style.height=((price-96)/18*100)+'%'
      return bar
    }))
    $('#quote').textContent='Last close at '+time+' was $'+known.at(-1)+'. '+(count===prices.length?'All intervals are complete.':(prices.length-count)+' later '+(count===29?'interval is':'intervals are')+' hidden.')
  }
  $('.demo').hidden=false
  slider.addEventListener('input',replay)
  replay()
}

// Draw independent particles in depth over the still point-cloud artwork.
function animateField() {
  const hero=$('.hero'), canvas=$('.field canvas'), motion=$('.motion')
  const ctx=canvas.getContext('2d')
  if (!ctx) return
  const reduce=matchMedia('(prefers-reduced-motion:reduce)')
  let stopped=reduce.matches, inView=true, frame=0, last=0, clock=0
  let w,h,dpr,px=.7,py=.45,tx=px,ty=py
  const particles=Array.from({length:760},()=>({
    u:Math.random(), depth:Math.random(), a:Math.random()*6.283,
    v:(Math.random()+Math.random()+Math.random()-1.5)*.24
  }))
  const colors=['#f3eeff','#e3caff','#beeaff','#b598ff','#91b5ff']
  function draw() {
    ctx.clearRect(0,0,w,h)
    px+=(tx-px)*.046
    py+=(ty-py)*.046
    const t=clock*.001
    const total=w<680?325:particles.length
    for(let i=0;i<total;i++){
      const p=particles[i]
      const z=p.depth
      const x=(p.u+t*(.008+z*.012))%1
      const y=.68-.42*x-.1*Math.sin(x*13-.73+p.v*4)+p.v+.028*Math.sin(t*.9+p.a+5*x)
      const dx=x-px,dy=y-py, near=Math.exp(-20*(dx*dx+dy*dy))
      const sx=w*(x+dx*near*z*.24),sy=h*(y+dy*near*z*.31)
      const light=(.5+.5*Math.cos(p.a+t*(.45+z*.65)))
      const radius=(.35+.78*z*z+.46*near)*(w<680?.81:1)
      ctx.globalAlpha=(.17+.76*light)*(.3+z*.66)
      ctx.fillStyle=colors[i%colors.length]
      if(z>.92 && light>.6) {
        ctx.globalAlpha*=.16
        ctx.beginPath()
        ctx.arc(sx,sy,radius*3.1,0,6.283)
        ctx.fill()
        ctx.globalAlpha/=.16
      }
      ctx.beginPath()
      ctx.arc(sx,sy,radius,0,6.283)
      ctx.fill()
    }
  }
  function resize() {
    dpr=Math.min(2,devicePixelRatio||1)
    w=canvas.clientWidth
    h=canvas.clientHeight
    canvas.width=Math.round(w*dpr)
    canvas.height=Math.round(h*dpr)
    ctx.setTransform(dpr,0,0,dpr,0,0)
    draw()
  }
  function loop(now) {
    if(now-last>=32) {
      clock+=Math.min(now-last,60)
      last=now
      draw()
    }
    frame=requestAnimationFrame(loop)
  }
  function sync(){
    cancelAnimationFrame(frame)
    motion.classList.toggle('still',stopped)
    const label=(stopped?'Play':'Pause')+' particle animation'
    motion.setAttribute('aria-label',label)
    motion.title=label
    if(inView && !stopped && !document.hidden) frame=requestAnimationFrame(loop)
  }
  hero.addEventListener('pointermove',e=>{
    if(stopped || e.pointerType==='touch')return
    const r=canvas.getBoundingClientRect()
    tx=(e.clientX-r.left)/w
    ty=(e.clientY-r.top)/h
  })
  hero.addEventListener('pointerleave',()=>{tx=.7;ty=.45})
  motion.hidden=false
  motion.onclick=()=>{stopped=!stopped;sync()}
  reduce.addEventListener('change',e=>{stopped=e.matches;sync()})
  document.addEventListener('visibilitychange',sync)
  new ResizeObserver(resize).observe(canvas)
  new IntersectionObserver(([entry])=>{inView=entry.isIntersecting;sync()}).observe(hero)
  resize()
  sync()
}
if ($('.field canvas')) animateField()
