// Match render framebuffer to actual capture scale, never upscale the master.
// Givemotion sets deviceScaleFactor for its lower-resolution preview.
export function configureFramebuffer(renderer, width, height, dpr = 1) {
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
    throw new Error("positive frame dimensions required");
  }
  const ratio = Number.isFinite(dpr) && dpr > 0 ? Math.min(1, dpr) : 1;
  renderer.setPixelRatio(ratio);
  renderer.setSize(width, height, false);
  return ratio;
}
