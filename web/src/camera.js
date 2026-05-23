export async function openCamera(videoEl) {
  const stream = await navigator.mediaDevices.getUserMedia({ video: true });
  videoEl.srcObject = stream;
  await videoEl.play();
  return stream;
}

export function stopCamera(stream) {
  if (!stream) return;
  stream.getTracks().forEach((t) => t.stop());
}

let _off = null;
let _ctx = null;

export function captureFrame(videoEl) {
  const w = videoEl.videoWidth || 640;
  const h = videoEl.videoHeight || 480;
  if (!_off) {
    _off = document.createElement("canvas");
    _ctx = _off.getContext("2d", { willReadFrequently: true });
  }
  if (_off.width !== w || _off.height !== h) {
    _off.width = w;
    _off.height = h;
  }
  _ctx.drawImage(videoEl, 0, 0);
  // getImageData allocates a fresh buffer each call. That's a browser API
  // constraint — we can't pool the underlying Uint8ClampedArray without
  // round-tripping through putImageData. Skip for now; the canvas + ctx
  // pooling is the bulk of the win (no DOM node churn, no GPU upload setup).
  const data = _ctx.getImageData(0, 0, w, h);
  return { pixels: data.data, w, h };
}
