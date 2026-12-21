(() => {
  const root = document.querySelector('#demo.replay')
  const slider = root.querySelector('#cutoff')
  // Simulated 15-minute closes for intervals that start at 08:00.
  const prices = [102,104,103,105,106,107,108,105,103,104,106,108,113,111,110,112]
  const format = min => String(Math.floor(min/60)).padStart(2,'0')+':'+String(min%60).padStart(2,'0')
  function render(){
    const at = 600+Number(slider.value)
    const closed = prices.filter((_,i)=>480+(i+1)*15<=at)
    const last = 480+closed.length*15
    const price = closed.at(-1)
    root.querySelector('output').value=format(at)
    slider.setAttribute('aria-valuetext',format(at)+', last close '+price)
    root.querySelector('#close-price').textContent = '$'+price+' at '+format(last)
    root.querySelector('.plot').replaceChildren(...closed.map(value=>{
      const bar=document.createElement('b')
      bar.style.height=((value-96)/18*100)+'%'
      return bar
    }))
    root.querySelector('#quote').textContent=closed.length+' completed intervals. '+(closed.length===prices.length?'All sample prices are now available.':'The interval starting at '+format(last)+' stays out until '+format(last+15)+'.')
  }
  root.hidden=false
  slider.addEventListener('input',render)
  render()
})()
