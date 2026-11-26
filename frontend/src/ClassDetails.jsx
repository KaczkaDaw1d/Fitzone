import React, { useEffect, useRef } from 'react';
import { CalendarDays, Clock3, MapPin, UserRound, X } from 'lucide-react';

export default function ClassDetails({ gymClass, onClose }) {
  const dialog = useRef(null);
  useEffect(() => {
    const element = dialog.current;
    const opener = document.activeElement;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    element.showModal();
    return () => {
      element.close();
      document.body.style.overflow = overflow;
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    };
  }, []);
  const when = new Intl.DateTimeFormat('pl-PL', { timeZone: 'Europe/Warsaw', weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }).format(new Date(gymClass.starts_at));
  return <dialog ref={dialog} className="class-description-modal" aria-labelledby="class-description-title" aria-describedby="class-description-text"
    onCancel={event => { event.preventDefault(); onClose(); }} onClick={event => { if (event.target === event.currentTarget) onClose(); }}>
    <div className="class-description-content"><button type="button" className="icon-button class-description-close" onClick={onClose} aria-label="Zamknij opis zajęć" autoFocus><X size={22}/></button>
      <span className="eyebrow muted">{gymClass.category}</span><h2 id="class-description-title">{gymClass.name}<span>.</span></h2>
      <p id="class-description-text" className="class-description-text">{gymClass.description || 'Szczegóły tych zajęć poznasz u prowadzącego.'}</p>
      <ul className="class-description-facts"><li><CalendarDays size={17}/><span>{when}</span></li><li><Clock3 size={17}/><span>{gymClass.duration} minut</span></li><li><UserRound size={17}/><span>Prowadzący: {gymClass.trainer}</span></li><li><MapPin size={17}/><span>{gymClass.location.name}<small>{gymClass.location.address}</small></span></li></ul>
      <p className="class-description-hint">Aby zarezerwować miejsce, zamknij opis i wybierz „Zapisz się” przy zajęciach.</p>
      <button type="button" className="button lime" onClick={onClose}>Wróć do grafiku</button>
    </div>
  </dialog>;
}

