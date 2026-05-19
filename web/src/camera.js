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

export function captureFrame(videoEl) {
  const off = document.createElement("canvas");
  off.width = videoEl.videoWidth || 640;
  off.height = videoEl.videoHeight || 480;
  const ctx = off.getContext("2d");
  ctx.drawImage(videoEl, 0, 0);
  const data = ctx.getImageData(0, 0, off.width, off.height);
  return { pixels: data.data, w: off.width, h: off.height };
}
