/** Match an explicitly configured preview device scale, never supersample by accident.
 * Givemotion uses Emulation.setDeviceMetricsOverride with deviceScaleFactor=scale.
 * This changes only the drawing buffer; logical CSS canvas size is unchanged.
 */
export function configureResolution(renderer,width,height,deviceScale=1,maxScale=1){
 if(!renderer||typeof renderer.setPixelRatio!=='function'||typeof renderer.setSize!=='function')throw Error('renderer missing');
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1)throw Error('bad dimensions');
 if(!Number.isFinite(deviceScale)||deviceScale<.25||deviceScale>4||!Number.isFinite(maxScale)||maxScale<.25||maxScale>1)throw Error('bad scale');
 const ratio=Math.min(1,deviceScale,maxScale);
 renderer.setPixelRatio(ratio);renderer.setSize(width,height,true);
 return {ratio,logical:[width,height],drawing:[Math.floor(width*ratio),Math.floor(height*ratio)]};
}
