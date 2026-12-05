/*
 * split-text.js: splits an element's text into characters and plays a
 * staggered entrance animation. Vanilla port of React Bits SplitText
 * (SplitText-JS-CSS). No React, no GSAP, no build step: CSS keyframes do
 * the motion and IntersectionObserver does the scroll trigger.
 *
 * Load as a classic script (with split-text.css), then:
 *   var st = window.splitText(el, { delay: 50, duration: 1.25 });
 *   st.play();    // with trigger 'manual': start the entrance (once)
 *   st.destroy(); // puts the original text back
 *
 * Options (defaults match the original component):
 *   text         string   text to split (default: el.textContent)
 *   delay        50       ms between characters
 *   duration     1.25     seconds per character
 *   ease         null     CSS timing function (default: the effect's ease)
 *   effect       'rise'   rise | fade | blur | flip | pop | skew | wave
 *   staggerFrom  'start'  start | end | center | edges | random | <index>
 *   trigger      'view'   view (plays on scroll into view, once) | load |
 *                         manual (waits for the handle's play())
 *   threshold    0.1      plays when the top passes (1 - threshold) of the viewport...
 *   rootMargin   '-100px' ...offset by this (px, %, em, rem)
 *   textAlign    'center'
 *   onComplete   fn       called once, after the last character lands
 *
 * With prefers-reduced-motion: reduce, the text is left as-is (not split, no
 * motion) and onComplete fires right away.
 *
 * Not ported: word and line splitting, masks, custom GSAP from/to vars,
 * hover effects, loop, click/hover retriggers, and accent color.
 */
