let releaseReader=()=>{}
function readPDF(pages,url,id){
 let stopped=false,doc,observer,resize,timer,active=false
 const near=new Set(),queue=new Set()
 const dispose=d=>{const c=d.querySelector('canvas');if(c){d.firstChild.hidden=false;c.remove();c.width=c.height=0}}
 releaseReader=()=>{stopped=true;observer?.disconnect();resize?.disconnect();clearTimeout(timer);doc?.destroy();pages.forEach(dispose)}
 async function paint(){
  if(active||!doc||stopped)return
  active=true
  while(queue.size&&!stopped){
   const d=queue.values().next().value;queue.delete(d)
   if(!near.has(d))continue
   try{
    const page=await doc.getPage(pages.indexOf(d)+1)
    const width=d.clientWidth*(d.classList.contains('large')?(innerWidth<=580?3.2:1.8):1)
    const natural=page.getViewport({scale:1});d.firstChild.style.aspectRatio=natural.width+"/"+natural.height
    const pixels=Math.min(4600,Math.max(1850,Math.ceil(width*Math.max(2,devicePixelRatio))),Math.sqrt(12500000*natural.width/natural.height))
    const vp=page.getViewport({scale:pixels/natural.width})
    if(stopped||!near.has(d)||!width)continue
    if(d.querySelector('canvas')?.width===Math.ceil(vp.width))continue
    const c=document.createElement('canvas')
    c.width=Math.ceil(vp.width);c.height=Math.ceil(vp.height)
    c.setAttribute('role','img');c.setAttribute('aria-label',d.firstChild.alt)
    await page.render({canvasContext:c.getContext('2d',{alpha:false}),viewport:vp}).promise
    if(!stopped&&near.has(d)){dispose(d);d.firstChild.hidden=true;d.append(c)}
   }catch(e){if(!stopped)console.warn('保留页面预览',e)}
  }
  active=false
 }
 const refresh=()=>{near.forEach(d=>queue.add(d));paint()}
 pages.forEach(d=>d.onclick=e=>{
  if(!e.target.matches('img,canvas'))return
  const fraction=(e.clientX-d.getBoundingClientRect().left+d.scrollLeft)/d.scrollWidth
  d.classList.toggle('large');d.scrollLeft=fraction*d.scrollWidth-d.clientWidth/2
  queue.add(d);paint()
 })
 observer=new IntersectionObserver(entries=>{for(const {target:d,isIntersecting} of entries){
  if(isIntersecting){near.add(d);queue.add(d)}else{near.delete(d);dispose(d)}
 }paint()},{rootMargin:'350px'})
 pages.forEach(d=>observer.observe(d))
 resize=new ResizeObserver(()=>{clearTimeout(timer);timer=setTimeout(refresh,180)})
 resize.observe(pages[0])
 ;(async()=>{
  const pdfjs=await import('./pdf.js')
  pdfjs.GlobalWorkerOptions.workerSrc='./worker.js'
  const open=src=>pdfjs.getDocument({url:src,wasmUrl:new URL('./wasm/',location.href).href,isEvalSupported:false}).promise
  try{doc=await open(url)}catch(err){if(!['qilin','growth','road'].includes(id)||url===id+'.pdf')throw err;doc=await open(id+'.pdf')}
  if(stopped){doc.destroy();return}
  refresh()
 })().catch(e=>console.warn('使用备用预览',e))
}

