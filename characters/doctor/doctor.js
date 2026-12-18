// Доктор Безумов — анимация персонажа для motion.py (кадр за кадром, детерминированно).
// Вставь doctor.svg.part в <svg viewBox="0 0 1080 1920"><g id="docPos">…</g></svg>,
// затем каждый кадр: Doctor.update(t, {v, laugh, x, y, s, look, hidden}).
//   v     — громкость голоса 0..1 в этом кадре (lipsync.py) → рот, брови, кивки
//   laugh — true во время смеха → тряска, широкий рот, брови домиком
//   x,y,s — где стоит (центр верха головы ~ x, y) и масштаб; look — взгляд −20..20
window.Doctor = (function(){
  const $ = id => document.getElementById(id);
  const cl = (x,a=0,b=1)=>Math.max(a,Math.min(b,x));
  function update(t, o={}){
    const v=o.v||0, lau=!!o.laugh, s=o.s??1, x=o.x??540, y=o.y??470;
    const hs = lau ? Math.sin(t*40)*4 : 0;
    $('docPos').setAttribute('transform', `translate(${x-300*s+hs} ${y+(o.hidden?3000:0)}) scale(${s})`);
    const hr = Math.sin(t*2)*2 + v*3 + (lau?Math.sin(t*25)*4:0);
    $('head').setAttribute('transform', `rotate(${hr} 300 480)`);
    const m = lau ? 0.55+0.35*Math.abs(Math.sin(t*22)) : cl(v*1.15);
    $('mouthIn').setAttribute('d', `M-50 0 C -28 0 28 0 50 0 C 42 ${8+64*m} -42 ${8+64*m} -50 0 Z`);
    $('teeth').setAttribute('opacity', m>0.12?1:0);
    const bl = ((t%3.3)<0.14)?1:0; $('lidL').setAttribute('height', bl*85); $('lidR').setAttribute('height', bl*85);
    const look = o.look ?? Math.sin(t*0.9)*9;
    $('pupils').setAttribute('transform', `translate(${look} ${Math.sin(t*0.6)*3})`);
    const by = -6*v-(lau?8:0);
    $('browL').setAttribute('transform', `translate(0 ${by}) rotate(${lau?-6:0} 247 277)`);
    $('browR').setAttribute('transform', `translate(0 ${by}) rotate(${lau?6:0} 353 277)`);
    // скрещённые руки: дыхание + на ударных словах плечи чуть приподнимаются
    const lift = o.gesture ?? cl((v-0.45)*2.5);
    $('arm').setAttribute('transform', `translate(0 ${Math.sin(t*1.7)*2.5 - lift*5 + (lau?Math.sin(t*20)*2:0)})`);
    return {look, shake:hs};
  }
  return {update};
})();
