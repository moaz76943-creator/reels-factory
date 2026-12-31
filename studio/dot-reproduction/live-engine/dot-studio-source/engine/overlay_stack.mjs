// Use after setting title/tag text and loading fonts, on each changed layout.
// Coordinates are native design pixels within the common positioned parent.
export function placeOverlayStack(title, tag, {
  gap=18, maxWidth=940, left=70, right=70, bottom=480
}={}) {
  if (!title || !tag || title.parentElement !== tag.parentElement)
    throw new Error('title and tag must share a positioned parent');
  const parent=title.parentElement.getBoundingClientRect();
  const heading=title.getBoundingClientRect();
  const scale=parent.width/title.parentElement.clientWidth;
  if (!Number.isFinite(scale) || scale<=0 || heading.height<=0)
    throw new Error('overlay parent/title must have computed visible geometry');
  Object.assign(tag.style,{
    top:Math.ceil((heading.bottom-parent.top)/scale+gap)+'px',
    width:'max-content',maxWidth:Math.min(maxWidth,title.parentElement.clientWidth-left-right)+'px',
    right:'auto',left:'50%',transform:'translateX(-50%)'
  });
  return inspectOverlayStack(title,tag,{gap,left,right,bottom});
}

export function inspectOverlayStack(title,tag,{gap=18,left=70,right=70,bottom=480}={}) {
  const parent=title.parentElement.getBoundingClientRect();
  const scale=parent.width/title.parentElement.clientWidth;
  const a=title.getBoundingClientRect(), b=tag.getBoundingClientRect();
  const reasons=[];
  const distance=(b.top-a.bottom)/scale;
  if (tag.textContent.trim()) {
    if(distance<gap-.5) reasons.push('title_tag_gap');
    if((b.left-parent.left)/scale<left-.5 || (parent.right-b.right)/scale<right-.5)
      reasons.push('tag_horizontal_safe_area');
    if((b.bottom-parent.top)/scale>bottom+.5) reasons.push('tag_vertical_safe_area');
    if(tag.scrollWidth>tag.clientWidth+1) reasons.push('tag_text_overflow');
  }
  if(title.scrollWidth>title.clientWidth+1) reasons.push('title_text_overflow');
  return {pass:reasons.length===0,reasons,gap_px:distance,
          title_bottom_px:(a.bottom-parent.top)/scale,
          tag_bottom_px:(b.bottom-parent.top)/scale,
          tag_left_px:(b.left-parent.left)/scale,tag_right_px:(b.right-parent.left)/scale};
}
