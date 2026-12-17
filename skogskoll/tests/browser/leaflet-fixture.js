// This is an interaction stub, never a renderer or a tile client.
(() => {
  const bounds = {isValid:()=>true,pad(){return this;},getCenter:()=>[63.75,19.67]};
  const layer = (kind) => ({getBounds:()=>bounds,addTo(map) { if(kind !== 'tiles') { const mark=document.createElement('span'); mark.dataset.fixtureLayer=kind; mark.textContent='Syntetisk kartmarkering – ingen kartdata'; map.element.append(mark); this.mark=mark; } return this; }});
  window.L = {
    map(id) { return {element:document.getElementById(id),setView(){return this;},removeLayer(item){item.mark?.remove();},fitBounds(){return this;},invalidateSize(){}}; },
    circle:()=>layer('circle'),geoJSON:()=>layer('polygon'),tileLayer:()=>layer('tiles'),
  };
})();
