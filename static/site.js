const $=s=>document.querySelector(s);let cars=[],index=0;
const stage=$('#stage'), controls=$('#controls'), dialog=$('#zoom');
function draw(){stage.replaceChildren();$('#detail').replaceChildren();if(!cars.length){let p=document.createElement('p');p.textContent='Aktuell sind keine Fahrzeugangebote online. Schauen Sie gerne wieder vorbei!';stage.append(p);controls.hidden=true;return;}let n=cars.length,car=cars[index];controls.hidden=false;$('#count').textContent=String(index+1).padStart(2,'0')+' / '+String(n).padStart(2,'0');$('#prev').disabled=$('#next').disabled=n<2;
for(let offset of [-1,0,1]){if(n===1&&offset!==0&&car.status!=='demo'){stage.append(document.createElement('div'));continue;}let c=cars[(index+offset+n)%n],b=document.createElement('button');b.type='button';b.className='slide '+(offset===0?'current':'side')+(n===1&&offset!==0?' ghost':'');if(c.status==='demo')b.dataset.crop='none';b.setAttribute('aria-label',offset===0?c.title+' – Karte vergrößern':offset<0?'Vorheriges Fahrzeug':'Nächstes Fahrzeug');let im=document.createElement('img');im.src=c.image;im.alt=c.title;im.draggable=false;b.append(im);if(n===1&&offset!==0){b.disabled=true;b.setAttribute('aria-hidden','true');}else b.onclick=()=>offset===0?zoom(c):move(offset);stage.append(b)}
let title=document.createElement('strong');title.textContent=car.title;$('#detail').append(title);if(car.status==='demo'){let t=document.createElement('span');t.className='demo';t.textContent='Designvorschau · kein Live-Angebot';$('#detail').append(t)}if(car.url){let a=document.createElement('a');a.href=car.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Fahrzeugdetails ansehen ↗';$('#detail').append(a)}}
// Slide, scale and fade the existing three-card layout in the requested direction.
let moving=false;
const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
function snapshot(el){
    const r=el.getBoundingClientRect(), c=getComputedStyle(el);
    return {el,r,opacity:Number(c.opacity),transform:c.transform==='none'?'':c.transform};
}
function move(d){
    if(cars.length<2 || moving) return;
    if(motion.matches || !Element.prototype.animate){
        index=(index+d+cars.length)%cars.length;draw();return;
    }
    const before=[...stage.querySelectorAll('.slide')].map(snapshot);
    const restoreFocus=stage.contains(document.activeElement);
    index=(index+d+cars.length)%cars.length;
    draw();
    const after=[...stage.querySelectorAll('.slide')].map(snapshot);
    if(restoreFocus) stage.querySelector('.current')?.focus({preventScroll:true});
    if(before.length!==3 || after.length!==3 || !after[1].r.width) return;
    moving=true;
    const options={duration:460,easing:'cubic-bezier(.22,.75,.22,1)',fill:'none'};
    const cx=r=>r.left+r.width/2, cy=r=>r.top+r.height/2;
    const animations=[];
    const step=cx(after[2].r)-cx(after[1].r);
    after.forEach((dest,i)=>{
        const source=before[i+d];
        const x=source?cx(source.r)-cx(dest.r):d*step;
        const y=source?cy(source.r)-cy(dest.r):0;
        const scale=source?source.r.width/dest.r.width:0.94;
        const base=dest.transform;
        animations.push(dest.el.animate([
            {transform:`translate(${x}px,${y}px) scale(${scale}) ${base}`,opacity:source?source.opacity:0},
            {transform:base||'none',opacity:dest.opacity}
        ],options));
    });
    // The disappearing outer card continues offstage instead of vanishing abruptly.
    const exit=before[d>0?0:2];
    const bounds=stage.getBoundingClientRect();
    if(getComputedStyle(stage).position==='static') stage.style.position='relative';
    const ghost=exit.el.cloneNode(true);
    ghost.disabled=true;ghost.tabIndex=-1;ghost.setAttribute('aria-hidden','true');
    Object.assign(ghost.style,{position:'absolute',left:`${exit.r.left-bounds.left-stage.clientLeft}px`,top:`${exit.r.top-bounds.top-stage.clientTop}px`,width:`${exit.r.width}px`,height:`${exit.r.height}px`,margin:'0',transform:'none',opacity:String(exit.opacity),pointerEvents:'none',zIndex:'0',gridColumn:'auto',transition:'none'});
    stage.append(ghost);
    animations.push(ghost.animate([
        {transform:'translateX(0) scale(1)',opacity:exit.opacity},
        {transform:`translateX(${-d*step}px) scale(.94)`,opacity:0}
    ],options));
    Promise.allSettled(animations.map(a=>a.finished)).then(()=>{
        ghost.remove();moving=false;
    });
}
function zoom(c){$('#zoomimg').dataset.crop=c.status==='demo'?'none':'frame';$('#zoomimg').src=c.image;$('#zoomimg').alt=c.title;dialog.showModal()}
$('#prev').onclick=()=>move(-1);$('#next').onclick=()=>move(1);$('.close').onclick=()=>dialog.close();dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});$('.carousel').addEventListener('keydown',e=>{if(e.key==='ArrowLeft')move(-1);if(e.key==='ArrowRight')move(1)});let start=0;stage.addEventListener('touchstart',e=>start=e.changedTouches[0].clientX,{passive:true});stage.addEventListener('touchend',e=>{let delta=e.changedTouches[0].clientX-start;if(Math.abs(delta)>45)move(delta>0?-1:1)},{passive:true});fetch('/api/cars',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{cars=data;draw()}).catch(()=>{stage.textContent='Die Angebote konnten nicht geladen werden. Bitte versuchen Sie es erneut.'});
