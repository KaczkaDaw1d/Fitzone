import React, { createContext, useContext, useEffect, useState } from 'react';
import { Dumbbell, Pause, Play } from 'lucide-react';

const Motion = createContext(null);
const preferenceKey = 'fitzone-background-motion';

function Barbell() {
  return <svg viewBox="0 0 320 160" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" focusable="false">
    <path d="M18 76h15m44 0h166m44 0h15M18 84h15m44 0h166m44 0h15"/>
    <rect x="33" y="45" width="19" height="70" rx="5"/><rect x="53" y="25" width="24" height="110" rx="5"/>
    <rect x="243" y="25" width="24" height="110" rx="5"/><rect x="268" y="45" width="19" height="70" rx="5"/>
    <path d="M115 76v8m12-8v8m12-8v8m12-8v8m12-8v8m12-8v8m12-8v8m12-8v8"/>
  </svg>;
}

export function AtmosphereProvider({ children }) {
  const [paused, setPaused] = useState(() => {
    try { return localStorage.getItem(preferenceKey) === 'off'; } catch { return false; }
  });
  const [reduced, setReduced] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  useEffect(() => {
    const query = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => setReduced(query.matches);
    query.addEventListener('change', update);
    const sync = event => { if (event.key === preferenceKey) setPaused(event.newValue === 'off'); };
    window.addEventListener('storage', sync);
    return () => { query.removeEventListener('change', update); window.removeEventListener('storage', sync); };
  }, []);
  function toggle() {
    const next = !paused;
    setPaused(next);
    try { localStorage.setItem(preferenceKey, next ? 'off' : 'on'); } catch { /* The control also works without storage. */ }
  }
  const stopped = paused || reduced;
  return <Motion.Provider value={{ stopped, reduced, toggle }}>
    <div className="ambient-weights" aria-hidden="true" data-paused={stopped}>
      <div className="ambient-grain"/>
      <div className="ambient-weight weight-one"><Barbell/></div>
      <div className="ambient-weight weight-two"><Dumbbell strokeWidth={.7}/></div>
      <div className="ambient-weight weight-three"><Dumbbell strokeWidth={.65}/></div>
      <div className="ambient-weight weight-four"><Barbell/></div>
      <div className="ambient-weight weight-five"><Barbell/></div>
    </div>
    {children}
  </Motion.Provider>;
}

export function MotionToggle() {
  const { stopped, reduced, toggle } = useContext(Motion);
  return <button type="button" className="motion-toggle" onClick={toggle} disabled={reduced} aria-pressed={!stopped}
    title={reduced ? 'Animacje wyłączone zgodnie z ustawieniami ograniczenia ruchu w systemie' : undefined}>
    {stopped ? <Play size={13}/> : <Pause size={13}/>}{reduced ? 'Ruch ograniczony' : stopped ? 'Włącz ruch tła' : 'Wstrzymaj ruch tła'}
  </button>;
}

