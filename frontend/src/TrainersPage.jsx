import React, { useEffect, useState } from 'react';
import { ArrowUpRight, CalendarDays, Check, Clock3, LoaderCircle, MapPin, UserRound } from 'lucide-react';
import { Link } from './navigation';

const dayKey = value => new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Warsaw' }).format(new Date(value));
const formatDate = value => new Intl.DateTimeFormat('pl-PL', { timeZone: 'Europe/Warsaw', weekday: 'long', day: 'numeric', month: 'long' }).format(new Date(value));
const time = value => new Intl.DateTimeFormat('pl-PL', { timeZone: 'Europe/Warsaw', hour: '2-digit', minute: '2-digit' }).format(new Date(value));

export default function TrainersPage({ api, user, openAuth, onBooked }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const [booking, setBooking] = useState(false);
  const [result, setResult] = useState(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let stopped = false;
    api('trainers/').then(value => { if (!stopped) { setData(value); setError(''); } })
      .catch(error => { if (!stopped) setError(error.message); });
    return () => { stopped = true; };
  }, [api, user?.id, reload]);

  async function reserve(slotId) {
    if (!user) return openAuth({ type: 'consultation' });
    setBooking(true); setResult(null);
    try {
      await api(`consultation-slots/${slotId}/reserve/`, { method: 'POST' });
      setResult({ success: true, text: 'Termin zarezerwowany! Szczegóły znajdziesz w Moim koncie.' });
      setSelected(null); setReload(current => current + 1);
      await onBooked().catch(() => {});
    } catch (error) {
      setResult({ success: false, text: error.message });
      setReload(current => current + 1);
    } finally { setBooking(false); }
  }

  return <section className="section section-width trainers-section">
    <div className="section-heading"><div><div className="eyebrow muted">DOBRA EKIPA. TWÓJ KIERUNEK.</div><h1>Poznaj swoich trenerów<span>.</span></h1></div><p>Siła, kondycja, swoboda ruchu.<br/>Znajdź osobę, z którą zrobisz pierwszy krok.</p></div>
    <div className="consultation-intro"><CalendarDays size={26}/><div><h2>Zacznij od rozmowy</h2><p>Bezpłatna konsultacja trwa 30 minut. Porozmawiacie o Twoich celach i możliwościach treningu indywidualnego. Wybierz trenera oraz termin w klubie — wystarczy konto, karnet nie jest wymagany.</p></div><span className="consultation-badge">30 MIN · 0 ZŁ</span></div>
    <p className="demo-note trainer-disclaimer">Profile, doświadczenie i kwalifikacje są fikcyjne, przygotowane do projektu edukacyjnego. Zdjęcia Pexels są ilustracyjne i nie przedstawiają opisanych osób.</p>
    {error && <div className="form-error" role="alert">{error} <button className="text-link" onClick={() => setReload(current => current + 1)}>Spróbuj ponownie</button></div>}
    {!data && !error && <div className="loading" role="status"><LoaderCircle className="spin"/> Ładujemy trenerów i wolne terminy…</div>}
    {result && <div className={result.success ? 'form-success consultation-result' : 'form-error consultation-result'} role={result.success ? 'status' : 'alert'}>{result.text}{result.success && <Link className="text-link" href="/konto">Przejdź do konta <ArrowUpRight size={17}/></Link>}</div>}
    <div className="trainers-grid">{data?.trainers.map(trainer => <TrainerCard key={trainer.id} trainer={trainer} slots={data.slots.filter(slot => slot.trainer === trainer.id)}
      expanded={selected === trainer.id} disabled={booking} onToggle={() => { setSelected(selected === trainer.id ? null : trainer.id); setResult(null); }} onReserve={reserve} user={user}/>)}</div>
    {data && !data.trainers.length && <p className="muted">Profile trenerów pojawią się wkrótce.</p>}
  </section>;
}

