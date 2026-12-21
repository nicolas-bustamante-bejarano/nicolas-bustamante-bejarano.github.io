;(() => {
  // Local planar coordinates in metres. Each rectangle is [left, top, width, height].
  const radius=10
  const footprints = {
    A:[10,12,25,25], B:[64,11,18,26], C:[97,12,16,29],
    D:[15,67,20,16], E:[65,65,25,16], F:[115,64,18,15]
  }
  const points = {
    inside:[29,31], between:[89,27], crossing:[50,54]
  }
  function measure([x,y], [left,top,w,h]) {
    const px=Math.max(left,Math.min(x,left+w))
    const py=Math.max(top,Math.min(y,top+h))
    return { px, py, distance:Math.hypot(x-px,y-py) }
  }
  function match(point) {
    const ranked=Object.entries(footprints)
      .map(([id,rect])=>({id, rect, ...measure(point,rect)}))
      .sort((a,b)=>a.distance-b.distance || a.id.localeCompare(b.id))
    const candidates=ranked.filter(row=>row.distance<=radius)
    return {ranked,candidates}
  }
  if (typeof document === 'undefined') {
    if(typeof module!=='undefined') module.exports={measure,match,points,footprints}
    return
  }
  const root=document.querySelector('.addresses.lab')
  if (!root) return
  const el=selector=>root.querySelector(selector)
  const controls=root.querySelectorAll('[data-point]')
  const metres=n=>Number(n.toFixed(1))+' m'
  function render(key) {
    const [x,y]=points[key]
    const {ranked,candidates}=match([x,y])
    const [first,second]=ranked
    const count=candidates.length
    const text=count===0
      ? ['Leave it unmatched','Even the closest building sits outside the search radius. Verify the address coordinates before assigning a building.']
      : count===1
        ? ['One likely match','The pin sits inside building '+first.id+'. No other footprint reaches the search radius.']
        : ['Review the match','Building '+first.id+' is only '+metres(second.distance-first.distance)+' closer than '+second.id+'. Check the parcel or unit number before choosing one.']
    for (const button of controls) button.setAttribute('aria-pressed',String(button.dataset.point===key))
    el('.ad-buildings').innerHTML=ranked.map(({id,rect:[left,top,w,h],distance})=>{
      const active=distance<=radius
      return `<rect x="${left}" y="${top}" width="${w}" height="${h}" fill="${active?'#bca6ff':'#343343'}" stroke="${active?'#e4d8ff':'#67677c'}" stroke-width=".52"/>
        <text x="${left+w/2}" y="${top+h/2}" text-anchor="middle" dominant-baseline="central" font-size="6.6" font-weight="600" fill="${active?'#1a132f':'#d7d6e6'}">${id}</text>`
    }).join('')
    el('.ad-pin').innerHTML=`<circle cx="${x}" cy="${y}" r="${radius}" fill="#ffb387" fill-opacity=".1" stroke="#ffb387" stroke-width=".56" stroke-dasharray="1.8 1.2"/>
      ${candidates.map(({px,py})=>`<path d="M${x} ${y}L${px} ${py}" stroke="#ffcaa2" stroke-width=".75"/>`).join('')}
      <circle cx="${x}" cy="${y}" r="2.75" fill="#ffaf78" stroke="#13101d" stroke-width="1"/>`
    el('.ad-map').setAttribute('aria-label','Pin '+(key==='inside'?'inside A':key==='between'?'between B and C':'at a street crossing')+' with a 10 metre search radius.')
    el('.ad-count').textContent=count+' candidate'+(count===1?'':'s')+' within '+metres(radius)
    el('.ad-result h3').textContent=text[0]
    el('.ad-why').textContent=text[1]
    el('dl').innerHTML=ranked.slice(0,2).map(row=>
      `<div><dt>Building ${row.id}</dt><dd>${metres(row.distance)}</dd></div>`).join('')
  }
  for(const button of controls) button.addEventListener('click',()=>render(button.dataset.point))
  render('between')
  root.hidden=false
})()
