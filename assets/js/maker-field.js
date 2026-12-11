/* Region navigation around the published EvaHexField; relationship graphs use Cytoscape. */
(function(){
 window.MakerRegionField=function(canvas,regions,color,selectRegion){
  const overview=document.createElement('section');overview.className='maker-hex-overview eu-shell';overview.setAttribute('aria-label','Knife-making regions');
  overview.innerHTML='<div class="field-heading"><h2>REGION FIELD <span lang="ja">// 産地一覧</span></h2><button type="button" class="eu-btn" data-field-motion aria-pressed="false">Animate field</button></div><div class="hex-region-surface"><div data-eva-hex aria-hidden="true"></div><div class="hex-region-grid"></div></div><button class="eu-btn hex-show-regions" type="button" aria-expanded="false">Show all '+regions.length+' regions</button>';
  const grid=overview.querySelector('.hex-region-grid');
  regions.forEach((region,i)=>{const countLabel=region.nodes.length+' '+(region.nodes.length===1?'maker':'makers');const button=document.createElement('button');button.type='button';button.className='hex-region';button.style.setProperty('--region-color',color(region.id));button.dataset.region=region.id;if(i>=6)button.dataset.secondary='true';button.setAttribute('aria-label','Explore '+region.name+' — '+countLabel);
   const body=document.createElement('span');body.className='hex-region-body';const code=document.createElement('small');code.textContent=String(i+1).padStart(2,'0')+' / '+region.location;const name=document.createElement('strong');name.textContent=region.name;const count=document.createElement('span');count.textContent=countLabel;body.append(code,name,count);button.append(body);button.onclick=()=>selectRegion(region.id);grid.append(button);
  });
  const more=overview.querySelector('.hex-show-regions');more.onclick=()=>{const expanded=overview.classList.toggle('is-expanded');more.setAttribute('aria-expanded',String(expanded));more.textContent=expanded?'Show fewer regions':'Show all '+regions.length+' regions';};
  const stage=document.createElement('div');stage.className='map-stage';stage.dataset.view='network';canvas.before(overview,stage);stage.append(canvas);canvas.tabIndex=0;
  let cy,region='';
  stage.addEventListener('keydown',event=>{if(event.target!==canvas||!cy)return;const move={ArrowLeft:[80,0],ArrowRight:[-80,0],ArrowUp:[0,80],ArrowDown:[0,-80]}[event.key];if(move){event.preventDefault();cy.panBy({x:move[0],y:move[1]});}});
  function show(map,selected){region=selected;overview.hidden=!map||!!region;stage.hidden=!map||!region;}
  // Load the real component only after its host exists; navigation works without it.
  const script=document.createElement('script');script.src=document.querySelector('[data-maker-explorer]').dataset.fieldBundle;script.defer=true;document.head.append(script);
  return {stage,show,bind(instance,selected){cy=instance;region=selected;show(true,region);},overview(){show(true,'');},sync(){},fit(){if(cy&&region){cy.resize();cy.fit(cy.elements(),45);if(cy.zoom()>1.15){cy.zoom(1.15);cy.center();}}}};
 };
})();
