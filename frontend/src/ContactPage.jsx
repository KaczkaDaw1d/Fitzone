import React from 'react';
import { ArrowUpRight, ChevronDown, Clock3, Mail, MapPin, MessageCircle, Phone } from 'lucide-react';
import { Link } from './navigation';

const demoClubs = [
  { id: 'centrum', name: 'Warszawa · Centrum', address: 'ul. Marszałkowska 104, Warszawa', hours: 'Codziennie · 06:00–23:00' },
  { id: 'mokotow', name: 'Warszawa · Mokotów', address: 'ul. Puławska 39, Warszawa', hours: 'Codziennie · 06:00–23:00' },
];

export default function ContactPage({ locations = [], plans = [], onLogin }) {
  const clubs = locations.length ? locations : demoClubs;
  const questions = [
    { title: 'Jak kupić karnet?', answer: <>Przejdź do <Link href="/karnety">oferty karnetów</Link>, wybierz plan i zaloguj się lub załóż konto. Następnie przejdziesz do płatności Stripe. Zakup i status karnetu znajdziesz w swoim panelu.</> },
    { title: 'Czy płatności pobierają prawdziwe pieniądze?', answer: 'Nie. FitZone jest projektem edukacyjnym, a płatności Stripe działają wyłącznie w trybie testowym. Nie korzystaj z rzeczywistych danych karty.' },
    { title: 'Czy karnet odnawia się automatycznie?', answer: 'Nie. Karnety są jednorazowym zakupem na określoną liczbę dni. Gdy zechcesz przedłużyć dostęp, samodzielnie kupujesz kolejny karnet.' },
    { title: 'Kiedy zobaczę karnet po płatności?', answer: <>Karnet pojawia się po otrzymaniu potwierdzenia płatności od Stripe. Jeśli go jeszcze nie widzisz, użyj „Odśwież status” w <Link href="/konto">Moim koncie</Link>. Jeśli masz już ważny karnet, kolejny rozpocznie się po jego zakończeniu.</> },
    { title: 'Jak zapisać się na zajęcia i gdzie przeczytać opis?', answer: <>Otwórz <Link href="/grafik">grafik</Link>, wybierz dzień i kliknij nazwę zajęć, aby zobaczyć opis. Przycisk „Zapisz się” rezerwuje miejsce. Potrzebujesz zalogowanego konta, wolnego miejsca i karnetu ważnego w dniu zajęć. Zajęcia grupowe są w cenie karnetu.</> },
    { title: 'Czy mogę anulować rezerwację zajęć?', answer: <>Tak, przed rozpoczęciem zajęć. W <Link href="/konto">Moim koncie</Link> odszukaj rezerwację i wybierz „Anuluj”. Zwolnione miejsce będzie znów dostępne dla innych osób.</> },
    { title: 'Jak umówić konsultację z trenerem?', answer: <>Na stronie <Link href="/trenerzy">Trenerzy</Link> wybierz osobę, dzień i wolną godzinę, a następnie potwierdź rezerwację po zalogowaniu. Konsultacja trwa 30 minut i jest bezpłatna; nie wymaga karnetu. Spotkanie możesz anulować w swoim panelu przed jego rozpoczęciem.</> },
    { title: 'Jak zbierać punkty i odbierać nagrody?', answer: <>W zakładce <Link href="/konto/nagrody">Punkty i nagrody</Link> zgłoś wejście do klubu. Punkty dopisuje recepcja po potwierdzeniu obecności, maksymalnie raz dziennie. {plans.length ? <>Aktualna oferta: {plans.map(plan => `${plan.name} — ${plan.points_per_visit} pkt`).join(', ')} za wejście. </> : 'Stawka zależy od kupionego karnetu. '}Obowiązuje punktacja zapisana przy zakupie. Po wymianie punktów pokaż kod odbioru nagrody w recepcji.</> },
    { title: 'Czy jeden karnet pozwala ćwiczyć w obu klubach?', answer: 'Tak. Oferowane karnety obejmują dostęp do obu klubów FitZone. W grafiku możesz wybrać dogodną lokalizację. Limit jednego punktowanego wejścia dziennie obejmuje łącznie oba kluby.' },
    { title: 'Co zabrać na pierwszy trening?', answer: 'Przygotuj wygodny strój sportowy, czyste obuwie na zmianę, ręcznik i wodę. Jeśli pierwszy raz korzystasz ze sprzętu, poproś obsługę o wskazówki lub umów konsultację z trenerem.' },
    { title: 'Gdzie zmienić hasło i ustawić zdjęcie profilowe?', answer: <>Otwórz <Link href="/konto/ustawienia">Dane, awatar i hasło</Link> w panelu konta. Awatar może być plikiem JPG, PNG lub WebP do 3 MB i 16 megapikseli. Zmiana hasła wymaga podania obecnego hasła.</> },
  ];

  return <section className="section section-width contact-page">
    <div className="section-heading"><div><div className="eyebrow muted">JESTEŚMY BLIŻEJ, NIŻ MYŚLISZ</div><h1>Masz pytanie? Porozmawiajmy<span>.</span></h1></div><p>Kontakt, godziny otwarcia<br/>i odpowiedzi w jednym miejscu.</p></div>
    <div className="contact-demo-note" role="note"><MessageCircle size={20}/><p>FitZone to fikcyjna siłownia w projekcie edukacyjnym. Poniższy e-mail i telefon są przykładowe i nie obsługują wiadomości ani połączeń.</p></div>
    <div className="contact-cards">
      <article className="contact-card"><Mail size={26}/><span className="eyebrow muted">NAPISZ DO NAS</span><h2>E-mail</h2><p className="contact-value">kontakt@fitzone.example</p><p>Pytania o ofertę, konto i organizację treningów.</p><span className="contact-example">Adres demonstracyjny · skrzynka nieaktywna</span></article>
      <article className="contact-card"><Phone size={26}/><span className="eyebrow muted">POROZMAWIAJ Z RECEPCJĄ</span><h2>Telefon</h2><p className="contact-value">+48 000 000 000</p><p>Recepcja jest dostępna w godzinach otwarcia wybranego klubu.</p><span className="contact-example">Numer demonstracyjny · połączenia nieaktywne</span></article>
      <article className="contact-card contact-help-card"><MessageCircle size={26}/><span className="eyebrow muted">ODPOWIEDŹ POD RĘKĄ</span><h2>W czym pomóc?</h2><p>Sprawdź odpowiedzi dotyczące karnetów, zapisów, konsultacji i punktów.</p><a href="#faq" className="text-link">Przejdź do pytań <ArrowUpRight size={17}/></a><button type="button" className="text-link" onClick={onLogin}>Zaloguj się do konta <ArrowUpRight size={17}/></button></article>
    </div>

    <section className="contact-locations" aria-labelledby="contact-clubs-title"><div className="contact-section-heading"><div><span className="eyebrow muted">WPADNIJ NA MIEJSCU</span><h2 id="contact-clubs-title">Nasze recepcje</h2></div><Link href="/kluby" className="text-link">Zobacz lokalizacje <ArrowUpRight size={17}/></Link></div>
      <div className="contact-clubs">{clubs.map(club => <article key={club.id}><MapPin size={23}/><div><h3>{club.name}</h3><p>{club.address}</p><p><Clock3 size={15}/>{club.hours}</p></div></article>)}</div>
    </section>

    <section id="faq" className="contact-faq" aria-labelledby="faq-title"><div className="contact-section-heading"><div><span className="eyebrow muted">DOBRZE WIEDZIEĆ</span><h2 id="faq-title">Najczęściej zadawane pytania</h2></div><span className="contact-faq-count">{questions.length} odpowiedzi na dobry start</span></div>
      <div className="faq-list">{questions.map(question => <details key={question.title} name="fitzone-faq"><summary>{question.title}<ChevronDown size={18}/></summary><div className="faq-answer"><p>{question.answer}</p></div></details>)}</div>
    </section>
  </section>;
}

