// node constant_moment.js
// Independent scalar S[0,0] experiment on fixture 761. Lengths are in metres.
// Inputs are the stored doubles from fixtures.npz, ref.npz and allpair_native_single.npz.
"use strict";
const longStart = [0, 0];
const longEnd = [1.7453283658982616e-7, 0.00009999984769132877];
const shortStart = [1.7470726942656828e-7, 0.00010009984753919462];
const shortEnd = [2.2706412040808516e-7, 0.0001300998018518291];
const waveNumber = 300000;
const reference = [1.9597979156093616e-12, -8.251394586095155e-13];
const archivedFrame = [1.9598079296836036e-12, -8.251394586094492e-13];

function gaussLegendre(order) {
  const nodes = Array(order), weights = Array(order);
  for (let i = 0; i < Math.ceil(order / 2); i++) {
    let root = Math.cos(Math.PI * (i + 0.75) / (order + 0.5));
    let derivative;
    for (let iteration = 0; iteration < 12; iteration++) {
      let previous = 1, polynomial = root;
      for (let k = 2; k <= order; k++) {
        const next = ((2 * k - 1) * root * polynomial - (k - 1) * previous) / k;
        previous = polynomial;
        polynomial = next;
      }
      derivative = order * (root * polynomial - previous) / (root * root - 1);
      const step = polynomial / derivative;
      root -= step;
      if (Math.abs(step) < 2e-16) break;
    }
    nodes[i] = (1 - root) / 2;
    nodes[order - 1 - i] = (1 + root) / 2;
    weights[i] = weights[order - 1 - i] = 1 / ((1 - root * root) * derivative * derivative);
  }
  return {nodes, weights};
}

const angular = gaussLegendre(64);
const sine = angular.nodes.map(t => Math.sin(Math.PI * t));
function bessel(z) {
  let cosineIntegral = 0, sineIntegral = 0, tail = 0;
  const limit = Math.asinh(46 / z);
  for (let i = 0; i < sine.length; i++) {
    const weight = angular.weights[i];
    cosineIntegral += weight * Math.cos(z * sine[i]);
    sineIntegral += weight * Math.sin(z * sine[i]);
    tail += weight * Math.exp(-z * Math.sinh(limit * angular.nodes[i]));
  }
  return {j0: cosineIntegral, y0: sineIntegral - 2 / Math.PI * tail * limit};
}

function difference(a, b) { return [a[0] - b[0], a[1] - b[1]]; }
const innerEdge = difference(longEnd, longStart), outerEdge = difference(shortEnd, shortStart);
const length = Math.hypot(...innerEdge), outerLength = Math.hypot(...outerEdge);
const kl = waveNumber * length;
function localFrame(p) {
  return [(p[0] * innerEdge[0] + p[1] * innerEdge[1]) / length ** 2,
          (p[1] * innerEdge[0] - p[0] * innerEdge[1]) / length ** 2];
}
const [foot0, height0] = localFrame(difference(shortStart, longStart));
const [footSlope, heightSlope] = localFrame(outerEdge);

// Exact integral of the truncated logarithmic term in the source parameter.
// lo and hi are signed tangential coordinates divided by the long-panel length.
function analyticTerm(foot, height) {
  const lo = -foot, hi = 1 - foot, d2 = height * height;
  const angle = Math.atan2(Math.abs(height), d2 + lo * hi);
  const c2 = hi - lo - Math.abs(height) * angle;
  const c4 = (hi ** 3 - lo ** 3) / 3 - d2 * c2;
  const c6 = (hi ** 5 - lo ** 5) / 5 - d2 * c4;
  function logMoment(n, c) {
    const upper = hi ** (n + 1) * Math.log(length ** 2 * (hi ** 2 + d2));
    const lower = lo ** (n + 1) * Math.log(length ** 2 * (lo ** 2 + d2));
    return (upper - lower - 2 * c) / (n + 1);
  }
  const b0 = logMoment(0, c2), b2 = logMoment(2, c4), b4 = logMoment(4, c6);
  return (b0 - kl ** 2 / 4 * (b2 + d2 * b0)
          + kl ** 4 / 64 * (b4 + 2 * d2 * b2 + d2 ** 2 * b0)) / (4 * Math.PI);
}

function scalarMoment(intervals, innerOrder) {
  const outer = gaussLegendre(16), inner = gaussLegendre(innerOrder);
  let real = 0, imag = 0, analytic = 0;
  for (let interval = 0; interval < intervals; interval++) {
    for (let j = 0; j < outer.nodes.length; j++) {
      const x = (interval + outer.nodes[j]) / intervals;
      const weight = outer.weights[j] / intervals;
      const foot = foot0 + x * footSlope, height = height0 + x * heightSlope;
      const part = analyticTerm(foot, height);
      let realInner = part, imagInner = 0;
      const split = foot > 0 && foot < 1 ? foot : 0.5;
      for (const [start, width] of [[0, split], [split, 1 - split]]) {
        for (let i = 0; i < inner.nodes.length; i++) {
          const radius = Math.hypot(start + width * inner.nodes[i] - foot, height);
          const z = kl * radius, z2 = z * z, w = inner.weights[i] * width;
          const {j0, y0} = bessel(z);
          const logTerm = (1 - z2 / 4 + z2 * z2 / 64) * Math.log((radius * length) ** 2);
          realInner += w * (y0 / 4 - logTerm / (4 * Math.PI));
          imagInner += w * j0 / 4;
        }
      }
      analytic += weight * part;
      real += weight * realInner;
      imag += weight * imagInner;
    }
  }
  const scale = outerLength * length;
  return {real: real * scale, imag: imag * scale, analytic: analytic * scale};
}

function relativeError(real, imag) {
  return Math.hypot(real - reference[0], imag - reference[1]) / Math.hypot(...reference);
}

const control = bessel(1);
if (Math.abs(control.j0 - 0.7651976865579666) > 2e-15 ||
    Math.abs(control.y0 - 0.08825696421567696) > 2e-15) throw Error("Bessel control failed");

console.log("Archived all-frame relative error", relativeError(...archivedFrame));
console.log("Outer intervals, inner nodes per half, relative error, |analytic| / |reference|");
for (const intervals of [1, 2, 4, 8, 16]) {
  for (const innerOrder of [16, 32]) {
    const result = scalarMoment(intervals, innerOrder);
    console.log(intervals, innerOrder, relativeError(result.real, result.imag).toExponential(3),
                (Math.abs(result.analytic) / Math.hypot(...reference)).toExponential(3));
  }
}
