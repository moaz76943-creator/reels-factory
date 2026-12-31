// Paint isolation: visibility inheritance can be overridden by descendants.
// A scene that isn't selected must have no layout/paint subtree.
export class SceneIsolation {
  constructor(scenes) {
    this.scenes=Array.from(scenes);
    if (!this.scenes.length || new Set(this.scenes).size!==this.scenes.length)
      throw new Error('unique scene elements required');
    this.baseDisplays=new Map(this.scenes.map(s=>[s,s.style.display&&s.style.display!=='none'?s.style.display:'block']));
    this.active=null;
  }
  reset() {
    for(const s of this.scenes) {
      s.style.visibility='hidden';
      s.style.display='none';
    }
    this.active=null;
  }
  select(scene){
    if(!this.baseDisplays.has(scene))throw new Error('unknown scene');
    this.reset();
    scene.style.display=this.baseDisplays.get(scene);
    scene.style.visibility='visible';
    this.active=scene;
  }
}
