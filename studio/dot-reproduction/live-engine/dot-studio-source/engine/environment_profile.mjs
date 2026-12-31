// Explicit resolution selection: preview-only opt-in; never reduce a release map.
export function environmentMapOptions(profile='release',previewEvidence=false){
  if(!['release','preview'].includes(profile))throw new Error('Unknown render profile');
  if(typeof previewEvidence!=='boolean')throw new Error('Preview evidence flag must be boolean');
  return Object.freeze({size: profile==='preview'&&previewEvidence ? 128 : 256});
}
