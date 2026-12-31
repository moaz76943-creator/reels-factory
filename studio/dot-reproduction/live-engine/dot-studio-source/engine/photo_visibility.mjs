/**
 * Stage visibility contract: an opaque, decoded full-screen photo may own the
 * frame. Skip 3D submission only in that state. Assumes caller approved the
 * photo's RGB opacity and overscan geometry; decoded-video blank QA is mandatory.
 */
export class PhotoVisibility {
  constructor(canvas, frames) {
    if (!canvas?.style || !frames || Object.keys(frames).length === 0) {
      throw new Error("canvas and photo frame registry required");
    }
    this.canvas = canvas;
    this.frames = frames;
    this.active = null;
    this.display = new Map(Object.values(frames).map(({element}) => [element, element.style.display === "none" ? "" : (element.style.display || "")]));
  }

  async preload() {
    await Promise.all(Object.values(this.frames).map(({element, opaqueRGB}) => {
      const image = element.querySelector("img");
      if (!opaqueRGB || !image) throw new Error("photo must be explicitly verified opaque RGB");
      return image.decode();
    }));
  }

  reset() {
    this.active = null;
    this.canvas.style.visibility = "visible";
    for (const {element} of Object.values(this.frames)) { element.style.visibility = "hidden"; element.style.display = "none"; }
  }

  select(name) {
    const entry = this.frames[name];
    if (!entry || !entry.opaqueRGB) throw new Error("unknown/unverified opaque photo");
    const {element} = entry;
    const image = element.querySelector("img");
    if (!image?.complete || image.naturalWidth <= 0 || image.naturalHeight <= 0) {
      throw new Error("photo not decoded/resident");
    }
    // No opacity or fractional mask on the owning parent; transforms must
    // retain overscan. Caller can animate children inside the opaque frame.
    if (element.style.opacity && Number(element.style.opacity) !== 1) {
      throw new Error("cannot hide 3D under fractional opacity");
    }
    for (const photo of Object.values(this.frames)) { photo.element.style.visibility = "hidden"; photo.element.style.display = "none"; }
    element.style.display = this.display.get(element);
    element.style.visibility = "visible";
    this.active = name;
    this.canvas.style.visibility = "hidden";
    return element;
  }

  draw3D(draw) {
    if (this.active !== null) return false;
    draw();
    return true;
  }
}
