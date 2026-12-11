import React from 'react';
import { createRoot } from 'react-dom/client';
import { EvaHexField } from './evangelion/hex-field';
const host=document.querySelector('[data-eva-hex]');
if(host){
 const root=createRoot(host);
 const draw=(animate=false)=>root.render(<EvaHexField mode="operation" intensity={45} label={false} bands={false} frame={false} interactive={false} animate={animate} ariaLabel="Decorative hexagonal field"/>);
 draw();
 const button=document.querySelector<HTMLButtonElement>('[data-field-motion]');
 button?.addEventListener('click',()=>{const active=button.getAttribute('aria-pressed')!=='true';button.setAttribute('aria-pressed',String(active));button.textContent=active?'Pause field':'Animate field';draw(active);});
}
