import { continueRender, delayRender } from "remotion";

// The app's typefaces (ADR 0010), loaded from the same CDN the frontend uses; system fonts if offline.
const CDN = "https://cdn.prod.website-files.com/663002023d3d42ffa6937084/";
const faces: [string, string, string][] = [
  ["Plain", "67d230ac0aeb3e103c710adf_Plain-Extrabold.woff2", "700"],
  ["Saans", "67d328e781f32cc75a965c67_SaansRegular.woff2", "400"],
  ["Saans", "67d22f2698ffe40b0722918c_SaansMedium.woff2", "500"],
  ["Saans", "67d44757a54e8a0fa27d40e1_SaansSemiBold.woff2", "600"],
];

const handle = delayRender("fonts");
Promise.all(
  faces.map(([family, file, weight]) =>
    new FontFace(family, `url(${CDN}${file}) format("woff2")`, { weight })
      .load()
      .then((f) => document.fonts.add(f))
      .catch(() => undefined),
  ),
).then(() => continueRender(handle));

export const DISPLAY = '"Plain", "Saans", system-ui, sans-serif';
export const SANS = '"Saans", system-ui, -apple-system, sans-serif';
export const MONO = 'Menlo, "SF Mono", monospace';