(function () {
  'use strict';

  // GSAP eases as CSS timing functions.
  var EFFECTS = {
    rise: { ease: 'cubic-bezier(0.33, 1, 0.68, 1)', clip: true },   // power3.out
    fade: { ease: 'cubic-bezier(0.45, 0, 0.55, 1)', clip: true },   // power2.inOut
    blur: { ease: 'cubic-bezier(0.5, 1, 0.89, 1)' },                // power2.out
    flip: { ease: 'cubic-bezier(0.33, 1, 0.68, 1)' },               // power3.out
    pop:  { ease: 'cubic-bezier(0.34, 1.6, 0.64, 1)' },             // back.out(1.6)
    skew: { ease: 'cubic-bezier(0.16, 1, 0.3, 1)' },                // expo.out
    wave: { ease: null }                                            // custom, below
  };

  // The original's wave ease overshoots past 1, so it is sampled into linear().
  function waveEase() {
    if (!(window.CSS && CSS.supports && CSS.supports('animation-timing-function', 'linear(0, 1)'))) {
      return EFFECTS.skew.ease;
    }
    var pts = [];
    for (var i = 0; i <= 40; i++) {
      var t = i / 40;
      pts.push((1 - Math.cos(t * Math.PI * 1.5) * Math.pow(1 - t, 1.2)).toFixed(4));
    }
    return 'linear(' + pts.join(', ') + ')';
  }

  function reducedMotion() {
    return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  // Grapheme clusters, so emoji and accented letters stay whole.
  function graphemes(str) {
    if (typeof Intl !== 'undefined' && Intl.Segmenter) {
      var out = [];
      var it = new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(str);
      for (var s of it) out.push(s.segment);
      return out;
    }
    return Array.from(str);
  }

  // Delay order for each index, like gsap.utils.distribute({ from }).
  function orderFor(n, from) {
    var mid = (n - 1) / 2;
    var shuffled = null;
    if (from === 'random') {
      shuffled = [];
      for (var k = 0; k < n; k++) shuffled.push(k);
      for (var j = n - 1; j > 0; j--) {
        var r = Math.floor(Math.random() * (j + 1));
        var tmp = shuffled[j]; shuffled[j] = shuffled[r]; shuffled[r] = tmp;
      }
    }
    return function (i) {
      if (typeof from === 'number') return Math.abs(i - from);
      switch (from) {
        case 'end': return n - 1 - i;
        case 'center': return Math.abs(i - mid);
        case 'edges': return mid - Math.abs(i - mid);
        case 'random': return shuffled[i];
        default: return i;
      }
    };
  }

  // Bottom inset for the observer: the original starts at
  // "top (1 - threshold)*100% + rootMargin" of the viewport.
  function bottomInset(el, threshold, rootMargin) {
    var vh = window.innerHeight || document.documentElement.clientHeight;
    var m = /^(-?\d+(?:\.\d+)?)(px|em|rem|%)?$/.exec(String(rootMargin).trim());
    var v = m ? parseFloat(m[1]) : 0;
    var unit = m ? m[2] || 'px' : 'px';
    var px = v;
    if (unit === '%') px = (v / 100) * vh;
    else if (unit === 'em') px = v * (parseFloat(getComputedStyle(el).fontSize) || 16);
    else if (unit === 'rem') px = v * (parseFloat(getComputedStyle(document.documentElement).fontSize) || 16);
    // Start line sits at vh*(1 - threshold) + px from the top; inset = vh - line.
    return -(threshold * vh - px);
  }

  function splitText(el, opts) {
    opts = opts || {};
    var text = opts.text != null ? String(opts.text) : el.textContent;
    var delay = opts.delay != null ? opts.delay : 50;
    var duration = opts.duration != null ? opts.duration : 1.25;
    var effect = EFFECTS[opts.effect] ? opts.effect : 'rise';
    var ease = opts.ease || (effect === 'wave' ? waveEase() : EFFECTS[effect].ease);
    var staggerFrom = opts.staggerFrom != null ? opts.staggerFrom : 'start';
    var trigger = opts.trigger || 'view';
    var threshold = opts.threshold != null ? opts.threshold : 0.1;
    var rootMargin = opts.rootMargin != null ? opts.rootMargin : '-100px';
    var onComplete = typeof opts.onComplete === 'function' ? opts.onComplete : null;

    var originalHTML = el.innerHTML;
    var observer = null;
    var done = false;
    var destroyed = false;

    function finish() {
      if (done) return;
      done = true;
      if (el.classList.contains('split-text')) el.classList.add('is-done');
      if (onComplete) onComplete();
    }

    el.style.textAlign = opts.textAlign || 'center';

    if (reducedMotion() || !text) {
      el.textContent = text;
      finish();
      return { play: function () { }, destroy: function () { el.innerHTML = originalHTML; el.style.textAlign = ''; } };
    }

    // Build: an sr-only copy for assistive tech, and an aria-hidden visual copy
    // with words kept nowrap so lines only break between words.
    el.textContent = '';
    el.classList.add('split-text', 'split-text--' + effect);
    if (EFFECTS[effect].clip) el.classList.add('split-text--clip');
    el.style.setProperty('--st-duration', duration + 's');
    el.style.setProperty('--st-ease', ease);

    var sr = document.createElement('span');
    sr.className = 'split-text__sr';
    sr.textContent = text;
    var visual = document.createElement('span');
    visual.setAttribute('aria-hidden', 'true');

    var chars = [];
    text.split(/(\s+)/).forEach(function (part) {
      if (!part) return;
      if (/^\s+$/.test(part)) { visual.appendChild(document.createTextNode(part)); return; }
      var word = document.createElement('span');
      word.className = 'split-word';
      graphemes(part).forEach(function (g) {
        var c = document.createElement('span');
        c.className = 'split-char';
        c.textContent = g;
        word.appendChild(c);
        chars.push(c);
      });
      visual.appendChild(word);
    });

    var order = orderFor(chars.length, staggerFrom);
    chars.forEach(function (c, i) { c.style.animationDelay = Math.round(order(i) * delay) + 'ms'; });

    el.appendChild(sr);
    el.appendChild(visual);

    var remaining = chars.length;
    function onEnd(e) {
      if (!e.target.classList || !e.target.classList.contains('split-char')) return;
      if (--remaining <= 0) {
        el.removeEventListener('animationend', onEnd);
        finish();
      }
    }
    el.addEventListener('animationend', onEnd);

    function play() {
      if (observer) { observer.disconnect(); observer = null; }
      el.classList.add('is-in');
    }

    if (trigger === 'manual') {
      // the caller starts it with the handle's play()
    } else if (trigger === 'load' || typeof IntersectionObserver === 'undefined') {
      play();
    } else {
      var inset = bottomInset(el, threshold, rootMargin);
      // The root reaches far above the viewport, so anything at or above the
      // start line counts, including a jump-scroll that skips right past it.
      observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) play();
        });
      }, { rootMargin: '100000px 0px ' + inset + 'px 0px', threshold: 0 });
      observer.observe(el);
    }

    return {
      play: function () { if (!destroyed && !done) play(); },
      destroy: function () {
        if (destroyed) return;
        destroyed = true;
        if (observer) observer.disconnect();
        el.removeEventListener('animationend', onEnd);
        el.classList.remove('split-text', 'split-text--' + effect, 'split-text--clip', 'is-in', 'is-done');
        el.style.removeProperty('--st-duration');
        el.style.removeProperty('--st-ease');
        el.style.textAlign = '';
        el.innerHTML = originalHTML;
      }
    };
  }

  window.splitText = splitText;
})();
