/**
 * Deterministic cloth-panel kinematics, not a CFD or mass-spring simulation.
 * Approximate inextensibility of horizontal pleats by solving the corrugated
 * cross-section's arc length while the panel travels along a rail.
 * Keep this distinct from any claims about real thermal savings.
 */
const tau=2*Math.PI;
export function arcLength(width,amplitude,folds,samples=256){
 if(!Number.isFinite(width)||width<=0||!Number.isFinite(amplitude)||amplitude<0||
    !Number.isInteger(folds)||folds<1||!Number.isInteger(samples)||samples<32)throw Error('invalid panel geometry');
 let prevX=0,prevZ=0,total=0;
 for(let i=1;i<=samples;i++){
  const u=i/samples,x=width*u,z=amplitude*Math.sin(tau*folds*u);
  total+=Math.hypot(x-prevX,z-prevZ);prevX=x;prevZ=z;
 }
 return total;
}
export function pleatAmplitude(width,clothLength,folds,samples=256){
 if(!Number.isFinite(clothLength)||clothLength<width)throw Error('cloth cannot span rail');
 if(Math.abs(clothLength-width)<1e-9)return 0;
 let lo=0,hi=clothLength;
 for(let i=0;i<40;i++){
  const mid=(lo+hi)/2;
  if(arcLength(width,mid,folds,samples)>clothLength)hi=mid;else lo=mid;
 }
 return (lo+hi)/2;
}
export function panelMesh({width,height,clothLength,folds=5,cols=96,rows=32,railX=0,railY=0,side=1}){
 if(!Number.isFinite(height)||height<=0||!Number.isInteger(cols)||cols<folds*8||
    !Number.isInteger(rows)||rows<2||![1,-1].includes(side)||!Number.isFinite(railX+railY))throw Error('invalid mesh');
 const amplitude=pleatAmplitude(width,clothLength,folds,cols);
 const positions=new Float32Array((cols+1)*(rows+1)*3),uv=new Float32Array((cols+1)*(rows+1)*2);
 for(let y=0;y<=rows;y++)for(let x=0;x<=cols;x++){
  const u=x/cols,v=y/rows,i=y*(cols+1)+x;
  positions[i*3]=railX+side*width*u;
  positions[i*3+1]=railY-height*v;
  positions[i*3+2]=amplitude*Math.sin(tau*folds*u);
  uv[i*2]=u;uv[i*2+1]=1-v;
 }
 const indices=new Uint32Array(cols*rows*6);let n=0;
 for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
  const a=y*(cols+1)+x,b=a+1,c=a+cols+1,d=c+1;
  if(side===1)indices.set([a,c,b,b,c,d],n);else indices.set([a,b,c,b,d,c],n);
  n+=6;
 }
 return {positions,uv,indices,amplitude};
}