function TrainerCard({ trainer, slots, expanded, disabled, onToggle, onReserve, user }) {
  const [imageFailed, setImageFailed] = useState(false);
  const [day, setDay] = useState('');
  const [chosen, setChosen] = useState('');
  const available = slots.filter(slot => slot.available);
  const days = [...new Set(available.map(slot => dayKey(slot.starts_at)))];
  const selectedDay = days.includes(day) ? day : days[0] || '';
  const times = available.filter(slot => dayKey(slot.starts_at) === selectedDay);
  const slot = times.find(slot => String(slot.id) === chosen);

  return <article className="trainer-card">
    <div className="trainer-photo">{imageFailed ? <div className="trainer-photo-fallback"><UserRound size={64}/><span>Zdjęcie ilustracyjne</span></div> : <img src={trainer.photo_url} alt="Zdjęcie ilustracyjne prowadzenia treningu personalnego" style={{ objectPosition: ({ 'anna-nowak': 'center 40%', 'michal-wojcik': 'center top', 'julia-kowalska': 'center 40%', 'tomasz-zielinski': 'center 30%' })[trainer.slug] || 'center 30%' }} loading="lazy" width="800" height="600" referrerPolicy="no-referrer" onError={() => setImageFailed(true)}/>}
      <span className="trainer-experience">{trainer.experience_years} lat doświadczenia</span></div>
    <div className="trainer-body"><span className="eyebrow muted">{trainer.specialty}</span><h2>{trainer.name}</h2><p className="trainer-location"><MapPin size={15}/>{trainer.location.name}</p><p className="trainer-bio">{trainer.bio}</p>
      <h3>Przykładowe kwalifikacje</h3><ul className="trainer-qualifications">{trainer.qualifications.map(item => <li key={item}><Check size={15}/>{item}</li>)}</ul>
      <a className="trainer-photo-source" href={trainer.photo_source}>Zdjęcie ilustracyjne · Pexels <ArrowUpRight size={12}/></a>
      <button type="button" className="button lime consultation-toggle" aria-label={`Umów konsultację: ${trainer.name}`} aria-expanded={expanded} aria-controls={`consultation-${trainer.id}`} onClick={onToggle} disabled={disabled}>Umów konsultację <CalendarDays size={17}/></button>
      {expanded && <form id={`consultation-${trainer.id}`} className="consultation-form" onSubmit={event => { event.preventDefault(); if (slot && !disabled) onReserve(slot.id); }}>
        <h3>Wybierz termin konsultacji</h3>
        {days.length ? <><label htmlFor={`day-${trainer.id}`}>Dzień<select id={`day-${trainer.id}`} value={selectedDay} disabled={disabled} onChange={event => { setDay(event.target.value); setChosen(''); }}>{days.map(day => <option key={day} value={day}>{formatDate(day + 'T12:00:00')}</option>)}</select></label>
          <label htmlFor={`time-${trainer.id}`}>Godzina<select id={`time-${trainer.id}`} value={slot ? chosen : ''} disabled={disabled} required onChange={event => setChosen(event.target.value)}><option value="">Wybierz godzinę</option>{times.map(slot => <option key={slot.id} value={slot.id}>{time(slot.starts_at)} · {slot.duration} min</option>)}</select></label>
          {slot && <p className="consultation-summary"><MapPin size={15}/>{slot.location.name} · {slot.location.address}</p>}
          <p className="muted">Godziny w strefie Warszawa. Termin zostanie zajęty dopiero po potwierdzeniu.</p>
          <button className="button dark" disabled={!slot || disabled}>{disabled ? <LoaderCircle size={18} className="spin"/> : user ? 'Potwierdź rezerwację · 0 zł' : 'Zaloguj się i zarezerwuj'}</button>
        </> : <p className="muted">Brak wolnych terminów. Wróć później lub wybierz innego trenera.</p>}
      </form>}
    </div>
  </article>;
}

export function ConsultationsList({ consultations = [], busy, onCancel }) {
  return <div className="order-history consultation-history"><div className="consultation-history-heading"><h3>Twoje konsultacje z trenerami</h3><Link href="/trenerzy" className="text-link">Poznaj trenerów <ArrowUpRight size={16}/></Link></div>
    {consultations.length ? consultations.map(item => <div className="consultation-item" key={item.id}><div><strong>{item.trainer_name}</strong><span><CalendarDays size={15}/>{formatDate(item.starts_at)} · {time(item.starts_at)}</span><small><MapPin size={14}/>{item.location.name} · <Clock3 size={14}/>{item.duration} min</small></div><button type="button" className="text-link" disabled={busy} onClick={() => onCancel(item)}>Anuluj konsultację</button></div>) : <p className="muted">Nie masz nadchodzących konsultacji. Wybierz trenera i umów pierwszą rozmowę.</p>}
  </div>;
}

