import React, { useEffect, useRef, useState } from 'react';
import { ArrowUpRight, CheckCircle2, Clock3, Gift, LoaderCircle, MapPin, Sparkles, Ticket, Trophy } from 'lucide-react';
import { Link } from './navigation';

const date = value => new Intl.DateTimeFormat('pl-PL', { timeZone: 'Europe/Warsaw', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(value));
const visitStatus = { pending: 'Czeka na recepcję', confirmed: 'Potwierdzone', rejected: 'Odrzucone' };

export default function LoyaltyPanel({ api, locations = [], plans = [] }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState('');
  const [club, setClub] = useState('');
  const [chosenReward, setChosenReward] = useState(null);
  const working = useRef(false);
  const redemptionRequest = useRef(null);

  async function refresh() {
    const result = await api('loyalty/');
    setData(result);
    return result;
  }
  useEffect(() => {
    let stopped = false;
    api('loyalty/').then(result => { if (!stopped) setData(result); })
      .catch(error => { if (!stopped) setError(error.message); });
    return () => { stopped = true; };
  }, [api]);

  async function perform(key, action) {
    if (working.current) return;
    working.current = true; setBusy(key); setError(''); setSuccess('');
    try {
      await action();
      try { await refresh(); } catch { setError('Operacja została zapisana. Odśwież dane, aby zobaczyć aktualny stan.'); }
    } catch (error) { setError(error.message); }
    finally { working.current = false; setBusy(''); }
  }

  function requestVisit(event) {
    event.preventDefault();
    if (!club) return;
    perform('visit', async () => {
      const visit = await api('loyalty/visits/', { method: 'POST', body: { location_id: Number(club) } });
      setSuccess(visit.status === 'pending' ? 'Wejście zgłoszone. Podejdź do recepcji — po potwierdzeniu otrzymasz punkty.' : 'Dzisiejsze wejście zostało już rozpatrzone.');
    });
  }

  function redeem(reward) {
    if (!redemptionRequest.current || redemptionRequest.current.reward !== reward.id) {
      redemptionRequest.current = { reward: reward.id, id: crypto.randomUUID() };
    }
    perform(`reward-${reward.id}`, async () => {
      await api(`loyalty/rewards/${reward.id}/redeem/`, { method: 'POST', body: { request_id: redemptionRequest.current.id } });
      redemptionRequest.current = null;
      setChosenReward(null);
      setSuccess(`Wymieniono punkty na: ${reward.name}. Kod znajdziesz w sekcji „Twoje nagrody”. Okaż go w recepcji.`);
    });
  }

  return <div className="loyalty-panel">
    <div className="loyalty-heading"><div><span className="eyebrow muted">FITZONE CLUB</span><h2>Regularność się opłaca<span>.</span></h2><p>Zbieraj punkty za potwierdzone wizyty i wybieraj nagrody.</p></div><button className="button outline" type="button" disabled={!!busy} onClick={() => perform('refresh', async () => {})}>{busy === 'refresh' ? <LoaderCircle className="spin" size={17}/> : <Sparkles size={17}/>}Odśwież punkty</button></div>
    {error && <p className="form-error" role="alert">{error}</p>}{success && <p className="form-success" role="status">{success}</p>}
    {!data ? !error && <p className="loading"><LoaderCircle className="spin"/>Ładujemy program lojalnościowy…</p> : <>
      <div className="loyalty-stats"><div className="points-card"><Trophy size={28}/><span>DOSTĘPNE PUNKTY</span><strong>{data.points}<small> pkt</small></strong><p>Łącznie zdobyte: {data.total_earned} pkt</p></div><div className="visit-card"><div className="settings-title"><MapPin size={21}/><h3>Twoje dzisiejsze wejście</h3></div>
        {data.today_visit ? <div className="today-visit"><span className={`visit-status ${data.today_visit.status}`}>{data.today_visit.status === 'confirmed' ? <CheckCircle2 size={16}/> : <Clock3 size={16}/>} {visitStatus[data.today_visit.status]}</span><p>{data.today_visit.location_name} · {data.today_visit.plan_name}</p><strong>{data.today_visit.status === 'confirmed' ? `+${data.today_visit.points} pkt naliczone` : data.today_visit.status === 'pending' ? `${data.today_visit.points} pkt po potwierdzeniu` : 'Punkty nie zostały naliczone'}</strong></div> : data.can_request_visit ? <form onSubmit={requestVisit}><p>Twój karnet: <strong>{data.plan_name}</strong> · {data.points_per_visit} pkt za wejście.</p><label htmlFor="visit-club">W którym klubie jesteś?<select id="visit-club" value={club} onChange={event => setClub(event.target.value)} disabled={!!busy} required><option value="">Wybierz klub</option>{locations.map(location => <option key={location.id} value={location.id}>{location.name}</option>)}</select></label><button className="button lime" disabled={!club || !!busy}>{busy === 'visit' ? <LoaderCircle className="spin" size={17}/> : <MapPin size={17}/>}Zgłoś wejście w recepcji</button></form> : <><p>Potrzebujesz aktualnie ważnego, opłaconego karnetu, aby zgłosić wejście i zbierać punkty.</p><Link href="/karnety" className="text-link">Wybierz karnet <ArrowUpRight size={16}/></Link></>}
        <p className="loyalty-hint">Punkty nalicza recepcja po sprawdzeniu wejścia. Maksymalnie jedno punktowane wejście dziennie, łącznie we wszystkich klubach.</p>
      </div></div>
      <div className="loyalty-rules"><h3>Większy karnet, więcej punktów</h3><div>{plans.map(plan => <span key={plan.id}><strong>{plan.name}</strong><b>{plan.points_per_visit} pkt / wejście</b></span>)}</div><p>Obowiązuje punktacja z momentu zakupu. Liczy się karnet aktywny w chwili zgłoszenia wejścia, a nie kolejny kupiony na przyszłość. Punkty nie wygasają i nie można wymienić ich na gotówkę.</p></div>
      <section className="loyalty-section" aria-labelledby="rewards-title"><div className="settings-title"><Gift size={23}/><h3 id="rewards-title">Wybierz swoją nagrodę</h3></div><p className="muted">Wymiana od razu odejmuje punkty i rezerwuje nagrodę. Odbierzesz ją w recepcji z kodem poniżej.</p><div className="rewards-grid">{data.rewards.map(reward => <article className="reward-card" key={reward.id}><Gift size={28}/><h4>{reward.name}</h4><p>{reward.description}</p><strong>{reward.cost} <small>pkt</small></strong><span className="reward-stock">{reward.stock ? `Dostępnych: ${reward.stock}` : 'Chwilowo niedostępna'}</span>
        {chosenReward === reward.id ? <div className="reward-confirmation"><p>Wymienić {reward.cost} pkt na tę nagrodę?</p><button className="button lime" disabled={!!busy || data.points < reward.cost || !reward.stock} onClick={() => redeem(reward)}>{busy === `reward-${reward.id}` ? <LoaderCircle className="spin" size={17}/> : 'Potwierdzam wymianę'}</button><button className="text-link" type="button" disabled={!!busy} onClick={() => setChosenReward(null)}>Wróć</button></div> : <button className="button outline" disabled={!!busy || data.points < reward.cost || !reward.stock} onClick={() => setChosenReward(reward.id)}>{!reward.stock ? 'Brak nagrody' : data.points < reward.cost ? `Brakuje ${reward.cost - data.points} pkt` : 'Wymień punkty'}</button>}
      </article>)}</div>{!data.rewards.length && <p className="muted">Katalog nagród jest aktualnie pusty.</p>}</section>
      <section className="loyalty-section" aria-labelledby="vouchers-title"><div className="settings-title"><Ticket size={22}/><h3 id="vouchers-title">Twoje nagrody</h3></div>{data.redemptions.length ? <div className="vouchers">{data.redemptions.map(item => <article className="voucher" key={item.id}><div><strong>{item.reward_name}</strong><span>{item.cost} pkt · {date(item.created_at)}</span><b className={item.status === 'ready' ? 'voucher-ready' : 'muted'}>{item.status === 'ready' ? 'Do odbioru w recepcji' : 'Odebrana'}</b></div><div className="voucher-code"><small>Kod odbioru · okaż w recepcji</small><code>{item.id}</code></div></article>)}</div> : <p className="muted">Twoje nagrody pojawią się tutaj po wymianie punktów.</p>}</section>
      <section className="loyalty-section"><h3>Historia punktów</h3>{data.history.length ? <div className="table-scroll"><table className="loyalty-table"><thead><tr><th>Data</th><th>Operacja</th><th>Punkty</th></tr></thead><tbody>{data.history.map(entry => <tr key={entry.id}><td>{date(entry.created_at)}</td><td>{entry.description}</td><td className={entry.delta >= 0 ? 'points-positive' : ''}>{entry.delta > 0 ? '+' : ''}{entry.delta}</td></tr>)}</tbody></table></div> : <p className="muted">Pierwsze punkty pojawią się po zatwierdzeniu wizyty przez recepcję.</p>}<p className="loyalty-hint">Ostatnie 30 operacji.</p></section>
      <section className="loyalty-section"><h3>Historia wejść</h3>{data.visits.length ? <div className="table-scroll"><table className="loyalty-table"><thead><tr><th>Dzień</th><th>Klub</th><th>Status</th><th>Punkty</th></tr></thead><tbody>{data.visits.map(visit => <tr key={visit.id}><td>{date(visit.day + 'T12:00:00')}</td><td>{visit.location_name}</td><td>{visitStatus[visit.status]}</td><td>{visit.status === 'confirmed' ? `+${visit.points}` : visit.status === 'pending' ? 'Oczekuje' : '—'}</td></tr>)}</tbody></table></div> : <p className="muted">Nie masz jeszcze zgłoszonych wejść.</p>}<p className="loyalty-hint">Ostatnie 20 wejść. Program i nagrody są częścią projektu demonstracyjnego.</p></section>
    </>}
  </div>;
}

